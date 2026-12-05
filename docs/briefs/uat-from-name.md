# Implementation brief: a UAT for records without `uat`, from the name and from MF

Status: ready for Sonnet, 2026-12-05. Designer: Opus. Evidence: `docs/reports/siruta-no-uat-spike.md` (spikes 1 and 2).
Owner decisions (pax, 2026-12-05): fill `uat` and `siruta` together; add each method that reaches 99 % on held-out records and
passes the Opus hand check of 30 records; publish tonight if the checks pass (Opus publishes, not the builder).

## Methods (all three passed; Opus read the 30-record samples: no wrong code seen)
Apply only to a record with an empty `uat`, a `county`, and a county other than `Bucuresti`.
- **d2** (spike 1): a marker word (`comuna, comunei, com, orasul, orasului, oras, municipiul, municipiului, mun`) and up to 3 words after the
  first marker, longest first; the first that `siruta_match` accepts with the record county gives the code. Test precision 99.85 %.
- **d1-fix** (spike 2): the exact rule of `scripts/spikes/siruta_no_uat_spike2.py` (trailing county part, kind word, last 3/2/1 words,
  the `FIRST` list of first names and titles, the `medicilor`/`asistentilor` skip). Held-out precision 99.18 %.
- **b-fix** (spike 2): the MF locality (`data/lookup/status.csv`) of the record CIF, with the record county, only for the categories
  Educație, Servicii publice locale și regii, Asistență socială și muncă, and Cultură, sport și tineret. Held-out precision 100 %. No village step (b-village is dropped).

Combine: collect the codes of the three methods. One distinct code → set it. Two different codes → no code; the record goes to
`siruta-review.csv` with reason `methods disagree` and the candidates. Report the count.

## What the record gets
- `siruta` = the code. `uat` = the label of that code in the county: the most frequent `uat` text of the records of the same county that already
  have this code before this step (ties: sorted first). If no record has it, build `Comuna X` / `Orasul X` / `Municipiul X` from `DENLOC`
  (title case, no diacritics, the type word as in the ANAF labels). This keeps one label per place in the explorer.
- `uat_source` = `name` for d2 and d1-fix, `mf` for b-fix. The explorer already marks these as inferred (`us`). No explorer change.
- Run the step after `apply_siruta` and the curated override, so families, categories, the state tree and every other field stay as they are.

## Build
Files you may change: `scripts/consolidate.py`, `tests/test_siruta.py` (or a new `tests/test_uat_from_name.py`), `CLAUDE.md` (the SIRUTA bullet),
`docs/BACKLOG.md` (the SIRUTA follow-up item, point 2), `docs/activity-log.md`, `docs/reports/siruta-no-uat-spike.md` (a closing line only).
Copy the rule code from the spike scripts into `consolidate.py`; the build must not import `scripts/spikes/`. Keep the word lists as named constants.
Do not change the explorer, curation files, specs or sibling projects. Stop and ask if a step needs that.

## Checks
- Unit tests: one case per method from the report samples; the traps: a person-name tail (`Scoala Gimnaziala Mihai Viteazu`, Cluj → empty),
  a `judetul X` tail (gives the commune, not the seat), `Bucuresti` → empty, no county → empty, two methods disagree → empty, a record with `uat` unchanged.
- Summary on stderr: records coded by each method, by the combination, disagreements; the existing siruta line stays; every other existing count unchanged.
- Compare the CSV before/after: only `uat`, `uat_source` and `siruta` change, only on records that had no `uat`. Report the count (expected about 2,300).
- Hand-check list: 30 random changed records (id, name, county, new `uat`, `siruta`, `DENLOC`) in the activity log.
- New distinct labels: count the (county, `uat`) pairs that did not exist before. Expected few; list them.
- `python3 -m unittest discover -s tests` and `sh tests/determinism.sh` pass. Write the activity-log entry with the measured numbers.
- Do not commit, do not publish. Report to Opus.
