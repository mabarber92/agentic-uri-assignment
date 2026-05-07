#!/usr/bin/env python3
"""regenerate_lookups.py - refresh the OpenITI URI Assigner lookup tables.

Backs up the existing derived TSVs to references/_archive_<timestamp>/, regenerates
authors.tsv, books.tsv, mss_objects.tsv, mss_locations.tsv, version_id_prefixes.tsv,
and language_tags.tsv from the supplied snapshot, and reconciles pending_*.tsv:
entries whose URI now appears in the corpus drop out (graduated); entries still
unmerged stay (still pending barzakh review).

Usage (from references/):
    python3 regenerate_lookups.py
    python3 regenerate_lookups.py /path/to/new_snapshot.tsv [--dry-run]
"""
import argparse, csv, re, shutil, sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path


def parse_args():
    here = Path(__file__).resolve().parent
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tsv_path", nargs="?",
                   default=str(here / "OpenITI_metadata_2025-1-9.tsv"))
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--references-dir", default=str(here))
    return p.parse_args()


def derive_tables(rows):
    authors, books, mss, locs = {}, {}, {}, {}
    prefixes, prefix_ex, lang_tags = defaultdict(int), {}, defaultdict(int)
    snapshot_uris = set()
    for row in rows:
        uri = row.get("version_uri", "").strip()
        if not uri:
            continue
        snapshot_uris.add(uri)
        parts = uri.split(".")
        if len(parts) < 3:
            continue
        sub = row.get("subcorpus", "").strip()
        if sub != "MSS":
            au, bu = parts[0], parts[0] + "." + parts[1]
            if au not in authors:
                authors[au] = {"author_uri": au, "death_year_ah": au[:4],
                    "shuhra": au[4:], "author_ar": row.get("author_ar", "").strip(),
                    "author_lat": row.get("author_lat", "").strip(),
                    "author_lat_shuhra": row.get("author_lat_shuhra", "").strip(),
                    "author_lat_full_name": row.get("author_lat_full_name", "").strip(),
                    "subcorpus": sub, "_books": set(), "n_versions": 0}
            authors[au]["_books"].add(parts[1])
            authors[au]["n_versions"] += 1
            if bu not in books:
                books[bu] = {"book_uri": bu, "author_uri": parts[0],
                    "book_id": parts[1], "title_ar": row.get("title_ar", "").strip(),
                    "title_lat": row.get("title_lat", "").strip(), "n_versions": 0}
            books[bu]["n_versions"] += 1
        else:
            loc, sm = parts[0], parts[1]
            mk = loc + "." + sm
            if mk not in mss:
                mss[mk] = {"ms_uri": mk, "location_id": loc,
                    "country_code": loc[2:6] if len(loc) >= 6 else "",
                    "shelfmark_id": sm, "city_ar": row.get("city_ar", "").strip(),
                    "city_lat": row.get("city_lat", "").strip(),
                    "institution_ar": row.get("institution_ar", "").strip(),
                    "institution_lat": row.get("institution_lat", "").strip(),
                    "shelfmark": row.get("shelfmark", "").strip(), "n_versions": 0}
            mss[mk]["n_versions"] += 1
            if loc not in locs:
                locs[loc] = {"location_id": loc,
                    "country_code": loc[2:6] if len(loc) >= 6 else "",
                    "city_ar": row.get("city_ar", "").strip(),
                    "city_lat": row.get("city_lat", "").strip(),
                    "institution_ar": row.get("institution_ar", "").strip(),
                    "institution_lat": row.get("institution_lat", "").strip(),
                    "_objects": set(), "n_versions": 0}
            locs[loc]["_objects"].add(parts[1])
            locs[loc]["n_versions"] += 1
        vid = parts[-1].split("-")[0]
        m = re.match(r"^([A-Za-z]+?)(\d+.*)?$", vid)
        if m:
            pfx = m.group(1)
            prefixes[pfx] += 1
            if pfx not in prefix_ex:
                prefix_ex[pfx] = vid
        if "-" in uri:
            lang_tags[uri.rsplit("-", 1)[1]] += 1
    return {"authors": authors, "books": books, "mss": mss, "locations": locs,
            "prefixes": (prefixes, prefix_ex), "lang_tags": lang_tags,
            "snapshot_uris": snapshot_uris}


def write_tsv(path, rows, header, dry_run):
    if dry_run:
        return
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(header)
        for r in rows:
            w.writerow(r)


