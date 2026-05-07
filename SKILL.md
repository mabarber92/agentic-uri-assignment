---
name: openiti-uri-assigner
description: 'Run a URI-assignment session for the OpenITI corpus inside a git-managed campaign repository. The skill (1) pulls the latest assignments from origin, (2) confirms the active campaign and that the corpus-snapshot lookup tables are current, (3) walks the annotator through proposing a URI for a new text (printed Arabic/Persian, manuscript, or translation) with ranked candidates and Strong/Moderate/Weak confidence grading and explicit duplicate-author and duplicate-book audits, (4) on acceptance writes the URI into the campaign TSVs and generates YML-1 (version), YML-2 (book if new), and YML-3 (author if new) files from the OpenITI templates, and (5) pulls again, commits, and pushes the assignment. Use during an OpenITI URI-assignment campaign, when adding a new text to the corpus, when checking whether an author/book is already assigned, or when generating YML metadata files for a newly accepted URI. Triggers: "OpenITI URI", "URI campaign", "assign URI", "new text for OpenITI", "is this author in OpenITI", "AuthorID for", "BookID for", "VersionID for", "shuhra", "barzakh", "YML-1", "YML-2", "YML-3", "new_assignments".'
---

# OpenITI URI Assigner

> **Capability:** Metadata management
> **Maturity:** Draft
> **Contributor:** Mathew Barber (with Claude)
> **Period scope:** Period-agnostic within OpenITI scope (pre-Islamic to modern; hijrī dating)
> **Language scope:** Arabic, Persian, manuscript languages (incl. Bactrian, Judaeo-Persian, Middle Persian, etc.); translation tags for any ISO 639-2 target
> **Source type:** Printed editions, digital library scrapes, manuscript transcriptions, translations
> **Platform:** Cowork and Claude Code
> **Related skills:** none yet — this skill includes its own git workflow and YML generation
> **Version:** 2.0 | **Date:** 6 May 2026

A skill for proposing OpenITI URIs for new texts entering the corpus. It encodes the URI rules from the OpenITI documentation (Section 2, "URIs & CTS-Like Folder Structure" and "MSS URIs & CTS-Like Folder Structure") and uses the Jan-2025 corpus snapshot as a reference so that contributors do not silently mint duplicate AuthorIDs or BookIDs for entities that already exist.

The skill never performs the assignment alone. It always proposes 1–3 ranked candidates with explicit reasoning, confidence grading (Strong / Moderate / Weak), and a list of flags the corpus manager would need to see during barzakh review. The historian or annotator makes the call.

---

## When to use this skill

Activate when a historian, annotator, or contributor is preparing a text for the OpenITI corpus and needs a URI — typically as part of a URI-assignment campaign run through this repository. Also activate when reviewing whether a proposed URI complies with the rules, or when checking whether a specific author/book is already in the corpus.

Do **not** activate for: changing an existing URI (that is a `URI change suggestion` issue in the OpenITI Annotation repo, not a fresh assignment); annotating a text that already has a URI.

---

## The campaign workflow

This skill lives inside a git repository that is also the collaboration mechanism for a team of annotators. The workflow has two timescales: per-URI (what an annotator does for each new text) and per-campaign (what the team does between corpus releases).

**Per-URI cycle** (the skill executes this loop, with confirmation prompts at each network operation):

1. **`git pull`** from origin, so the annotator's local view includes assignments made by other annotators since their last sync.
2. **Pre-flight lint**: confirm the lookup tables match the bundled corpus snapshot; regenerate if needed.
3. **URI assignment** (Phases 0–5 below): produce ranked candidate URIs, walk the annotator through the existing-author and existing-book audits, settle on a URI.
4. **Phase 6: Record the assignment** (only on explicit acceptance): append to the campaign's `authors.tsv` / `books.tsv` / `versions.tsv`, and generate the corresponding YML-1 (always), YML-2 (if a new book), and YML-3 (if a new author) into the campaign's `yml/` folder.
5. **`git pull --rebase`** again, immediately before commit, to catch any assignment another annotator made during this session.
6. **`git add` + `git commit`** with a message naming the URI, and **`git push`** (each with a confirmation prompt).
7. Loop to step 1 for the next URI.

**Per-campaign cycle** (initiated by maintainers, not by the per-URI loop):

1. A campaign opens when `new_assignments/.active_campaign` is updated to a new campaign name and an empty campaign folder is created (TSV headers only, empty `yml/`).
2. Annotators run the per-URI cycle as many times as they like during the campaign, pulling and pushing each assignment.
3. A corpus release happens: maintainers ingest the campaign's URIs into the OpenITI corpus, ship a new corpus snapshot TSV, drop it into `references/`, run `python3 references/regenerate_lookups.py`, and move the now-merged campaign folder into `new_assignments/_archive/`.
4. The next campaign opens on a fresh, empty campaign folder.

The campaign frame is what bounds the lifetime of the staging area. Annotators do not have to think about the campaign as a unit; they just pull, assign, commit, push. But maintainers do — at corpus-release time, the campaign folder is the shipping manifest.

