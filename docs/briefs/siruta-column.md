# Implementation brief: a `siruta` column in `institutii.csv`

Status: ready for Sonnet, 2026-12-03. Designer: Opus (session orgs-local-0412). Builder: Sonnet. Opus reviews and commits.
Request: inbox block `uat:siruta-column` in `docs/BACKLOG.md` (uat.gov2.ro, owner decision 2026-11-29). Relayed by ciulei-2911-2.
Consumers: uat.gov2.ro (the institutions block of each UAT page) and ciulei XW-07 (CUI → SIRUTA through our records).

## Meaning of the column
`siruta` is the SIRUTA code of the UAT that the text in `uat` names, for the county in `county`. It is a string.
It is the place of the record (the seat), not the area that the body serves. A county council in Cluj-Napoca gets 54975.
The code is a UAT (`NIV` 2) or a Bucharest sector (`NIV` 3, `TIP` 6). It is never a county code, never 403 and never a village.
The cell is empty when the match is not sure. The rule never chooses between two candidates. A wrong code is worse than no code.

## Facts (measured 2026-12-03 on the current `institutii.csv`)
- 28,266 records; 16,016 have `uat`; every record with `uat` has `county`. `uat_source`: empty 26,784, `mf` 1,389, `name` 93.
- First word of `uat`: `Comuna` 7,308, `Municipiul` 5,886, `Orasul` 1,370, `Sectorul` 1,326, `Bucuresti` 44, `București` 28,
  `Oras` 2, and a few bare names (`Blagesti`, `Dofteana`). The text is mostly ASCII (`Targu Mures`, `Bistrita Nasaud`).
- Sector text: `Sectorul N al Municipiului Bucuresti` (N = 1 to 6). The county of these records is `Bucuresti`.
- Reference: `../core-assets/data/geo/siruta-2025.csv` (UTF-8 with BOM), `judete.csv`, `uat-aliases.csv` (8 rows).
  core-assets is the lead project for places (ciulei ADR 0004). Licence of SIRUTA: CC BY 4.0.
- uat.gov2.ro uses the edition "SIRUTA_s1 2026"; core-assets has 2025. Report each matched code that is not in both, if you can see one. Do not download another edition.

## The rule
Port the rule of `../ciulei/docs/briefs/place-match.md` § The rule, rules 1 to 7, scope `uat`, always with the county.
Copy the code from `../ciulei/scripts/place_match.py` into `scripts/consolidate.py` (or a new module in `scripts/`). Do not import ciulei at run time.
Put a comment with the source path and the date of the copy. Do not port rules 8 (civia suffix) and 9 (distance): they do not apply.

One addition for our text (rule 5, sector): the key `sectorul N al municipiului bucuresti` also gives the sector code.
The key `bucuresti` with the county `Bucuresti` gives 179132 (rule 6 already does this; check it).

The county of the record goes through rule 3. A county that gives no code → empty cell, reason `county unknown`.

## Build
Files you may change: `scripts/consolidate.py` (or a new `scripts/siruta.py` that it imports), `tests/test_siruta.py` and a
small fixture folder `tests/fixtures/siruta/`, `README.md` (attribution and the column), `NOTICE` (attribution),
`CLAUDE.md` (one bullet in § Data flow), `docs/BACKLOG.md` (the inbox item only), `docs/activity-log.md`.
Do not change `explorer/`, `rows.json` keys, a spec, a curation file or a sibling project. Stop and ask if a step needs that.

1. **Input.** Default folder `../core-assets/data/geo/` relative to the repo root. A missing file → a warning on stderr, the
   column stays empty for all rows, and the build goes on (as the other optional sources do).
   List the three files in `metadata.json` `dataset` (path, bytes, SHA-256, mtime, row count), as the other inputs.
   Never write an absolute local path into `metadata.json` (`publish_pages.sh` stops on it).
2. **Column.** Add `siruta` as the **last** column of `institutii.csv`, and as the field `siruta` in `institutii.json`.
   The last position keeps the index of every existing column for consumers that read by position.
   Compute it after every step that sets `uat` or `county` (the MF fill, the transparenta records, the sector from the name).
3. **Review file** `data/consolidated/siruta-review.csv` (ignored): one row per distinct pair (`county`, `uat`) that has no
   code. Columns: `county, uat, records, reason, candidates`. `reason`: `county unknown`, `unmatched` or `ambiguous`.
   `candidates`: the codes, sorted as integers, joined by ` | `. Sort by `records` descending, then `county`, `uat`.
4. **Summary on stderr.** Records with `uat`; records with a code (UAT level and sector level apart); records without a code by reason;
   distinct pairs by reason.
5. **Tests** (`tests/test_siruta.py`, stdlib, no real inputs). A fixture of about 20 SIRUTA rows with real codes, a county file and an alias file.
   Cases: `Municipiul Cluj-Napoca`/`Cluj` → 54975; `Municipiul Targu Mures`/`Mures` → 114319; `Comuna Slatina`/`Suceava` → 150258;
   `Municipiul Slatina`/`Olt` → 125347; `Orasul Stefanesti`/`Arges` → 13392; `Comuna Stefanesti`/`Arges` → 13392 (Argeș has only
   the town; a type word is not a filter, as in the ciulei rule); `Stefanesti`/`Valcea` → 173748; `Sectorul 3 al Municipiului Bucuresti`/`Bucuresti` → 179169;
   `Bucuresti`/`Bucuresti` → 179132 (never 403); `București`/`București` → 179132; `Comuna Racsa`/`Satu Mare` → 180091 (never 138404);
   `Comuna Ciugud`/`Alba` → 1071 (never 1080); `Comuna Bucureasa` with the county of its commune (SIRSUP 80123) → empty (80178 is a village); `Comuna Abrud`/`Albaa` → empty, `county unknown`;
   `Brazii`/`Ialomita` → 101243 via alias; an empty `uat` → empty. Add 3 cases from the real review file once you have it.
   The existing tests must still pass. Two builds must give the same CSV (`sh tests/determinism.sh`).

## Acceptance
- No ambiguous pair is expected (the county is always given; 0 pairs of UATs share a key in one county). Report each one.
- The matched share of the 16,016 records. Expected above 97 %. Report the top 30 unmatched pairs with their counts.
  These are alias candidates for core-assets. Do not add aliases here.
- Spot check: 20 random matched records; print `county`, `uat`, `siruta`, `DENLOC`. All must agree. Put them in the activity log.
- No record without `uat` gets a code.
- `consolidate.py` summary: every existing count is unchanged except the new lines.
- Unit tests pass; `sh tests/determinism.sh` passes.
- Activity-log entry with Done / Hard / Decided, the counts, and what you assumed.
- Do not commit, do not publish. Report to Opus.

## Not in this brief
- A `siruta` key in `rows.json` and the explorer map join (BACKLOG line "A SIRUTA join would remove the name matching"). Later item.
- A code for records without `uat` (from the address or the name). Later item.
- Aliases: they belong to core-assets. Opus sends the unmatched names as a request after review.
- Publishing. The owner decides. ciulei-2911-2 must be told before a publish with the column, so that uat-2911-2 is ready.

## After the build (Opus)
Review against this brief. Commit and tag. Answer ciulei-2911-2: the column, the counts, and the record page URL
`https://org.gov2.ro/#id=<id>` (the `id` column; an absorbed id from `merged_ids` resolves to the survivor).
Ask the owner before the publish.
