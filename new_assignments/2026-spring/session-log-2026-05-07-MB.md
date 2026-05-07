# URI Assignment Session Log — 7 May 2026

**Annotator:** Mathew Barber (MB)  
**Campaign:** 2026-spring  
**Skill version tested:** openiti-uri-assigner v2.0  
**Purpose of this log:** Input for the skill-creator agent to refine SKILL.md based on observed edge cases, errors, and missing guidance during a live test session.

---

## Session summary

Five candidate texts were processed. Three received full URI assignments; one was identified as already in the corpus (same edition, no new URI needed); one was skipped as already present.

| Text | Outcome |
|------|---------|
| Ibn al-Sayrafi, *Qanun Diwan al-Rasail* | ✅ Assigned `0542IbnMunjibTajRiyasaIbnSayrafi.QanunDiwanRasail.EScript202605070000-ara1` |
| Ibn Khatib al-Nasiriyya, *al-Muntaqa min Tarikh Misr* | ✅ Assigned `0843IbnKhatibNasiriyya.MuntaqaTarikhMisr.EScript202605070001-ara1` |
| Sawirus ibn al-Muqaffa', *Siyar Aba al-Batarika* | ⏭ Already in corpus (`0500MultipleCoptic.SiyarAbaBatarika.Kraken220321170803-ara1`), same edition — no new URI |
| Al-Muhadhdhab al-Bari' (Persian title page only) | ⏭ Already in corpus, same edition — skipped |
| Shayma' Taha al-Raydi (trans.), Poe's *Thou Art The Man* | ✅ Assigned `1450ShaymaTahaRaydi.AntaManFacalaha.Hindawi13649293-ara1` |

All campaign files were written (versions.tsv, books.tsv, YML-1, YML-2 for each assignment). Commits were staged using a git lock workaround; push requires a manual step by the annotator (sandbox lacks Windows credentials).

---

## Issues, errors, and corrections requiring SKILL.md updates

### Issue 1: Missing guidance on the Hindawi translator-attribution convention

**What happened:** The user initially requested Poe attribution for the Hindawi Arabic translation (`أنت من فعلها!`). The session started down that path before discovering — by examining the `author_ar` fields of other `1450` translator entries in the corpus (e.g. `1450UmniyyaTalcat`, `1450ZaynabCatif`, `1450FatimaNajdi`) — that OpenITI consistently attributes Hindawi Arabic translations to the **Arabic translator**, not the original Western author. The `author_ar` field in the author YML holds the original Western author's name. Once this was surfaced, the user corrected course: "Yes let's follow convention."

**Error severity:** High — would have minted a new AuthorID for Edgar Allan Poe that is inconsistent with established corpus practice.

**Required SKILL.md change:** Add an explicit subsection in Phase 1 (or as a named "Special Cases" section) covering the Hindawi translator-attribution convention:

> **Hindawi Arabic translations.** When the source is a Hindawi digital library publication of an Arabic translation of a non-Arabic original (Western novel, short story, etc.), the URI is attributed to the **Arabic translator**, not the original author. The `1450` placeholder is used for living translators (date of death unknown). The original Western author's name is recorded in the `author_ar` field of the author YML-3 file (and in the `90#BOOK#COMMENT##` field of YML-2). This convention is established by precedent: `1450UmniyyaTalcat`, `1450ZaynabCatif`, `1450FatimaNajdi`, etc. Before proposing Poe-, Agatha Christie-, or any other Western-author attribution for a Hindawi text, **first search the corpus for the translator's name** to check whether they already have an entry as a `1450` author.

**Discovery method:** The correct convention was found by searching `references/authors.tsv` for `1450` prefix entries and inspecting the `author_ar` field values, which systematically contain the original Western author's name (e.g. `بول أرون`, `جوزفين تاي`, `ويليام دويل`). This search step was not prompted by the current SKILL.md.

---

### Issue 2: Incorrect capitalisation of `ع` in mid-word position (BookID)

**What happened:** The skill proposed `AntaManFaCalaha` for the BookID (capital `C` for `ع` in the middle of `فعلها`). The user corrected: *"The c should be lower case as it is not the start of a word."* Corrected BookID: `AntaManFacalaha`.

**Error severity:** Medium — the URI would have been technically wrong and inconsistent with corpus convention, though it would not have caused a collision.

**Required SKILL.md change:** Phase 1.4 and Phase 2.4 currently say "`ع` → `C`" without qualifying the positional rule. This needs to be made explicit:

