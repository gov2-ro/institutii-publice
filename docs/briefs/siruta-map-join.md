# Implementation brief: join the county map by SIRUTA code

Status: ready for Sonnet, 2026-12-05. Designer: Opus. Owner request: "proceed with what you can do next" (2026-12-05), after the `siruta` column (v0.83.0).
Backlog: "Map join by SIRUTA" in `docs/BACKLOG.md` (under the map items).

## Goal
The county profile map (`#v=loc&k=<county>`) joins a locality label (`r.u`) to a shape of `explorer/assets/gis/uat/<COD>.json`
by name (`buildUatIndex` → `join`, in `explorer/index.html`). The shape files carry the SIRUTA code in `s`. The records now carry
`siruta`. Join by the code first, and by the name only when no code is known. The user sees the same map, with more shapes filled.

## Facts
- `rows.json` has no code today. `write_explorer_data` in `scripts/consolidate.py` writes the rows (short keys, empty values omitted).
- One label can carry two codes in one county: the label `Sectorul 5 al Municipiului Bucuresti` has 179187 for most records,
  and 179132 for A4267117 (curated override, `curation/siruta.csv`). The override is not a place of the map.
- `explorer.mapJoin()` in the page console reports the labels and the ANAF UAT roots without a shape (BACKLOG: 3 roots and 13 labels).

## Build
Files you may change: `scripts/consolidate.py` (`write_explorer_data` only), `explorer/index.html`, `tests/test_siruta.py` (or
`tests/test_consolidate.py`), `CLAUDE.md` (the row-key list in § Explorer), `docs/BACKLOG.md` (this item and the map item), `docs/activity-log.md`.
Do not change the matching rule, a curation file, the shape files or `scripts/build_uat_maps.py`. Stop and ask if a step needs that.

1. **Row key.** Add `sr` (the SIRUTA code, a number) to each row with a `siruta`. Omit it when empty. Add a unit test.
2. **Code of a label.** In `uatMap`, for each label of the county, take the code of the records with that label.
   Use the code only if every record of that label in the county that has a code has the same code. Otherwise use no code for the label.
   (So the PMB override does not move the sector 5 label.) Apply the same in `mapJoin`.
3. **Join.** `join(u, code)`: if `code` is given and one entry of the shape file has `g.s === code`, return that entry.
   Otherwise use the present name join, unchanged. Keep the cache key correct (label and code).
4. **`mapJoin()`** also returns, for the labels: how many join by code, how many by name, and every label where the code join
   and the name join give two different shapes (`conflicts`, with county, label, code, the two shape names).
   A conflict is a finding for Opus. Do not fix a conflict by hand.
5. No other change of the page. No new text in the UI.

## Checks
- Serve with `python3 -m http.server` and open `http://localhost:8000/explorer/`. Use the browser tools (Claude in Chrome)
  if they work; if they do not, stop the browser part after 2 tries and report it.
- Before and after the change, run `await explorer.mapJoin()` in the console. Report both results: roots and labels matched,
  the unmatched lists, the `conflicts`.
- Open the county profiles of Cluj, Mures, Bucuresti, Caras Severin and Mehedinti. Report the note line under each map
  ("Pe hartă: N din M localități…") before and after. No console error.
- `explorer.reachableRoots()` must equal `explorer.expectedRoots()`.
- Unit tests pass; `sh tests/determinism.sh` passes. The consolidate summary on stderr is unchanged. `institutii.csv` is unchanged.
- Do not commit. Do not publish. Add an activity-log entry (Done / Hard / Decided, the numbers). Report to Opus.
