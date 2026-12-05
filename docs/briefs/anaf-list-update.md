# Implementation brief: ANAF list update check, `.xls` input, list of 01.11.2026

Status: ready for Sonnet, 2026-12-05. Designer: Opus. Owner request: "yes, please, proceed" (2026-12-05), after the check
of the dataset `listaentitatipublice` (see `docs/external-lookups.md`, 2026-12-05).
Backlog: "ANAF list: no update check exists" in `docs/BACKLOG.md`.

## Goal
The ANAF list of public entities is the backbone of the build. Nothing tells us when ANAF publishes a new list.
We read the list of 01.10.2026; data.gov.ro has the list of 01.11.2026 since 2026-11-06.
1. Add a script that says whether a newer list exists, and downloads it on request.
2. Make `consolidate.py` read the published `.xls` file as it is (no conversion step).
3. Take in the list of 01.11.2026 and measure what changes.

## Facts
- Dataset: `https://data.gov.ro/dataset/listaentitatipublice`. CKAN API:
  `https://data.gov.ro/api/3/action/package_show?id=listaentitatipublice`. Each resource has `created`, `size`, `url`, `name`.
  Some resources have no name and no URL (resource `3cb6a496`). The file name holds the date: `lista_ep_portal_DDMMYYYY.xls`.
- Newest resource on 2026-12-05: `30a44a72-efdb-4e75-9fe9-b4b505b3497d`, `lista_ep_portal_01112026.xls`, 3,996,672 bytes.
  The list of 01.10.2026 is resource `cb078ef7-0fcb-412a-bfb4-ea992d808dca`, `lista_ep_portal_01102026.xls`, 3,996,160 bytes.
- Our input is `docs/reference/Lista_EP_portal_01102026.xlsx` (ignored by git, no provenance). `load_anaf` reads it with
  openpyxl (`scripts/consolidate.py`, constant `ANAF_XLSX`). `extract_seap.py` already reads `.xls` with `xlrd`.
- `SOURCES` in `consolidate.py` has `"copy_date": "2026-10-01"` for `anaf`. Read `sources_block` and `COPY_DATE_FROM`
  to see whether the date comes from the file name or from the constant.
- The geana volume is not mounted today. So step 5 of `docs/pipeline.md` (`lookup_status.py`) cannot run. Skip it.
  `data/lookup/status.csv` stays as it is. ANAF records keep an empty status by rule, so the new list does not need it.

## Decisions (Opus)
- **Read `.xls` directly with `xlrd`.** The input stays the file that data.gov.ro publishes, byte for byte, so its SHA-256 in
  `metadata.dataset` proves the source. Cost of the alternative (convert to `.xlsx`): one more step and a file nobody published.
  Add `xlrd` to the inline `dependencies` of `consolidate.py`. It is a dependency of the project already. Keep openpyxl for `.xlsx`
  (other inputs and older lists); choose the reader by the file suffix.
- **Name the input file in one constant** (rename `ANAF_XLSX` to `ANAF_LIST`). Do not pick "the newest file" by glob.
  A new list must change `consolidate.py`, so `build_hash` changes and the publish check sees a new build.
- **The check script makes no change** unless you give `--download`. It never edits `consolidate.py`.

## Build
Files you may change: `scripts/consolidate.py` (the constant, `load_anaf`, the inline dependencies, the `anaf` entry of `SOURCES`),
a new `scripts/check_anaf_list.py`, `tests/test_consolidate.py` or a new `tests/test_anaf_list.py`, `CLAUDE.md` (Commands and the
ANAF line of § Data flow), `docs/pipeline.md` (the input table row and the run order), `docs/BACKLOG.md`, `docs/activity-log.md`,
`docs/external-lookups.md`. Do not change a matching rule, a category rule or a curation file. Stop and ask if a step needs that.

1. **Cell values.** `xlrd` returns numbers as floats (`4192812.0`) and may return dates or empty strings in other forms than openpyxl.
   Write one pure function that turns a cell value into the same string that openpyxl gives today (an integral float becomes `4192812`).
   Use it for both readers. Add a unit test for it (no xlrd needed in the test).
2. **`load_anaf`.** Read `.xls` with `xlrd` (lazy import, first sheet, skip the header row), `.xlsx` with openpyxl. Same output rows.
3. **Reader parity (gate).** Download `lista_ep_portal_01102026.xls` to `docs/reference/`. Build once with the present `.xlsx`
   and once with that `.xls`. `institutii.csv` must be byte-identical, and the stderr summary must be identical. If they differ,
   find the cause (header, sheet, cell form). Stop and report if the files hold different data. Do not go on to step 5 before this passes.
4. **`scripts/check_anaf_list.py`** (stdlib only). It calls `package_show` once (User-Agent `institutii-publice-check`, timeout 30 s).
   It takes the resources with a URL, sorts them by the date in the file name (fall back to `created`), and compares the newest
   with the file name of `ANAF_LIST` (compare the date part; ignore case and suffix). It prints the input date, the newest date,
   the URL, the size and `created`. Exit 0: our list is the newest. Exit 1: a newer list exists. Exit 2: an error.
   `--download` saves the newest file to `docs/reference/` under its published name. It checks that the size equals `size` in the
   metadata (stop if not), prints the SHA-256, and tells the user to set `ANAF_LIST`. Put the parsing and the comparison in
   pure functions and test them with a small inline JSON (no network in the tests).
5. **List of 01.11.2026.** Run `check_anaf_list.py --download`. Before you change `ANAF_LIST`, save the stderr summary and a copy of
   `institutii.csv` of the 01.10 build. Set `ANAF_LIST` to the new file and the `anaf` `copy_date` to `2026-11-01` (if the constant
   is the source of that date). Rebuild.
6. **Measure and report** (numbers in the activity log):
   - ANAF rows of 01.10 and 01.11: CIFs added, CIFs removed, and for the kept CIFs the number with a changed name, county, UAT,
     address, parent CIFs. List up to 20 examples of each kind.
   - The stderr summary, before and after (a diff).
   - Records whose id changed or that left the build: for example a `D`, `S`, `T` or `R` record now absorbed by a new ANAF CIF, or a
     record that loses its ANAF link because the CIF left the list. Give the counts per kind and examples.
   - Curation rows that now refer to no record, or that the build rejects. **If `consolidate.py` stops on a curation row** (for example
     an identity whose CIF is now an ANAF record), stop and report the row. Do not edit the curation file.
   - The roots of the state tree: does the set change? (`explorer.reachableRoots()` must equal `explorer.expectedRoots()`; a
     browser check is optional, a count from `metadata.json` is enough if the browser does not work.)
7. **Docs.** Add a step 0 to the run order of `docs/pipeline.md`: `python3 scripts/check_anaf_list.py`, "Before each rebuild; it makes
   one API call." Update the input table row (file, date, row count). Update `CLAUDE.md` (Commands, and the ANAF line).
   Log your downloads and API calls in `docs/external-lookups.md` (size and SHA-256 of each file). Flip the backlog item to `[x]`.
   Add a backlog item for step 11 of the run order (`transparenta_compare.py` after a new ANAF list); do not run it.

## Checks
- `python3 -m unittest discover -s tests` passes. `sh tests/determinism.sh` passes on the 01.11 build.
- `uv run scripts/consolidate.py` works with no other install (the inline dependencies find `xlrd`).
- `metadata.json` `dataset.inputs` shows the `.xls` path, its bytes and SHA-256; the `anaf` source shows the copy date 2026-11-01.
- Do not commit. Do not publish. Add an activity-log entry (Done / Hard / Decided, the numbers, what you assumed). Report to Opus.