---

## Identifying the active campaign

The skill reads `new_assignments/.active_campaign` (a single-line file containing the campaign name) to find the active campaign folder. If the file is missing or the folder it points to does not exist, the skill must stop and ask the annotator (or a maintainer) to either initialise a new campaign or correct the pointer. Never silently create a campaign folder — that is a maintainer-level operation, not an annotator-level one.

---

## Inputs the skill expects

The historian may supply any mix of:

- **Free-text description** of the text (author, dates, title, edition, source).
- **Structured fields** (Arabic author name, hijrī death year, Arabic title, source collection, ISO language code).
- **A scanned page or PDF first page** of the printed edition (the skill can read the title page).
- **For manuscripts**: holding institution, city, country, shelfmark.

If essential information is missing, the skill must ask for it explicitly before proceeding — never guess a death date or fabricate an Arabic name. Approximate death dates with documented uncertainty are acceptable per the rules ("the year of death in the AuthorID does not have to be exact, if any controversy exists").

---

## Outputs the skill produces

For every URI session, the skill returns:

1. A **structured proposal report** (Subcorpus → existing-author audit → existing-book audit → 1–3 candidate URIs ranked Strong/Moderate/Weak with reasoning → collision check against corpus + active campaign → flags for downstream review).
2. On annotator acceptance, **rows appended to the active campaign's TSVs** (`new_assignments/<campaign>/versions.tsv` always; `authors.tsv` and `books.tsv` only when the corresponding entity is new).
3. On annotator acceptance, **real YML files** generated from the templates in `references/yml_templates/`: YML-1 (version) always, YML-2 (book) if a new book was minted, YML-3 (author) if a new author was minted. Files are placed in `new_assignments/<campaign>/yml/`.
4. A **git commit and push** (with confirmation prompts) that publishes the assignment to other annotators in the campaign.

---

## Pre-flight: pull, identify campaign, lint

Before any URI work begins, the skill runs three precondition checks:

### Step P.1: `git pull`

Ask the annotator: *"About to `git pull` from origin to sync any assignments other annotators have made. Proceed?"* Wait for confirmation, then run the pull. If there are merge conflicts in the campaign TSVs, stop and ask the annotator to resolve them manually — the skill will not attempt automatic conflict resolution on assignment data.

### Step P.2: identify the active campaign

Read `new_assignments/.active_campaign`. The single-line value names the active campaign folder (e.g. `2026-spring`). Verify that `new_assignments/<campaign>/authors.tsv`, `books.tsv`, and `versions.tsv` all exist (they may be empty except for headers). State the campaign name to the annotator at the start of every session.

If `.active_campaign` is missing or its target folder does not exist, stop and report: *"No active campaign. A maintainer needs to set up `new_assignments/.active_campaign` and the corresponding folder before assignments can begin."*

### Step P.3: lint the lookup tables

Confirm the lookup tables in `references/` match the bundled corpus snapshot. State the snapshot date and ask: *"Lookup tables are derived from the OpenITI snapshot of `<DATE>`. Is this still current, or has a newer corpus release become available?"* If newer, run `python3 references/regenerate_lookups.py <path-to-new.tsv>` to back up, regenerate, and reconcile. (Note: at corpus-release time the maintainer normally drives this step, not the per-URI annotator.)

State the snapshot date and the active campaign in every proposal report.

---

## Phase 0: Determine the subcorpus

Ask the historian (if not stated) which of the three subcorpora applies. The branches diverge here.

| Subcorpus | URI shape | Phase to follow |
|-----------|-----------|----------------|
| **Arabic/Persian printed** (`ara`, `per`) | `[YYYY][Shuhra].[BookID].[VersionID]-[Lang][N]` | Phases 1–6 below |
| **Manuscripts** (`MSS`) | `MS[CountryCode][City][Institution].[ShelfmarkID].[VersionID]-[Lang][N]` | Phase MSS |
| **Translation** of an existing source URI | Same as source URI but with target-language tag (`-eng1`, `-fra1`, etc.) | Phase Translation |

If the historian is unsure (e.g. a manuscript transcription of a printed-edition text — these go in `MSS`, not `ara`), pause and explain the distinction. The rules: any text that is a transcription from a hand-written source goes in `MSS`; a digitisation of a printed edition goes in `ara`/`per`.

---

## Phase 1: Identify the author — high-stakes duplicate check

This is the single most important step in the skill. Minting a new AuthorID for someone already in the corpus splits records and breaks tooling. **Default to caution.** Never propose a new AuthorID without first proving — to the historian — that none of the existing 3,600+ author URIs is the same person.

### Step 1.1: Extract the author identity claims

From the input, identify and (if necessary) ask for:

- **Arabic name** (full as given, including ism, kunya, laqab, nasab, nisba — even informal).
- **Death year (hijrī)** if known. If only Common Era is given, convert and explain. Note any uncertainty.
- **Other names the author is known by** (the *shuhra* — "the most commonly known name" per the rules document).
- **Period clues** (early Islamic, classical, Mamluk, modern, etc.) to bracket the death-year search.

