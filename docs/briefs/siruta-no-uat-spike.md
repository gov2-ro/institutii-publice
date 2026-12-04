# Spike brief: a UAT for the records without `uat`

Status: ready for Sonnet, 2026-12-05. Designer: Opus. A measurement only: no change to the data, the scripts or the curation files.
Backlog: "SIRUTA follow-ups", point (2).

## Question
12,250 of 28,266 records have no `uat` and so no `siruta`. Which sources can give a UAT to some of them, and how precise is each source?
A wrong code is worse than no code. A method is acceptable only if its precision is at least 99 % on the test set (below).

## Facts (Opus, 2026-12-05)
- By id kind: `G` (Registrul) 5,891, `D` (ANI) 4,830, `S` (SEAP) 871, `P` (posturi) 656, `T` 2. 11,751 have a county. None has an address or a point.
- Categories: Educație 4,183, Altele 1,153, Companii de stat 954, Agricultură 876, Sănătate 695, Administrație locală 645.
- Candidate sources of a place:
  a. `data/seap/authorities.csv` has `locality` and `county` for a CUI (S records and records with `seap` in `sources`).
  b. `data/lookup/status.csv` (MF) has `county` and `locality` for a CUI. `apply_status` in `consolidate.py` fills `uat` only when `county` is empty.
  c. `data/posturi/employers.csv` has `locality` and `county` for a slug (`posturi_slugs`).
  d. The name: a locality at the end of the name (`SCOALA GIMNAZIALA POSAGA`, `Politia Municipiului Slobozia`) or after a kind
     word (`comuna X`, `orasul X`, `municipiului X`). Names of persons are a trap (`Mihai Viteazu` is a commune in Cluj).
  e. ROePAS or Registrul text fields, if any carry a place (check `data/roepas/institutii.json` and the Registrul parse).
- The place rule: `siruta_match(name, county, index)` in `scripts/consolidate.py`. Import it; do not copy it. It needs the county.

## Method
Write the spike script in the scratchpad or in `scripts/spikes/` (not run by the build). Use the standard library only.
1. **Test set.** For each method, apply it also to the records that **have** a `siruta`, and compare with that code. This gives the precision
   (same code / codes given) and the coverage on known records. Report the wrong cases (up to 30 per method), with county, name, the two codes.
2. **Yield.** Apply each method to the 12,250 records without `uat`. Count the records with exactly one code, by id kind and category.
   Report also the records where two methods give two different codes.
3. For a locality value of a source (a, b, c): note if the value is a village, not a UAT. `siruta_match` gives no code for a village
   name; report how many values are villages (a `NIV` 3 row in `siruta-2025.csv` with that name key in the county). Do not map a village
   to its UAT in this spike; only count it (a later rule may use `SIRSUP`).
4. For the name method (d), try at most two variants. Variant 1: the last word or the last two or three words of the name, when they are a
   UAT name key of the county, and the name has a kind word of a local body before them (`scoala`, `gradinita`, `liceul`, `primaria`,
   `politia`, `spitalul`...)? Decide the exact rule yourself, write it in the report, and measure it. Do not tune it on the yield set.

## Output
`docs/reports/siruta-no-uat-spike.md`: the question, each method with its rule, precision and coverage on the test set, the wrong
cases, the yield by id kind and category, the overlaps and disagreements, the village counts, and your recommendation (which methods
pass 99 %). Provenance: input paths and SHA-256. Do not edit `docs/activity-log.md` (the other agent edits it); Opus adds the entry. Do not commit. Report to Opus.

## Limits
No network request. No change to `consolidate.py`, the curation files, `institutii.csv` or the explorer. Run time: a few minutes at most.
Another Sonnet agent changes `write_explorer_data` and `explorer/index.html` at the same time: do not touch those files and do not run
`consolidate.py` (it rewrites the outputs). At the start, copy `data/consolidated/institutii.csv` to the scratchpad and read only that copy: the other agent rebuilds the file.
