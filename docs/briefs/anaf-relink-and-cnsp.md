# Implementation brief: keep links across ANAF list changes; link the CNSP institutions

Status: ready for Sonnet, 2026-12-05. Designer: Opus. Owner decision (2026-12-05): "Both, one build". Part A first, then Part B.
Backlog: "Regression of the ANAF list of 01.11.2026" and "Inbox from ciulei: CNSP links" in `docs/BACKLOG.md`.
Before you start, read `CLAUDE.md` (Data flow, How consolidation works) and `docs/briefs/anaf-list-update.md`.

## Part A — links lost when ANAF renames or drops a record

### Facts
- The linker (`Linker` in `scripts/consolidate.py`) links source rows (ROePAS, Registrul, ANI, posturi) by name to ANAF rows only.
- The ANAF list of 01.11.2026 renamed 31 kept CIFs and dropped 16 CIFs. ciulei measured: 9 posturi slugs lost their link (8 gained).
  ANI links are lost too (A4400816 and A17803896 lost `declaratii`).
- Rename examples: A17803896 `SCOALA GIMNAZIALA RAU SADULUI` to `SCOALA PRIMARA RAU SADULUI`;
  A4400816 `SCOALA PROFESIONALA SPECIALA PENTRU DEFICIENTI DE VEDERE` to `LICEUL TEHOLOGIC SPECIAL ...` (ANAF typo).
- Drop examples: A40219248, A16002024, A9887365, A33561026. Each is now `S<same CIF>` (SEAP) and the `A` id is in its `merged_ids`.
  Their posturi slugs became `P` records.
- Both lists are local: `docs/reference/lista_ep_portal_01102026.xls` and `docs/reference/lista_ep_portal_01112026.xls`.
  The release of 01.10 is the `institutii.csv` of tag `v0.88.0` (columns `roepas_ids`, `registrul_nums`, `posturi_slugs`, `merged_ids`).
- Since v0.90.0 the linker reads a reviewed alias of the kind `former_name` as an exact name and as a canonical name.
- Sample work of the last brief: `/private/tmp/claude-501/s/833814100412/scratchpad/anaf/diff.py` (list diff).

### Decisions (Opus)
- **Renames: a former ANAF name becomes a curated alias, by rule.** One row per renamed CIF in `curation/aliases.csv`:
  `A<cif>,<old ANAF name>,former_name,"ANAF list of <old date>; the list of <new date> names it '<new name>'",reviewed`.
  Rationale: the file is tracked and reviewable, it persists after the next list, and other projects use it as a master.
  Cost of the alternative (read old names from git tags at build time): the build depends on the tag history, and a name is lost after two lists.
  Skip a rename when the old name folds to the new name (case, spaces, punctuation only), and when another current ANAF record of the
  same county has the old folded name (it would make a tie). List the skipped ones.
- **Drops: a source-only record that held a source row of the dropped `A<cif>` merges into the record with that CIF, by rule.**
  One row per record in `curation/merges.csv`: `<id>,merge,S<cif>,<date>,"<evidence>",`. Find the records this way:
  `R<id>` for each id in `roepas_ids`, `G<num>` for each number in `registrul_nums`, `P<slug>` for each slug in `posturi_slugs` of
  `A<cif>` in the release; a `D` record whose county and folded name equal the old ANAF name (exact, or the same `prep` key).
  Write no row when the target record does not exist or the source record does not exist in the new build.
  Read `load_curated_merges` and the merge code first. **If a `merge` target cannot be a non-ANAF record, stop and report.**
- **One script for both:** `scripts/anaf_list_diff.py OLD NEW [--release TAG] [--write]` (stdlib, plus `xlrd` through the reader of
  `consolidate.py`). Without `--write` it prints the diff (added, dropped, renamed, other changed fields) and the proposed rows.
  With `--write` it appends the rows that are not in the file already. It reads the current build (`data/consolidated/institutii.csv`)
  for the drop rule, so the order is: build, `--write`, build again.