### Step 1.2: Fuzzy-match against `references/authors.tsv` AND `new_assignments/<campaign>/authors.tsv`

Read **both** `references/authors.tsv` (the official corpus snapshot) and `new_assignments/<campaign>/authors.tsv` (the campaign's accepted-but-not-yet-merged authors, including ones assigned by other annotators since the last corpus release). Treat the union as the lookup space. Search across `author_ar`, `author_lat`, `author_lat_shuhra`, and `author_lat_full_name`. Match strategies, in order:

1. **Exact death-year + nisba/shuhra match** → Strong candidate. Do not propose a new URI.
2. **Death-year ±1 year + recognisable name overlap** (e.g. shared nisba `Tabari` and ism `Muhammad`) → Strong candidate; ask the historian to confirm.
3. **Same nisba, different death year** (could be a different relative; could be a date dispute in the literature) → Moderate; flag for review.
4. **Transliteration-variant match** — the corpus uses `C` for `ع` (e.g. `Camr` for `عمرو`, `IbnCAsakir`); IJMES-style input (`Amr`, `IbnAsakir`) must be normalised before comparison. → Moderate.
5. **Arabic-script substring match** when Latin name is ambiguous → Weak.
6. **No plausible match** → proceed to Step 1.4 with a clear note that this looks new.

Always present the top 3 candidates ranked, each with the existing AuthorID, the matched fields, and the confidence grade with stated basis. Use Strong / Moderate / Weak per the Historian's Desktop confidence convention.

### Step 1.3: Pause for the historian

Show the candidates and ask: **"Is your author one of these existing OpenITI authors, or genuinely new to the corpus?"** Wait for an answer. Do not proceed.

If the historian picks one of the existing matches, lock that AuthorID for the rest of the workflow.

If the historian says "none of these", proceed to Step 1.4 — but not silently. Quote them back the closest match and ask once more: "Just to confirm — this is not the same person as `[closest match]` (died `[year]`, `[Arabic name]`)?" If still no, proceed.

### Step 1.4: Construct a new AuthorID (only if the previous step cleared)

Per the rules document:

> AuthorID is formed by combining (a) the hijrī year of death formatted into a 4-digit number (prepended with 0s, if necessary) and (b) the *šuhra* of the author, since this is usually the most recognisable element of any author's name.

Procedure:

1. **Death year**: 4-digit zero-padded hijrī. If unknown, use the next-best estimate (`X+`-style indicators belong in the YAML, not the URI). If the author is still living, OpenITI uses an estimated future date (this is rare; flag for a corpus manager).
2. **Shuhra selection**: pick the most recognisable component of the name. The rules doc identifies this as usually the nisba or laqab. Look at how comparable authors are named in `authors.tsv` (e.g. `0748Dhahabi`, `0310Tabari`, `0597IbnJawzi` — short, single-element shuhra; `0001CamrIbnKulthum` — first-name + ibn + father for pre-Islamic poets without a nisba).
3. **Transliteration**: use the OpenITI Latin convention seen in `authors.tsv`. Key conventions to apply (verify against the existing corpus, never invent):
   - `ع` → `C` (e.g. `Camr`, `IbnCAsakir`, `Calqama`)
   - `ء/ا/أ` → `A`
   - Diacritics dropped, no spaces, each name component capitalised first letter only when concatenated (`IbnQayyimJawziyya`, not `Ibn Qayyim Jawziyya` and not `IbnQayyimJawziyya`).
   - Ta marbuta (`ة`) → `a` word-finally.
4. **Propose 2–3 shuhra alternatives** if any reasonable variants exist (e.g. for محمد بن جرير الطبري: `Tabari` is canonical and matches the corpus; do not invent `MuhammadTabari` if `Tabari` is the existing convention). State which is most likely to be accepted by the corpus manager and why.

Emit the proposed AuthorID with its reasoning trail. Do not move on without the historian's explicit acknowledgement.

---

## Phase 2: Identify the book — duplicate-work check

Once the author is fixed, identify the book.

### Step 2.1: Extract title claims

Ask for or extract:

- **Full Arabic title** (from the title page if available).
- **Common short title** (the part historians actually cite).
- **Any known alternate titles**.

### Step 2.2: Fuzzy-match against `references/books.tsv` AND `new_assignments/<campaign>/books.tsv`, filtered to the chosen author

If the AuthorID is from `authors.tsv` (the corpus), read the matching rows of `references/books.tsv`. If it is from `new_assignments/<campaign>/authors.tsv` (a campaign-only author), there will be no rows for them in `references/books.tsv` — but there may be rows in `new_assignments/<campaign>/books.tsv` that cover books already assigned earlier in the campaign. **Always read both files** and union the results. Match strategies:

1. **Exact short-title match in `title_ar`** → Strong. Use the existing BookID.
2. **Short-title in `title_lat`** match (allowing OpenITI's transliteration conventions) → Strong.
3. **Distinctive keyword overlap** (e.g. existing book `Muntazam` and the input "Kitab al-Muntazam fi Tarikh al-Muluk" — same book, abbreviated keyword form is the OpenITI standard) → Strong, with a confirmation step.
4. **Same word but a different work** (Ibn al-Jawzī wrote multiple works whose titles share keywords) → Moderate; surface all candidates and ask.
5. **No match** → proceed to Step 2.4.

### Step 2.3: Pause

Show ranked book candidates and ask: **"Is this an existing work in OpenITI under this author, or new?"** Wait. As with authors, do not silently mint a new BookID — surface the closest existing work and confirm one more time.

### Step 2.4: Construct a new BookID (only if cleared)

Per the rules document:

> BookID is an element that identifies a book (book title), usually formed from one or two recognisable keywords from the title.

Procedure:

1. **Pick 1–2 keywords** that uniquely distinguish the work. Drop articles (`al-`), drop generic nouns (`Kitab`, `Risala`, `Sharh`) unless they are essential to disambiguation, and avoid words that already appear in another BookID under the same author.
2. **Apply OpenITI transliteration** as in Phase 1.4 (`C` for `ع`, no diacritics, no spaces, internal capitalisation for component boundaries).
3. **Check uniqueness within the author's existing books** — re-read the filtered `books.tsv` rows and confirm the proposed BookID is not in use.
4. Propose 2–3 BookID alternatives if relevant, ranked by how typical they look against existing OpenITI titles for that period and genre.

---

## Phase 3: Construct the VersionID

Per the rules document:

> VersionID points to the origins of the specific version of a text and allows accommodating multiple versions of the same text. It is formed by combining the name of a digital library or collection from which the text originates with the unique number of this text in that collection.

### Step 3.1: Identify the source collection

Ask: where does this text file come from? Possibilities:

- **A scraped digital library** — use the prefix conventions in `references/version_id_prefixes.tsv` (e.g. `Shamela`, `JK`, `Hindawi`, `ShamAY`, `Shia`, `Sham19Y`, `Zaydiyya`, `IEDC`, `AOCP`, etc.).
- **An individual contributor's transcription** — use the contributor's surname or initials as the prefix (e.g. `LMN`, `PV`), with the next sequential number in their batch.
- **A project transcription** — use the project name (e.g. `AOCP`, `GRAR`, `Tafsir`, `LAL`, `Filaha`).

If the historian's source is **not** in `version_id_prefixes.tsv`, **flag this clearly**: "the prefix `[X]` is new to OpenITI; the corpus manager should sign off on it."

### Step 3.2: Determine the unique number

- For a scrape, this is the source collection's own ID (often a fixed-width zero-padded number, e.g. `JK007501`, `Shamela0027112`).
- For a contributor batch, use the next sequential number in their existing batch (read `version_id_prefixes.tsv` to find the highest existing number for that prefix; propose +1).
- For a project transcription, follow the project's own numbering.

### Step 3.3: Apply special-case suffixes (per rules document, lines 454–476)

Always check whether one of these applies:

- **`Vols`**: append when the source collection split a multivolume work into one ID per volume and OpenITI is consolidating into one file. Example: `Shamela0001234Vols`.
- **`BK<n>`**: append when a single source file contained more than one work and OpenITI is splitting them. The number reflects order of appearance. Example: `Shia003459BK1`, `Shia003459BK2`.
- **`A` / `B` / `C` / ...`**: append when one consolidated file is too large for GitHub and must be split. Example: `Shia001432VolsA`, `Shia001432VolsB`. (Note: combinable with `Vols`.)

If any of these apply, explain the reason in the reasoning trail. The corpus manager needs to see the justification.

---

## Phase 4: Determine the language tag

Per the rules document, language is an ISO 639-2 code plus a digit. Read `references/language_tags.tsv` for the codes already in use.

- **Single-language text**: `-ara1`, `-per1`, `-eng1` (translation), etc. The digit is `1` for the first version in that language; subsequent translations or alternate transcriptions get `2`, `3`, etc.
- **Multilingual text**: combine codes in order of dominance (e.g. `-per1jup1` for Persian written in Hebrew script alongside Hebrew portions, `-ara1per1` for an Arabic-Persian work).
- **MSS extensions**: per the MSS rules (lines 749–761), the digit means: `1` undefined transcription type, `2` normalised, `3` diplomatic. If this is an MSS URI, the digit choice is meaningful and the historian must say which.

### When a translation is being added

If the input describes a translation of an existing OpenITI text (e.g. an English translation of `0748Dhahabi.TarikhIslam.Shamela0035100-ara1`):

1. The new URI takes the **same** AuthorID, BookID, and VersionID as the source.
2. Only the language tag changes (e.g. `-ara1` → `-eng1`, `-fra1`, `-eng2` for a second English translation).
3. The translation's source URI is recorded in the YML, not in the URI itself.

---

## Phase 5: Final URI assembly and collision check

1. Concatenate: `[AuthorID].[BookID].[VersionID]-[LangTag]`.
2. **Re-check the assembled URI** against both the corpus snapshot (the bundled `OpenITI_metadata_<DATE>.tsv` in `references/`) **and** `new_assignments/<campaign>/versions.tsv`. The URI must not appear in either. If it does, a duplicate has been minted at some earlier step — return to whichever step is wrong.
3. Generate the report (see "Outputs" above).

---

## Phase 6: Record the assignment

This phase only runs when the annotator explicitly accepts a proposed URI ("yes, use that one" or equivalent). Rejected candidates and abandoned drafts are never written to the campaign files.

When the annotator accepts a URI, the skill makes two kinds of changes inside `new_assignments/<campaign>/`: it appends rows to the campaign TSVs, and it generates the YML files for any new entities. Both go into the git commit in Phase 7.

### Step 6.1: Append to the campaign TSVs

1. **Always** append a row to `new_assignments/<campaign>/versions.tsv` with: `version_uri`, `author_uri`, `book_uri`, `version_id`, `lang_tag`, `source_collection`, `yml_path` (relative path to the YML-1 file generated below), `date_proposed` (today's ISO date), `annotator`, and `reasoning` (a short justification carried from the proposal report — e.g. *"Reused existing author 0597IbnJawzi; new book Muntazam; new VersionID Shamela0099999."*).
2. **If a new AuthorID was minted** (the AuthorID does not appear in `references/authors.tsv` or in this campaign's `authors.tsv` before this assignment), append a row to `new_assignments/<campaign>/authors.tsv` with: `author_uri`, `death_year_ah`, `shuhra`, `author_ar`, `author_lat`, `author_lat_shuhra`, `author_lat_full_name`, `subcorpus`, `yml_path`, `date_proposed`, `annotator`, `reasoning`.
3. **If a new BookID was minted** (the BookID does not appear in `references/books.tsv` for that author or in this campaign's `books.tsv` before this assignment), append a row to `new_assignments/<campaign>/books.tsv` with: `book_uri`, `author_uri`, `book_id`, `title_ar`, `title_lat`, `yml_path`, `date_proposed`, `annotator`, `reasoning`.
4. If the AuthorID is reused from a previous campaign assignment, do **not** append a new row to `authors.tsv`; the existing campaign-author entry covers it. Same logic for books reused from earlier in the campaign.

### Step 6.2: Generate the YML files

The skill produces YML files by copying templates from `references/yml_templates/` and filling in the supplied metadata. Empty fields are left empty; the OpenITI convention is that fields fill in over time.

1. **Always generate YML-1** (version record) at `new_assignments/<campaign>/yml/<full_version_uri>.yml`, copying `references/yml_templates/template_yml1_version.yml` and filling in `00#VERS#URI######`, `90#VERS#ANNOTATOR`, `90#VERS#DATE#####`, and `90#VERS#ISSUES###` (default `NO_MAJOR_ISSUES`). Other fields (e.g. `80#VERS#BASED####`, the worldcat permalink) are filled if the annotator has supplied them.
2. **If a new author was minted**, generate YML-3 (author record) at `new_assignments/<campaign>/yml/<author_uri>.yml`, copying `references/yml_templates/template_yml3_author.yml` and filling in `00#AUTH#URI######`, the name components (`10#AUTH#ISM####AR`, `10#AUTH#KUNYA##AR`, `10#AUTH#NASAB##AR`, `10#AUTH#NISBA##AR`, `10#AUTH#SHUHRA#AR`, etc.), and any death-date or location data the annotator has supplied. Note: name components are stored in **betacode** transliteration (per the rules document), distinct from the URI's own simplified Latin form. If the annotator has only supplied a Latin name, ask whether they would like to provide the betacode form now, or leave the field blank for later.
3. **If a new book was minted**, generate YML-2 (book record) at `new_assignments/<campaign>/yml/<book_uri>.yml`, copying `references/yml_templates/template_yml2_book.yml` and filling in `00#BOOK#URI######`, `10#BOOK#TITLEA#AR` (short title in betacode), `10#BOOK#TITLEB#AR` (full title in betacode), and any genre, location, or relationship fields the annotator has supplied.

After writing each YML file, state the path to the annotator and ask: *"YML-1 (and YML-2/YML-3 if applicable) written. Review the contents before commit?"* This is the last human checkpoint before the assignment is committed to git.

---

## Phase 7: Commit the assignment to the campaign

Once the annotator has reviewed the YML files and confirmed the campaign TSV updates, the skill commits the assignment.

1. **`git pull --rebase`** immediately before the commit, with confirmation: *"About to pull again before committing — this catches any assignment another annotator made during this session. Proceed?"* If the rebase introduces conflicts in the campaign TSVs, stop and ask the annotator to resolve manually.
2. **`git status`** and show the annotator the staged changes (the campaign TSV rows and the new YML files). Ask: *"Stage and commit these files?"*
3. **`git add new_assignments/<campaign>/`** to stage the changes.
4. **`git commit -m "Assign URI: <full_version_uri> (<annotator>)"`** with a clear, URI-bearing commit message. The URI in the message is what makes the git history searchable.
5. **`git push`** with confirmation: *"About to push to origin — this publishes the assignment to other annotators. Proceed?"*

If any step fails (e.g. a push rejection because origin moved during the session), report the failure and ask the annotator how to proceed. Do not retry silently.

After a successful push, state the URI assigned, the campaign it was recorded in, and the YML files generated. Then the per-URI cycle is complete; the skill is ready for the next URI.

---

## Phase MSS: Manuscript subcorpus branch

For manuscript transcriptions, the URI does not encode an author/book; it encodes a *location* and a *shelfmark*. Replace Phases 1–2 with this branch.

### Step MSS.1: Identify the holding location

Per the rules document:

> LocationID is formed by combining (a) the international calling number of the country, formatted as a 4-digit number (prepended with 0s, if necessary), (b) the name of the city where it is located, and (c) (an abbreviation of) the name of the institution/collector.

1. Read `references/mss_locations.tsv` and check whether the holding institution is already in OpenITI. If yes, reuse the existing LocationID (e.g. `MS0972JerusalemNLI`, `MS0044LondonBL`, `MS0093KabulANA`).
2. If new, propose: `MS` + 4-digit country calling code + city in OpenITI Latin transliteration + institution abbreviation. Document the abbreviation choice — short, distinctive, not already in use.
3. Use `MS0000Unknown` for unknown holdings, `MS0000UnknownPrivate` for unknown private collectors (precedented in the corpus; do not invent your own placeholder).

### Step MSS.2: Construct the ShelfmarkID

Per the rules: take the institution-given shelfmark and replace any internal separators with `_`. Example: `Ms.Heb.8333.113` → `Heb8333_113`. If a single shelfmark covers multiple distinct text units (e.g. recto vs. verso, or page-range fragments), append a clarifying suffix as in the corpus precedents (e.g. `Heb8333_113Recto`).

Always read `references/mss_objects.tsv` to check whether the same shelfmark is already represented; if so, the new file is a different transcription of an existing object — reuse the LocationID + ShelfmarkID and only the VersionID and language tag change.

### Step MSS.3: VersionID and Lang

Same as Phases 3 and 4, with the language-tag digit semantics from the MSS rules: `1` undefined, `2` normalised, `3` diplomatic. Ask the historian explicitly which transcription type applies.

---

## Output report format

Always emit the proposal as a structured report. Example:

```
=== OpenITI URI Proposal ===

Subcorpus: Arabic printed text (ara)

Existing-author audit:
  Strong  | 0597IbnJawzi   | 'Abd al-Rahman b. 'Ali ibn al-Jawzi, d. 597 AH
            Match basis: nisba "IbnJawzi" + death year exact + ism "Abd al-Rahman" matches.
            → Reuse this AuthorID.
  (1 candidate; no other plausible matches.)

Existing-book audit (under 0597IbnJawzi):
  Moderate | 0597IbnJawzi.Muntazam | "al-Muntazam fi Ta'rikh al-Muluk wa-l-Umam"
            Match basis: distinctive keyword "Muntazam".
            → Likely the same work; please confirm.

Proposed URI (rank 1, Strong):
  0597IbnJawzi.Muntazam.Shamela0099999-ara1
    AuthorID: 0597IbnJawzi    [reused, see audit above]
    BookID:   Muntazam        [reused, see audit above]
    VersionID: Shamela0099999 [new; next available Shamela ID per source]
    LangTag:  ara1            [Arabic, first version]

Collision check: not present in OpenITI_metadata_2025-1-9.tsv ✓

Flags for barzakh review:
  - Confirm Shamela0099999 is the correct source ID (could not verify without
    access to the Shamela catalogue).
  - Edition basis (worldcat permalink) needed for YML-1 80#VERS#BASED####.

YAML-1 stub:
  00#VERS#URI######: 0597IbnJawzi.Muntazam.Shamela0099999-ara1
  80#VERS#BASED####: <permalink to printed edition — to be filled by contributor>
  90#VERS#ANNOTATOR: <annotator name>
  90#VERS#DATE#####: 2026-05-06
  90#VERS#ISSUES###: NO_MAJOR_ISSUES
```

If multiple candidate URIs are roughly equally good (e.g. the historian is unsure between two shuhra forms), emit ranks 1, 2, 3 with their own reasoning blocks and ask the historian to choose.

---

## Confidence grading scheme

Apply throughout:

- **Strong** — Multiple corroborating signals (e.g. Arabic name match + death year exact + existing OpenITI precedent for the shuhra). Use when the proposal is essentially mechanical.
- **Moderate** — Plausible but based on limited evidence (e.g. nisba match but unverified ism, or transliteration-variant match where the OpenITI form differs from the input convention).
- **Weak** — Speculative (e.g. only a death-year overlap, or a generic shuhra component shared with multiple unrelated authors). Always pause for a human decision when the top candidate is Weak.

Always state the basis for the grade in the same line.

---

## Source limitations and caveats

- The reference tables in `references/` are derived from the **9 January 2025** corpus snapshot. Texts added to OpenITI after that date will not appear in audits. The skill should disclose this date in every proposal report and recommend a final cross-check against the live corpus before opening a barzakh PR.
- Death-year metadata in OpenITI sometimes reflects scholarly disputes; an author URI may use a year that was canonical at corpus-creation time but has since been revised. Treat year mismatches of ±5 years across periods of disputed dating as worth surfacing rather than dismissing.
- Transliteration in the corpus is internally consistent but not standardised by an external authority (it is a Romanov-school convention rather than IJMES or Library of Congress). Inputs in any other system must be normalised before comparison; never propose a new shuhra in a different system.
- The reference tables include only the OpenITI snapshot — they do not cover authors known to historiography but absent from OpenITI. Matching against the corpus tells you about *the corpus*, not about *the literature*.
- The `MSS` subcorpus is much smaller (433 entries, 21 locations) and conventions are still evolving; treat MSS-side outputs as Moderate by default.

---

## Known limitations

- **The skill cannot create accounts, fork repositories, or open pull requests.** It produces a URI proposal and a YML stub. The contributor still has to follow the barzakh workflow described in Section 3 of the OpenITI documentation (fork barzakh, upload files, raise an "Added new text" issue, wait for the corpus manager).
- **It cannot verify that a proposed `Shamela####` (or other source-collection) ID is the correct one in that collection** — it can only verify the prefix shape and check that the full VersionID is not already in use. Verifying source-collection IDs requires access to the source library.
- **For living or 21st-century authors**, OpenITI does not yet have a standard for prospective death dates; the skill flags these for a corpus manager rather than guessing.
- **For non-Arabic/Persian/manuscript languages**, the skill assumes ISO 639-2 codes but cannot validate non-printed-script conventions beyond the 17 tags currently in the corpus.
- **The duplicate-author detector is fuzzy and conservative**, but it can still miss matches where the corpus has the author under a different shuhra than the input describes (e.g. corpus uses ism + nisba; input gives only laqab). The skill mitigates this by always surfacing the top 3 candidates regardless of confidence — but the human must read them.
- **The skill does not assign passage IDs** (the 6th URI element in the rules document, lines 450–452); those are out of scope and belong to the mARkdown annotation workflow.
- **Output is a proposal, not a final URI.** The corpus manager (per the rules document, currently Lorenz Nigst and Peter Verkinderen) is the assigning authority. A historian should treat every URI emitted by this skill as "subject to review."

---

## Refreshing the corpus snapshot (lint procedure)

The lookup tables in `references/` are **derived data**. They must stay in sync with whatever OpenITI corpus snapshot the historian considers authoritative. Treat refreshing them as a lint step that runs whenever a newer snapshot is available — typically before a fresh batch of URI assignments.

To refresh:

```bash
# Drop the new snapshot anywhere (e.g. into references/) and run:
python3 references/regenerate_lookups.py /path/to/OpenITI_metadata_<NEW-DATE>.tsv

# Or, if you have already replaced the bundled TSV in references/:
python3 references/regenerate_lookups.py
```

The script will:

1. **Back up** the current derived tables (`authors.tsv`, `books.tsv`, `mss_objects.tsv`, `mss_locations.tsv`, `version_id_prefixes.tsv`, `language_tags.tsv`) to `references/_archive_<timestamp>/`.
2. **Regenerate** all six tables from the new snapshot.
3. **Reconcile** `pending_authors.tsv` and `pending_books.tsv` with the new corpus: any pending entry whose URI now appears in the regenerated tables is removed (it has graduated into the official corpus); any entry still not in the corpus is preserved (still pending barzakh review). The script prints both lists.
4. **Copy** the new snapshot into `references/` if it was supplied from outside.

A `--dry-run` flag is available for inspecting changes before writing.

The skill must run this lint check (or confirm it is unnecessary) at the start of every URI-assignment session. The Desktop's auditability principle requires the historian to know what corpus state the proposal was generated against.

---

## References (`references/` folder)

The skill expects these files alongside SKILL.md:

| File | Purpose |
|------|---------|
| `OpenITI_metadata_<DATE>.tsv` | Full corpus snapshot — used for the final collision check on assembled URIs. The bundled file is dated 2025-01-09; the historian may replace it with a newer release. |
| `authors.tsv` | Unique author URIs with Arabic and Latin name fields, death year, shuhra, n_books, n_versions. Derived from the snapshot. The Phase 1 lookup table. |
| `books.tsv` | Unique book URIs (author × book) with Arabic and Latin titles. Derived. The Phase 2 lookup table. |
| `mss_objects.tsv` | MSS object URIs with location, shelfmark, institution. Derived. |
| `mss_locations.tsv` | Known MSS holding locations with country code and institution names. Derived. |
| `version_id_prefixes.tsv` | Version-ID prefixes seen in the corpus, with counts and an example for each. Derived. The Phase 3 lookup table. |
| `language_tags.tsv` | Language tags seen in the corpus, with frequency. Derived. Phase 4 lookup. |
| `yml_templates/template_yml1_version.yml` | Empty YML-1 (version record) template, used by Phase 6.2 to generate per-version YAML files. Field schema follows the OpenITI documentation. |
| `yml_templates/template_yml2_book.yml` | Empty YML-2 (book record) template, used by Phase 6.2 when a new book is minted. |
| `yml_templates/template_yml3_author.yml` | Empty YML-3 (author record) template, used by Phase 6.2 when a new author is minted. |
| `uri_assignment_rules.md` | The OpenITI documentation excerpt (Section 2 of the corpus documentation), referenced by section throughout. |
| `regenerate_lookups.py` | The lint script: regenerates all derived tables from a new snapshot and reconciles any leftover pending tables. Documented inline. |

The `references/pending_authors.tsv`, `references/pending_books.tsv`, and `references/pending_versions.tsv` files from skill versions 1.x are **deprecated** in favour of the campaign folders described in the next section. They can be safely deleted by a maintainer; `regenerate_lookups.py` still reconciles them if present, for backward compatibility.

## Campaign data (`new_assignments/` folder)

The skill records accepted URIs into the active campaign folder under `new_assignments/`. Structure:

| Path | Purpose |
|------|---------|
| `new_assignments/.active_campaign` | Single-line file naming the active campaign folder. Read by the Pre-flight step. |
| `new_assignments/<campaign>/authors.tsv` | Campaign log of accepted new author URIs. Read alongside `references/authors.tsv` in Phase 1. |
| `new_assignments/<campaign>/books.tsv` | Campaign log of accepted new book URIs. Read alongside `references/books.tsv` in Phase 2. |
| `new_assignments/<campaign>/versions.tsv` | Canonical record of every URI accepted in the campaign. Used by the Phase 5 collision check. |
| `new_assignments/<campaign>/yml/<uri>.yml` | YML files generated by Phase 6.2 (one YML-1 per version; one YML-2 per new book; one YML-3 per new author). |
| `new_assignments/_archive/<previous-campaign>/` | Past campaigns kept for reference after their URIs have been ingested into the corpus. |

When the skill makes a decision, it should cite which reference file informed it — this is part of the auditability commitment. Example: "Per `version_id_prefixes.tsv`, the prefix `LMN` has 20 entries; the next sequential ID would be `LMN20251119` (assuming today's date)." Or: "Per `pending_authors.tsv`, you accepted `1450FulanFulani` in your session of 2026-04-30, so I'm reusing that AuthorID."

---

## Changelog

- **v2.0** (6 May 2026) — Major architecture change: the skill now lives inside a git repository that is also the collaboration mechanism for a team of annotators. Added "The campaign workflow" section describing the per-URI cycle (pull → assign → write campaign TSVs + YML → pull again → commit → push) and the per-campaign cycle (campaign opens → annotators assign → corpus release ingests → next campaign opens). Pre-flight step now starts with `git pull` and reads `new_assignments/.active_campaign` to identify the active campaign. Phases 1.2, 2.2, and 5 read from `new_assignments/<campaign>/*.tsv` instead of from `references/pending_*.tsv` (deprecated). Phase 6 rewritten: appends to campaign TSVs and generates real YML-1 (always), YML-2 (if new book), and YML-3 (if new author) files using templates in `references/yml_templates/`. New Phase 7: `git pull --rebase` + `git add` + `git commit` + `git push`, each with confirmation. Skill executes git commands itself, prompting for confirmation before any network operation.
- **v1.2** (6 May 2026) — `regenerate_lookups.py` now reconciles `pending_versions.tsv` in addition to `pending_authors.tsv` and `pending_books.tsv`. Verified end-to-end with a synthetic-snapshot round-trip: a new author URI accepted in one session is correctly reused on the next session via `pending_authors.tsv`, then graduates out of pending after a refresh that includes the merged version.
- **v1.1** (6 May 2026) — Added a pre-flight lint step (Pre-flight section) that confirms the lookup tables are current before any URI work begins. Added Phase 6 (Record the assignment), which appends accepted URIs to `pending_authors.tsv`, `pending_books.tsv`, and `pending_versions.tsv` so the skill can reuse them across calls in the same session and across sessions until merged. Updated Phases 1.2, 2.2, and 5 to read the pending tables alongside the corpus tables. Added the "Refreshing the corpus snapshot" section with the `regenerate_lookups.py` script that regenerates derived tables from a new TSV and reconciles pending entries (graduated entries drop out; still-pending entries persist).
- **v1.0** (6 May 2026) — Initial draft. Covers ara/per printed, MSS, and translations. Six-phase architecture with mandatory pause after the duplicate-author audit. Reference tables derived from `OpenITI_metadata_2025-1-9.tsv`.