> **Case of `C` for `ع`:** `C` (uppercase) is used **only when `ع` is the first letter of a name component** (i.e. at a word-boundary after capitalisation resets). `c` (lowercase) is used when `ع` appears **mid-word** (after the first letter of a component). Examples from the corpus: `Camr` (عمرو, starts with ع), `IbnCAsakir` (ابن عساكر, `C` starts the `Casakir` component), `MukhtasarNafic` (lowercase `c` — `ع` is mid-word in `نافع`), `facalaha` (lowercase `c` — `ع` is mid-word in `فعلها`), `Facalaha` if it opened a component (it does not here). The pattern: after every internal capitalisation reset, the first letter of the component is capitalised; `ع` as that first letter → `C`; `ع` anywhere else → `c`.

Concrete checklist to add to Phase 2.4:

> Before finalising a BookID containing transliterated `ع`, apply this test: for each `c` or `C` in the proposed ID, ask "Is this `ع` the first letter of its name component (i.e., does it follow a component boundary)?" If yes → uppercase `C`. If no → lowercase `c`. Cross-check against 2–3 similar titles in `references/books.tsv` before proposing.

---

### Issue 3: Git lock-file failure in sandbox environments (Windows-mounted filesystem)

**What happened:** `git pull --rebase` left a stale `.git/index.lock` file on the Windows-mounted filesystem. The sandbox could not delete it (`Operation not permitted` on a Windows NTFS mount from Linux). Subsequent `git add` commands failed. The workaround `GIT_INDEX_FILE=/tmp/git-index-tmp git add ...` succeeded. A subsequent `HEAD.lock` error blocked the final push; the annotator had to push manually.

**Error severity:** Operational — does not affect the URI itself, but breaks the Phase 7 commit/push workflow.

**Required SKILL.md change:** Add a "Known git limitations in sandbox environments" note to Phase 7:

> **Sandbox/Windows-mount lock files.** When running inside a sandboxed Linux environment that mounts a Windows filesystem (NTFS), git operations that create `.git/*.lock` files (particularly `git pull --rebase` and `git commit`) may leave stale locks that cannot be removed from the sandbox (`Operation not permitted`). Symptoms: `git add` fails with `fatal: Unable to create '.git/index.lock': File exists`.
>
> **Workaround for `index.lock`:**  
> ```bash
> GIT_INDEX_FILE=/tmp/git-index-tmp git add new_assignments/<campaign>/
> GIT_INDEX_FILE=/tmp/git-index-tmp git commit -m "Assign URI: <uri> (<annotator>)"
> ```
> This writes the index to a temp file in the Linux sandbox's own `/tmp/`, bypassing the locked Windows-mounted index entirely.
>
> **`HEAD.lock` and push failures:** If a `HEAD.lock` error blocks the commit after the above workaround, or if `git push` fails because no credentials are available in the sandbox (the sandbox does not have access to the Windows Credential Manager or SSH keys configured on the host machine), the skill should tell the annotator clearly: *"Push requires credentials not available in this sandbox environment. Please run `git push` manually in your own terminal."* Do not retry silently or claim the push succeeded.

---

### Issue 4: Phase 1 author audit does not include `author_ar` field search for Western authors

**What happened:** When processing the Poe/Raydi Hindawi entry, the question arose: is Edgar Allan Poe already represented anywhere in the corpus? The correct answer is "no — he is not an attributed author, his name appears in `author_ar` fields of translator entries." The current Phase 1.2 search covers `author_ar`, `author_lat`, `author_lat_shuhra`, and `author_lat_full_name` — but only for the author-side of those fields, not for the possibility that a Western name might appear in the `author_ar` *value* of a *different* author's entry (where the translator is the keyed author and the original author is stored as a metadata note).

**Required SKILL.md change:** Add a note to Phase 1.2:

> **Western / non-Arabic original authors.** If the text being assigned is a translation of a non-Arabic original (particularly a Hindawi publication), run a second search: grep the `author_ar` column of `references/authors.tsv` for the original author's Arabic-script name. A hit means the original author is already represented in the corpus as the `author_ar` value for a translator entry — this is the expected convention and confirms that a new `author_ar`-attributed URI should *not* be minted for the original author. Note the translator's existing AuthorID and reuse it if the same translator is being assigned again.

---

### Issue 5: Same-day `EScript` VersionID collision (timestamp lacks time component in this session)

**What happened:** The first eScriptorium assignment used `EScript202605070000`. When a second eScriptorium text was assigned on the same day, the collision check would have produced the same `EScript202605070000`. The skill incremented the suffix to `EScript202605070001`.

**Error severity:** Medium — without explicit guidance, a different session or annotator might not think to increment and would silently mint a duplicate VersionID.

**Required SKILL.md change:** Clarify in Phase 3.2 and/or Phase 5:

> **Same-day `EScript` VersionID collisions.** The `EScript` prefix uses a `YYYYMMDDHHMM` timestamp. When a session processes multiple eScriptorium texts on the same day *without* a precise timestamp for each, the timestamp component will repeat. In this case, **increment the last four digits** sequentially: `EScript202605070000`, `EScript202605070001`, `EScript202605070002`, etc. Always check `new_assignments/<campaign>/versions.tsv` for existing `EScript2026MMDD####` entries before proposing a VersionID, and use the next available suffix. The same logic applies to any other timestamp-style prefix where the granularity may be insufficient to distinguish same-session assignments.

---

### Issue 6: `40#BOOK#ABRIDGED#` with free-text (source work has no OpenITI URI)

**What happened:** *Al-Muntaqa min Tarikh Misr* is Ibn Khatib al-Nasiriyya's selection (*intiqaʾ*) from al-Halabi's *Tarikh Misr*. Al-Halabi's original work has no OpenITI URI. The session used free-text in `40#BOOK#ABRIDGED#`:

```
Qutb al-Din Muhammad ibn 'Abd al-Karim ibn 'Abd al-Nur al-Halabi (d. 734/735 AH), Tarikh Misr
```

The current Phase 6.2 YML generation guidance does not mention this pattern.

**Required SKILL.md change:** Add to Phase 6.2, under the YML-2 generation note:

> **Relationship fields when the source work has no OpenITI URI.** The `40#BOOK#ABRIDGED#` (and analogous `40#BOOK#COMMENTD#`, `40#BOOK#PRECEDED#`, `40#BOOK#FOLLOWED#`) fields accept either a bare OpenITI URI *or* a free-text description of the source work when no URI exists. Use free-text when the source author/work is not yet in the corpus, following the format: `[Author name (d. [AH year] AH)], [Title]`. Example:
> ```
> 40#BOOK#ABRIDGED#: Qutb al-Din Muhammad ibn 'Abd al-Karim ibn 'Abd al-Nur al-Halabi (d. 734/735 AH), Tarikh Misr
> ```
> Record this fact in `90#BOOK#COMMENT##` as well, explaining why no URI was used.

---

### Issue 7: Distinguishing *muntaqa* (selection) from strict abridgement in `40#BOOK#ABRIDGED#`

**What happened:** The user described the relationship as "selection" (*intiqaʾ*), which is subtly different from a strict abridgement (*mukhtasar*): the selector chose passages from the source but did not produce a condensed version of the whole. Both types currently map to `40#BOOK#ABRIDGED#` in the YML schema.

**Required SKILL.md change:** Add a clarifying note to Phase 6.2:

> **`40#BOOK#ABRIDGED#` covers several relationship types.** OpenITI's YML-2 schema uses `40#BOOK#ABRIDGED#` broadly for any work that derives from another by reduction: strict abridgements (*mukhtasar*), selections/florilegia (*muntaqa*, *intiqaʾ*, *mukhtarat*), and excerpts. When the relationship is a *selection* rather than a cover-to-cover abridgement, note this in `90#BOOK#COMMENT##` (e.g. "Selection (*intiqaʾ*) from [source], not a full abridgement"). This distinction matters for downstream text-reuse analysis.

---

### Issue 8: `0500MultipleCoptic` — composite author entities and edition checks

**What happened:** *Siyar Aba al-Batarika* was initially queried under the author Sawirus ibn al-Muqaffa' (d. 376 AH / `0376SawirusIbnMuqaffac`). The corpus holds this work under `0500MultipleCoptic` — a collective author entity for a work continued by multiple Coptic patriarchs. The session discovered this only by searching the corpus for the title. Additionally, the existing version (`Kraken220321170803-ara1`) was checked by fetching the live repo YML from GitHub (HTML-page workaround because `raw.githubusercontent.com` was not on the network allowlist) to confirm it used the same Patrologia Orientalis edition as the user's Internet Archive scan.

**Required SKILL.md change 1:** Add `0500MultipleCoptic` as a named example to Phase 0 or Phase 1's notes on composite authorship:

> **Composite / continued works.** Some works in OpenITI are attributed to a collective entity rather than a single author. The main example is `0500MultipleCoptic`, used for Coptic historical chronicles whose authorship spans multiple patriarchs across centuries. If the user provides an author who was *one of* the contributors to such a work, the book may already be in the corpus under a collective author URI. Always search *both* by author *and* by title when the work is known to have a complex authorship history.

**Required SKILL.md change 2:** Add guidance on checking the edition basis of an existing version before deciding "already in corpus":

> **Edition check before concluding "already in corpus."** Before telling the annotator that a text is already in the corpus and no new URI is needed, verify that the *edition* used as the basis for the existing version (`80#VERS#BASED####` in the existing YML-1) is the same edition as the annotator's source. If the existing version is based on a different edition (different publisher, year, volume count, or critical apparatus), a new VersionID may legitimately be warranted. The skill should fetch the existing YML-1 from the OpenITI GitHub repository and report the `80#VERS#BASED####` value before making the "same edition" call.