### Build (Part A)
1. Write `scripts/anaf_list_diff.py` with pure functions for the diff and the two row rules. Unit tests with small inline data.
2. Run it on 01.10 → 01.11 without `--write`. Report the proposed rows. Then `--write`, rebuild.
3. Measure against the build of v0.90.1 (save its stderr summary first): link counts per source, the 9 posturi slugs of ciulei
   (all must link, or say why not), the ANI links of A4400816 and A17803896, records added and removed.
4. Add a step to `docs/pipeline.md` after step 0: "After a new ANAF list: build, run `anaf_list_diff.py OLD NEW --write`, build again."

## Part B — link the CNSP institutions (serviciipublice.gov.ro)

### Facts
- Request: `../ciulei/docs/consolidation/requests/institutii-publice.md` § 1. Read it.
- Input (read only, another project): `/Users/pax/xdev/g2/serviciipublice.gov2.ro/data/institutions.csv`, snapshot 2026-12-05.
  Columns `id, name, type, parent_id, services_count, url, parent_name, is_placeholder`. 568 rows. No CUI. Central administration:
  ministries, agencies and their county branches. 15 names start with a ministry abbreviation and a hyphen (`MF-Agentia ...`).
- ciulei measured on v0.87.0 (exact normalized name or alias): 340 one record, 35 several, 193 none.

### Decisions (Opus)
- **Copy the input** to `data/cnsp/institutions.csv` (ignored, like `data/posturi/employers.csv`). Constant `CNSP_CSV`. A missing file
  skips the source with a warning. `record_input("cnsp", ...)` gives the provenance.
- **Link to ANAF records only, with the tiers `exact`, `canonical`, `unit`, `tokens`.** No `prefix`, no `weak` merge. Skip rows with
  `is_placeholder` = `True`. Remove a leading ministry abbreviation (`^[A-Z]{2,6}\s*-\s*`) before the match.
- **County:** a county named in the name (the linker's county pattern) or in `parent_name`; else `Bucuresti`. If the county gives no
  link, use the fallbacks of ANI (`link_fallbacks`: `national`, then `elsewhere`), except for a county branch (a name with a county word).
- **No new records.** An unlinked CNSP row stays out of the build. It goes to the ignored queue `data/consolidated/cnsp-review.csv`
  (id, name, reason, candidate CIFs, tier of the best candidate).
- **Columns:** `cnsp_ids` (joined by ` | `) and `link_cnsp` (the best tier of the record), added at the end of the CSV (after `siruta`),
  so the column order of the other consumers stays. Also in `institutii.json`. **Not** in `rows.json`, **not** in `sources`: no UI change.
  Each CNSP id is in one record at most (a tie is not linked; it goes to the review queue).
- **Licence:** read the terms of serviciipublice.gov.ro (at most 3 pages, logged in `docs/external-lookups.md`). Report the text.
  Add a `SOURCES` entry only after Opus decides; leave a `TODO` in the report, not in the code.

### Build (Part B)
1. `load_cnsp`, the link step (after the posturi step is a good place; read how `link_posturi` or its equivalent works and copy its
   form), the two columns, the review queue. Unit tests: prefix removal, placeholder skip, county choice, one record per id.
2. Measure: rows per tier, rows linked, ties, unlinked, with 10 examples of each of the last two. Compare with the numbers of ciulei.
   Check by hand 20 random links of the tier `tokens` and say how many are wrong.

## Checks (both parts)
- `python3 -m unittest discover -s tests` and `sh tests/determinism.sh` pass.
- The stderr summary diff against v0.90.1 shows only the expected changes. `explorer.reachableRoots()` equals `explorer.expectedRoots()`
  (or the root count from `metadata.json` is unchanged).
- Docs: `CLAUDE.md` (Commands, Data flow: a CNSP line; the CSV columns), `docs/pipeline.md` (input row, run order), `docs/BACKLOG.md`
  (flip the regression item; flip the ciulei CNSP item, but keep its markers), `docs/activity-log.md` (Done / Hard / Decided, the numbers).
- Stop and ask when a step would change a matching rule other than the ones above, a category rule, or a spec.
- Do not commit. Do not publish. Do not message other sessions. Report to Opus.
