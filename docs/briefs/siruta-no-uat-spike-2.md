# Spike brief 2: name tails (d1) and the MF locality (b), with a held-out test set

Status: ready for Sonnet, 2026-12-05. Designer: Opus. A measurement only. Follows `docs/reports/siruta-no-uat-spike.md` (spike 1).

## Decided by Opus after spike 1
- d2 (marker word + place), outside county Bucuresti, passes (99.85 %). Opus checked 30 random yield records: 30 correct. A build brief follows.
- a (SEAP) and c (posturi) are dropped: they give the county seat for rural bodies.
- d1 and b missed 99 % by a small margin. This spike measures one fix of each, without tuning on the measured set.

## Held-out split
Split the test set (records with `siruta`, county not Bucuresti) by `sha1(id)`: the first hex digit 0–7 is the **tune** half, 8–f the **test** half.
Design and adjust each rule on the tune half only. Run it once on the test half, and report that figure as the precision. Do not change
a rule after you see the test half. If you change it, say so, and the method fails.

## Methods
- **d1-fix.** Spike 1 rule d1 (kind word + last 1 to 3 words), plus: (1) remove a trailing county part (`jud`, `jud.`, `judet`, `judetul`,
  or the county name or code, at the end, repeated); (2) skip the tail when the name looks like a person name (for example the tail follows
  `scoala gimnaziala`, `liceul`, `colegiul` and has two or more words, or a first name from a short list). Decide the details on the tune half.
  Records that d2 already codes are out of the d1 yield count (report the overlap and the disagreements with d2).
- **b-fix.** The MF locality (spike 1 method b) only for categories where the seat is the place of the body. Pick the categories on the tune half.
  Also measure: a locality that is a village (`NIV` 3) goes to its UAT through `SIRSUP`, only if the village name key is unique in the county.
  Report the village part apart.

## Output
Add a section "Spike 2" to `docs/reports/siruta-no-uat-spike.md`: the exact rules, precision on the tune half and on the test half,
the wrong cases of the test half (all, up to 40), the yield outside Bucuresti, the overlap with d2, a sample of 30 random yield records
per method (name, county, code, `DENLOC`) for Opus to read, and a recommendation. Extend `scripts/spikes/siruta_no_uat_spike.py` or add a script next to it.

## Limits
As spike 1: no network, no change to `consolidate.py`, curation, outputs or the explorer. Do not run `consolidate.py`. Do not edit `docs/activity-log.md`.
Read the scratchpad copy of `institutii.csv` (`/private/tmp/claude-501/s/283510542494/scratchpad/spike-no-uat/institutii.csv`). Do not commit.