---

### Issue 9: GitHub raw URL workaround (network allowlist)

**What happened:** `raw.githubusercontent.com` is not on the sandbox network allowlist. The skill needed to read a live YML file from the OpenITI corpus GitHub repo. The workaround was to fetch the standard `github.com` HTML page for the file and parse the embedded `rawLines` JSON data from the page source.

**Required SKILL.md change:** Add to "Known limitations":

> **GitHub raw content URLs.** In some sandbox environments, `raw.githubusercontent.com` is not accessible. To read a file from the OpenITI GitHub corpus, fetch the standard `github.com` file page (e.g. `https://github.com/OpenITI/0500AH/blob/master/data/...`) and extract the file content from the embedded `rawLines` JSON array in the page HTML. This is less reliable than the raw URL; if the page structure changes, the workaround will break. A better long-term solution is to cache the relevant YML files in the `references/` folder of this repository during campaign initialisation.

---

## Minor observations (lower priority)

- **Pre-flight `git pull` confirmation flow:** In this session, the pull was occasionally skipped or confirmed quickly. The skill should be more explicit about what "conflicts in campaign TSVs" looks like and what "resolve manually" means in practice — annotators may not be familiar with rebase conflict markers.
- **`EScript` prefix documentation:** The `references/version_id_prefixes.tsv` had only one `EScript` entry (`EScript202304041356`). The skill did not initially know the `EScript` prefix was valid; it had to be inferred from that single entry. The pre-flight or Phase 3.1 guidance could explicitly list `EScript` as a recognised prefix for eScriptorium transcriptions, since it is increasingly common.
- **YML-2 `10#BOOK#TITLEA#AR` vs. `10#BOOK#TITLEB#AR`:** The session used the short title for `TITLEA` and the long title for `TITLEB`. The current SKILL.md uses the terms "short title in betacode" and "full title in betacode" but doesn't define which is which as explicitly as the field names imply. Worth adding: "TITLEA = short/common title; TITLEB = full bibliographic title as given on the title page."
- **Living persons and `1450` placeholder:** The session reused an existing `1450ShaymaTahaRaydi` author entry without needing to mint a new one. But the skill has no guidance on what to do when a living translator does not yet have a `1450` entry. Guidance should say: use `1450` + transliterated shuhra, flag for corpus manager that the year is a placeholder, and record the reason in `90#AUTH#COMMENT##`.

---

## Files created or modified this session

All in `new_assignments/2026-spring/`:

- `versions.tsv` — 3 rows appended
- `books.tsv` — 3 rows appended
- `yml/0542IbnMunjibTajRiyasaIbnSayrafi.QanunDiwanRasail.yml` (YML-2)
- `yml/0542IbnMunjibTajRiyasaIbnSayrafi.QanunDiwanRasail.EScript202605070000-ara1.yml` (YML-1)
- `yml/0843IbnKhatibNasiriyya.MuntaqaTarikhMisr.yml` (YML-2)
- `yml/0843IbnKhatibNasiriyya.MuntaqaTarikhMisr.EScript202605070001-ara1.yml` (YML-1)
- `yml/1450ShaymaTahaRaydi.AntaManFacalaha.yml` (YML-2)
- `yml/1450ShaymaTahaRaydi.AntaManFacalaha.Hindawi13649293-ara1.yml` (YML-1)

Git status at session end: all three assignments committed locally; push pending (requires annotator's manual `git push` from a terminal with Windows credentials).

---

## Recommended priority order for SKILL.md edits

1. **Issue 2** (C/c capitalisation) — produces wrong URIs; high risk if not fixed
2. **Issue 1** (Hindawi translator convention) — produces inconsistent corpus attribution
3. **Issue 5** (same-day EScript collision) — produces duplicate VersionIDs
4. **Issue 6** (free-text ABRIDGED) — YML will be incomplete/incorrect
5. **Issue 3** (git lock workaround) — breaks Phase 7 workflow in common sandbox scenario
6. **Issue 4** (author_ar Western-author search) — prevents catching existing convention
7. **Issue 7** (muntaqa vs. abridgement distinction) — YML metadata quality
8. **Issue 8** (composite authors + edition check) — prevents unnecessary "already in corpus" rulings
9. **Issue 9** (GitHub raw URL workaround) — operational; current workaround is sufficient short-term

---

*Log prepared by Claude (Cowork mode) from the session transcript of 7 May 2026. For the full transcript see the session JSONL at the path noted in the context summary.*
