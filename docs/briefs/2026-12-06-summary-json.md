# Brief: `summary.json` on org.gov2.ro

The full brief (five packages, rules for every package) is in `../gov2.ro/docs/briefs/2026-12-06-dashboard.md`. This file copies section "D. Instituții".

- Files: `scripts/consolidate.py` (`write_explorer_data()`), `scripts/publish_pages.sh` (copy the file). Do not publish (no push to `gh-pages`).
- Contract, target under 6 KB:
```json
{
  "schema": 1,
  "generated_at": "2026-12-06T00:46:52Z",
  "site": "https://org.gov2.ro/",
  "total": 28269,
  "categories": [{"key": "…", "label": "Educație", "n": 10750, "url": "https://org.gov2.ro/?…"}],
  "counties": [{"key": "B", "label": "București", "n": 1234}],
  "sources": [{"key": "anaf", "label": "ANAF", "copy_date": "2026-11-01"}],
  "linked_posturi": 5483
}
```
  - `categories`: all, largest first, with the explorer's own filter URL (verify). `counties`: all. `sources`: as in `metadata.json`.
  - If a full consolidate run is long or downloads data, do not run it: write the function so that it can also build the summary from the existing explorer data files, run only that, and say so.
- Compare `total` and three category counts with the live explorer data.