def write_tables(t, ref_dir, dry_run=False):
    ref_dir = Path(ref_dir)
    write_tsv(ref_dir / "authors.tsv",
        [[d["author_uri"], d["death_year_ah"], d["shuhra"], d["author_ar"],
          d["author_lat"], d["author_lat_shuhra"], d["author_lat_full_name"],
          d["subcorpus"], len(d["_books"]), d["n_versions"]]
         for _, d in sorted(t["authors"].items())],
        ["author_uri", "death_year_ah", "shuhra", "author_ar", "author_lat",
         "author_lat_shuhra", "author_lat_full_name", "subcorpus",
         "n_books", "n_versions"], dry_run)
    write_tsv(ref_dir / "books.tsv",
        [[d["book_uri"], d["author_uri"], d["book_id"], d["title_ar"],
          d["title_lat"], d["n_versions"]]
         for _, d in sorted(t["books"].items())],
        ["book_uri", "author_uri", "book_id", "title_ar", "title_lat",
         "n_versions"], dry_run)
    write_tsv(ref_dir / "mss_objects.tsv",
        [[d["ms_uri"], d["location_id"], d["country_code"], d["shelfmark_id"],
          d["city_ar"], d["city_lat"], d["institution_ar"], d["institution_lat"],
          d["shelfmark"], d["n_versions"]]
         for _, d in sorted(t["mss"].items())],
        ["ms_uri", "location_id", "country_code", "shelfmark_id", "city_ar",
         "city_lat", "institution_ar", "institution_lat", "shelfmark",
         "n_versions"], dry_run)
    write_tsv(ref_dir / "mss_locations.tsv",
        [[d["location_id"], d["country_code"], d["city_ar"], d["city_lat"],
          d["institution_ar"], d["institution_lat"], len(d["_objects"]),
          d["n_versions"]]
         for _, d in sorted(t["locations"].items())],
        ["location_id", "country_code", "city_ar", "city_lat",
         "institution_ar", "institution_lat", "n_objects", "n_versions"],
        dry_run)
    px, pex = t["prefixes"]
    write_tsv(ref_dir / "version_id_prefixes.tsv",
        [[p, c, pex[p]] for p, c in sorted(px.items(), key=lambda x: -x[1])],
        ["prefix", "count", "example"], dry_run)
    write_tsv(ref_dir / "language_tags.tsv",
        [[k, c] for k, c in sorted(t["lang_tags"].items(), key=lambda x: -x[1])],
        ["lang_tag", "count"], dry_run)


def reconcile(ref_dir, t, dry_run):
    ref_dir = Path(ref_dir)
    s = {"a_grad": [], "a_kept": [], "b_grad": [], "b_kept": [],
         "v_grad": [], "v_kept": []}
    snap = t["snapshot_uris"]

    def _filter(path, key, in_set, fields, grad_list, kept_list):
        if not path.exists():
            return
        with open(path, encoding="utf-8") as f:
            kept = []
            for row in csv.DictReader(f, delimiter="\t"):
                k = row.get(key, "")
                if k in in_set:
                    grad_list.append(k)
                else:
                    kept_list.append(k)
                    kept.append(row)
        if not dry_run:
            with open(path, "w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=fields, delimiter="\t")
                w.writeheader()
                for r in kept:
                    w.writerow({k: r.get(k, "") for k in fields})

    _filter(ref_dir / "pending_authors.tsv", "author_uri", t["authors"],
            ["author_uri", "death_year_ah", "shuhra", "author_ar", "author_lat",
             "author_lat_shuhra", "author_lat_full_name", "subcorpus",
             "n_books", "n_versions", "date_proposed", "contributor", "notes"],
            s["a_grad"], s["a_kept"])
    _filter(ref_dir / "pending_books.tsv", "book_uri", t["books"],
            ["book_uri", "author_uri", "book_id", "title_ar", "title_lat",
             "n_versions", "date_proposed", "contributor", "notes"],
            s["b_grad"], s["b_kept"])
    _filter(ref_dir / "pending_versions.tsv", "version_uri", snap,
            ["version_uri", "author_uri", "book_uri", "version_id", "lang_tag",
             "source_collection", "date_proposed", "contributor", "notes"],
            s["v_grad"], s["v_kept"])
    return s


def backup(ref_dir, dry_run):
    ref_dir = Path(ref_dir)
    ts = datetime.now().strftime("%Y-%m-%dT%H%M%S")
    arc = ref_dir / ("_archive_" + ts)
    files = ["authors.tsv", "books.tsv", "mss_objects.tsv",
             "mss_locations.tsv", "version_id_prefixes.tsv", "language_tags.tsv"]
    targets = [ref_dir / f for f in files if (ref_dir / f).exists()]
    if not targets or dry_run:
        return arc if dry_run else None
    arc.mkdir(parents=True, exist_ok=True)
    for tgt in targets:
        shutil.copy2(tgt, arc / tgt.name)
    return arc


def main():
    args = parse_args()
    tsv_path, ref_dir = Path(args.tsv_path), Path(args.references_dir)
    if not tsv_path.exists():
        print("ERROR: TSV not found: " + str(tsv_path), file=sys.stderr)
        sys.exit(1)
    print("Reading: " + str(tsv_path))
    with open(tsv_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    print("  " + str(len(rows)) + " version rows")
    t = derive_tables(rows)
    print("  " + str(len(t["authors"])) + " authors, " + str(len(t["books"]))
          + " books, " + str(len(t["mss"])) + " MSS objects, "
          + str(len(t["locations"])) + " MSS locations, "
          + str(len(t["prefixes"][0])) + " prefixes, "
          + str(len(t["lang_tags"])) + " lang tags")
    if args.dry_run:
        print("\n[DRY RUN]")
    else:
        arc = backup(ref_dir, dry_run=False)
        if arc:
            print("Backup: " + str(arc))
    write_tables(t, ref_dir, dry_run=args.dry_run)
    if not args.dry_run:
        print("Wrote 6 derived tables")
    print("\nReconciling pending_*.tsv...")
    s = reconcile(ref_dir, t, args.dry_run)
    for label, lst in [("authors graduated", s["a_grad"]),
                       ("authors still pending", s["a_kept"]),
                       ("books graduated", s["b_grad"]),
                       ("books still pending", s["b_kept"]),
                       ("versions graduated", s["v_grad"]),
                       ("versions still pending", s["v_kept"])]:
        print("  " + label + ": " + str(len(lst)))
        for u in lst:
            print("    - " + u)
    if not args.dry_run:
        target = ref_dir / tsv_path.name
        if tsv_path.resolve() != target.resolve():
            shutil.copy2(tsv_path, target)
            print("\nCopied snapshot into references/: " + target.name)
    print("\nDone.")


if __name__ == "__main__":
    main()
