# Brief from Zeus: rebuild with the new place aliases

Date: 2026-12-06. From: Zeus-0512 (Opus). For: the institutii-publice session (`orgs-local-0412` or a new one).
This brief is information and a task. It carries no approval of the owner for a push, a tag or a deploy.

## What changed in core-assets

core-assets commit `bff68c3` (2026-12-06, not pushed) answers ciulei request § 3 and your BACKLOG item "SIRUTA follow-ups (1)":

- `data/geo/uat-aliases.csv`: 140 new rows (8 → 148), from your `data/consolidated/siruta-review.csv`.
  118 are the old `i` for `a`; 20 are close spellings; 2 carry a county suffix (`Berzasca Caras`, `Orsova - Mehedinti`).
  Six alias names exist in more than one county (`Sfantul Gheorghe`, `Cindesti`, `Sinmartin`, `Vinatori`, `Vilcelele`, `Cirta`). Match each alias inside its county only.
- `data/geo/siruta-2026.csv`: the SIRUTA_s1 2026 edition, a raw copy (BOM, `;` separator, CRLF). The codes are the same as in 2025.
- The details and the 44 skipped pairs are in `~/devbox/gov2/core-assets/docs/activity-log.md`.

## What to do

1. Build again. Measure the records with no SIRUTA code (383 before) and the distinct pairs (183 before). Record both numbers in your activity log.
2. Check that the alias step uses the county. A match on the alias alone is wrong for the six names above.
3. Look at the 22 pairs where the record holds a place of another county. Examples: `Bucuresti` as `uat` in 10 counties, `Bucuresti` as county with `Rasnov` and `Timisoara`, Arges `Brasov`, Bacau `Iasi`, Harghita `Cluj-Napoca`.
   These are source errors in your data, not missing aliases. Decide in your project how to treat them (a curation row, or no code).
4. 9 pairs have no clear UAT and need a second source (for example `Racajdia`, `Heresti`, `Altana`). The list is in the core-assets log. A person decides these. Add a `Waits for owner:` line only if you need the owner.
5. Tell Zeus-0512 the new numbers in at most 5 lines.

## Not in this brief

- Do not add aliases in institutii-publice. Aliases belong to core-assets (ciulei ADR 0004).
- core-assets is not pushed yet. Your build reads the local `../core-assets`; the owner pushes core-assets.
