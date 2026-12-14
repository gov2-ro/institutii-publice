# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is
A consolidated list of Romanian public institutions **and state-owned/state-run companies**, enriched with
website, contacts, etc. It also feeds [gov2-ro/stiri](https://github.com/gov2-ro/stiri) (the institution websites).
Names, comments and UI text mix Romanian and English; the explorer UI is Romanian.

## Commands
No linter or build step. A few scripts, a static page and standard-library tests. The run order and all checks are in `docs/pipeline.md`:

    python3 scripts/check_anaf_list.py [--download]   # newer ANAF list on data.gov.ro? (stdlib; 1 API call; exit 1 = newer list)
    uv run scripts/anaf_list_diff.py OLD NEW [--release TAG] [--write]   # after a new ANAF list: diff, `former_name` aliases for renamed CIFs (xlrd)
    uv run scripts/consolidate.py              # rebuild data/consolidated/ (needs openpyxl and xlrd; inline uv script deps)
    uv run scripts/extract_seap.py [--dump DIR] [--trust ID]  # SEAP dump -> data/seap/ (openpyxl, xlrd; minutes)
    python3 scripts/scrape_roepas.py [--workers 4] [--limit N]   # re-scrape roepas.ro -> data/roepas/ (requests, lxml)
    python3 scripts/lookup_status.py [--mf DIR]   # MF files + institutii.csv -> data/lookup/status.csv (stdlib; about 20 s; run consolidate.py before and after it)
    python3 scripts/onrc_candidates.py [--onrc DIR]   # ONRC files + institutii.csv -> data/consolidated/onrc-review.csv (stdlib; changes no data)
    uv run scripts/tipizatul_candidates.py     # tipizatul.eu bundle -> data/tipizatul/review.csv (openpyxl; changes no data)
    python3 scripts/transparenta_compare.py [--cached]   # transparenta.eu entities vs institutii.csv -> data/transparenta/review.csv (stdlib; about 155 requests, 6 min; changes no data)
    python3 scripts/build_uat_maps.py          # rebuild explorer/assets/gis/uat/ from docs/reference/gis/*.geojson (stdlib)
    python3 -m http.server                     # then open http://localhost:8000/explorer/
    sh scripts/publish_pages.sh [--dry-run]    # tests + checks, then publish explorer/ + data to gh-pages -> https://org.gov2.ro
    python3 -m unittest discover -s tests      # matching and category fixtures; no inputs, no openpyxl needed
    sh tests/determinism.sh                    # full data: same CSV under PYTHONHASHSEED=1 and 2

`consolidate.py` prints a summary to stderr (record counts per source combination, link tiers, ANI umbrella
stats, category counts). Compare it before/after a change to the matching rules — it is the de facto regression check.
`scrape_roepas.py` appends to `data/roepas/details.jsonl`, so an interrupted run resumes.

## Data flow
The ignored inputs listed here are not in git. Copy them from the owner's checkout, at the same relative paths.
Inputs -> `scripts/consolidate.py` -> `data/consolidated/`:
- **ANAF** public-entity list `docs/reference/lista_ep_portal_01112026.xls` (list of 01.11.2026, as data.gov.ro publishes it; constant `ANAF_LIST`; xlrd reads `.xls`, openpyxl reads `.xlsx`) — the backbone (CIF, UAT, address, parent CIFs). Record id `A<cif>`. An `A` id whose CIF leaves the list goes to `merged_ids` of the record with that CIF, else it is retired. A new list changes `ANAF_LIST` and the `anaf` `copy_date` in `SOURCES` by hand; `scripts/check_anaf_list.py` says whether a newer list exists.
- **ROePAS** scrape `data/roepas/institutii.json` — website, email, phone, coords, procedures. Standalone id `R<id>`.
- **Registrul Național** `docs/reference/Registrul-...pdf.csv` — a damaged PDF extraction, parsed line by line
  (`load_registrul`), not with the csv module. Standalone id `G<num>`.
- **ANI declarații de integritate** `data/declaratii-integritate/Lens Visualization*.csv` (Kibana exports,
  `NAME|COUNTY` + count). Merged into `declaratii.csv` as a side effect. Standalone id `D<sha1[:8]>`.
  Exports cap at 10,000 rows; the script warns when a file hits the cap. Overlapping exports are deduped by max.
- **posturi.gov.ro employers** `data/posturi/employers.csv` (`slug, name, county, locality, postings, first_seen,
  last_seen`), made by `ops/export-employers-for-org.py` in the posturi repo from a SQLite file with all postings
  (not the active-only deploy file). Linked by the tiers `exact`, `canonical`, `unit`, `tokens`; never `prefix`.
  A linked row adds `posturi` to `sources` and its slugs to `posturi_slugs` (JSON `ps`; `posturi_postings`, `pp`).
  Standalone id `P<slug>`. Unlinked rows with the same county and name share one record. The review queue is
  `data/consolidated/posturi-review.csv`. A missing input file skips the source with a warning.
- **CNSP institutions** `data/cnsp/institutions.csv` (`id, name, type, parent_id, services_count, url, parent_name, is_placeholder`), a copy of
  `serviciipublice.gov2.ro/data/institutions.csv` (read only there). Linked to ANAF records only (`link_cnsp`; tiers `exact`, `canonical`, `unit`,
  `tokens` (not in the default county Bucuresti), and the ANI fallbacks `national`, `elsewhere` for a name with no county word; no `prefix`). A last pass after all merges (`link_cnsp_records`) links a row that is still unlinked to the one record whose name equals the name (an ANAF record, or any record when the county is named), else whose name or alias equals it (tier `record`; in the county of the name or parent name if one is named). Of several such records, the one with a CIF wins when it has no parent or a parent with the CNSP parent name; else the row is a `tie in last pass`. A leading ministry abbreviation (`MF-`) is removed. County: named in the name, else in `parent_name`, else Bucuresti. A placeholder row, a tie, a weak candidate or a `tokens in default county` row links nothing and goes to `data/consolidated/cnsp-review.csv`. No new records. CSV columns `cnsp_ids` (` | `) and `link_cnsp` (best tier), last in the file; also in `institutii.json`; not in `rows.json` and not in `sources`. In the ANAF step, a linked CNSP name (prefix removed) that differs from the record name becomes an alias of the record (search only; owner decision 2026-12-06: reuse under Law 179/2022). A missing file skips the source with a warning.
- **SEAP contracting authorities** `data/seap/authorities.csv` (`cui, name, names, first_seen, last_seen, rows,
  report_types, tip_autoritate, tip_activitate, locality, county`), made by `scripts/extract_seap.py` from the
  data.gov.ro "Achiziții publice" dump (default `/Volumes/geana/NAS-devbox/gov2/data.gov.ro-adr-achizitii-publice-dump`).
  The script reads a file only if its size equals the size in `packages.json` (`--trust <id-prefix>` overrides). It caches
  each file in `data/seap/cache/<resource-id>.csv` (key: size + SHA-256; the cache keeps name, CUI, 2023 columns, period and
  report type). **The dump may be deleted:** a resource with a valid cache and no local file gets the status `cached` in
  `manifest.json` and counts as read, so `authorities.csv` is rebuilt from the cache alone. Linked by `cif`, else `cif_tva`
  equal to the CUI, never by name (tier `cif`/`cif_tva`). A linked row adds `seap` to `sources`. An unlinked row becomes a
  record `S<cui>` (`cif_source` `seap`), unless the name rule `SEAP_PRIVATE` marks a private body (church, foundation, association, sports club, a structural-funds beneficiary, or a company with no public-service marker and fewer than 100 rows; bodies of local authorities are exempt). Records with a `cif_source` other than `anaf` are not roots of the state tree (row key `nc` = 1). CUIs with two candidate records are in `data/consolidated/seap-pairs.csv`. The review queue is
  `data/consolidated/seap-review.csv` (decision `record` or `excluded`, plus the best CIF-less record as a proposal only).
  The ignored inputs are `data/seap/`; the dump itself is not in the project.
- **ONRC company register** (Oficiul Național al Registrului Comerțului, dataset "Firme înregistrate la Registrul Comerțului până la
  data de 19.10.2026" on data.gov.ro, licence CC-BY-4.0): `OD_FIRME.csv`, `OD_STARE_FIRMA.csv`, `N_STARE_FIRMA.csv`, outside the repo
  (delimiter `^`, raw `"` in names, so no quote handling). `scripts/onrc_candidates.py` (stdlib) matches the name key and county of the
  CIF-less `D` records and writes the ignored queue `data/consolidated/onrc-review.csv`. The script writes no curation file.
  A person or an agent sets the rows of `curation/identities.csv` and `curation/merges.csv` with the evidence `ONRC 2026-10-19 <COD_INMATRICULARE>, tier <tier>`.
  `consolidate.py` does not read the ONRC files. The attribution is in `README.md`.
- **Status and county from the Finance Ministry (MF)** `data/lookup/status.csv` (`cui, name, status, status_label, status_date, county,
  locality, source, checked_at`), made by `scripts/lookup_status.py` from the two UTF-8 July files of the dataset "Date de identificare
  plătitori" (data.gov.ro, CC-BY-4.0; default folder `/Volumes/geana/NAS-devbox/gov2/data.gov.ro-mf-platitori-2026-07`, option `--mf DIR`;
  snapshot 2026-06-11). It covers every record with a CIF that is not from ANAF. It skips every row with `TIP_CONTRIB` PF (natural
  persons) and reads no `TELEFON`. The `STARE` label gives `status` (`radiat`, `fuzionat`, `in_lichidare`, `listat`, `not_found`); an
  unknown label stops the script. A CUI that MF does not hold is `not_found`: absence never means `radiat`. ANAF is not a status source
  (the owner has not accepted it), and ANAF list records keep an empty status. An empty status means "not checked", never `listat`.
  `consolidate.py` adds the CSV columns `status`, `status_date`, `status_source`, `county_source`. It does not apply `radiat` or
  `fuzionat` when SEAP lists the CUI in a year after the status year plus one; the case goes to `data/consolidated/status-review.csv`
  and the status stays empty. It fills an empty `county` (and a known `uat`) from MF (`county_source` and `uat_source` `mf`),
  never replaces a county, and lists the disagreements in `status-review.csv`. The fill runs after the families, so it moves no
  record between families. A missing `status.csv` skips the source with a warning.
- **transparenta.eu** `data/transparenta/entities-*.jsonl` (newest), `last-report-*.jsonl`, `anaf-*.json`: the cached files of
  `scripts/transparenta_compare.py` (`--last-report`, `--candidates`; ignored, local). `consolidate.py` makes no network call and
  never asks for `profile`. A missing file skips the source with a warning. An empty or unreadable newest `entities-*.jsonl` is skipped with a warning; the newest file with entities is used. Two rules, no curation rows. **New records:** an entity
  becomes `T<cui>` (`cif_source` `transparenta`) when no record has its CUI (`cif` or `cif_tva`), its latest report is in the current
  year or the year before, ANAF says active, MF does not say `radiat`, `fuzionat` or `in_lichidare`, name and county agree with ANAF,
  and a parent is a record of ours (the `add` rule of `build_candidates`). Name, address and county come from the ANAF cache.
  **Parents:** a record with a CIF, `cif_source` other than `anaf` and no parent takes the parents of the entity with its CIF, where
  the parent is a record of ours. CSV column `parent_source` `transparenta`; row key `pt` = 1; the record gets the source
  `transparenta` (bit 64). A parent from ANAF or `curation/merges.csv` stays. An ANAF record never changes, so the roots of the state tree stay.
  A record of the category `Altele` takes the category from the new parents. The build stops on a parent cycle.
  Licence: OGL-ROU-1.0; attribution "ANAF, via Transparenta.eu".
- **SIRUTA codes** `../core-assets/data/geo/` (`siruta-2025.csv`, `judete.csv`, `uat-aliases.csv`; not in git): the last CSV column `siruta` (JSON field `siruta`) is the SIRUTA code of the UAT in `uat` for the `county`. It is a UAT code (`NIV` 2) or a Bucharest sector code (`NIV` 3, `TIP` 6), else empty. The rule is a copy of `../ciulei/scripts/place_match.py` (rules 1 to 7) in `consolidate.py`; it never picks between two candidates. The seat rule gives no code to a record without `uat`. A later step (`apply_uat_from_name`) sets `uat`, `siruta` and `uat_source` for a record with an empty `uat`, a county other than Bucuresti, and one distinct code from three rules: d2 (marker word `comuna`, `orasul` ... and the words after it), d1-fix (kind word `scoala`, `liceul` ... and the last 1 to 3 words, no person-name tail, no `jud <county>` tail) and b-fix (the MF locality of the CIF, only for four categories). `uat_source` is `name` (d2, d1-fix) or `mf` (b-fix only). Two different codes give none; the pair goes to `siruta-review.csv` with the reason `methods disagree`. The ignored queue is `data/consolidated/siruta-review.csv` (pairs with no code). A missing file skips the column with a warning. Aliases belong to core-assets. `curation/siruta.csv` (`id, siruta, checked_at, evidence`, tracked) replaces the code of one record (the script stops on an unknown or duplicate id, or a code that is not a UAT or a sector). Licence: CC BY 4.0.
- **Curated identities** `curation/identities.csv` (tracked): `id, cif, checked_at, evidence`. A row sets the CIF of a
  record that has none (CSV column `cif_source`: `anaf`, `curation` or `seap`). The script stops on an unknown id, a
  duplicate id or CIF, a CIF that is not digits, a record that has a CIF, or a CIF of an ANAF record (use `merges.csv`).
- **Curated websites** `curation/websites.csv` (tracked): `cif, website, checked_at, evidence`, checked by hand.
  A row fills or replaces the ROePAS website of the ANAF record with that CIF. CSV column `website_source`
  is `curation` or `roepas`. The script stops on a duplicate CIF or a value that is not a website.

- **Curated tipizatul.eu names** `curation/tipizatul.csv` (tracked): `id, institution, tier, checked_at`. A row sets the CSV column
  `tipizatul_name` (row key `tz`) of one record: the institution name as the bundle `https://www.tipizatul.eu/procedures.json`
  spells it. The explorer links `https://www.tipizatul.eu/proceduri?q=<name>`. The site has no CIF and no institution page, so the
  name is the key. `scripts/tipizatul_candidates.py` links the names of the bundle (only procedures with documents) to ANAF rows and
  writes the ignored queue `data/tipizatul/review.csv`; it changes no data. A person or an agent keeps only the tiers `exact`,
  `canonical` and `tokens`, and rejects subunits (a name with ` - <directorate>`) and ties. The script stops on an unknown id, a
  duplicate id, a duplicate institution or two rows for one record. A missing file means no links. No other field changes.

Outputs: `institutii.json`, `institutii.csv` (the only consolidated file tracked in git), and the explorer's
`metadata.json` + `rows.json`. `explorer/metadata.json` and `explorer/rows.json` are symlinks into
`data/consolidated/`. `data/consolidated/summary.json` (counts for the gov2.ro home page; published at https://org.gov2.ro/summary.json; `consolidate.py --summary-only` rebuilds it from the two files). `data/consolidated/explorer-data.js` is a stale leftover of an older format; nothing reads it.

Publishing: GitHub Pages serves the `gh-pages` branch at https://org.gov2.ro (DNS on Cloudflare). The branch is
one orphan commit that `publish_pages.sh` replaces; never edit it by hand. Publish after a committed change to
`explorer/` or a data rebuild. The script (also in the dry run) runs the unit tests and stops on an uncommitted change in
`scripts/`, `curation/`, `explorer/` or `institutii.csv`. It also stops if `dataset.build_hash` in `metadata.json` differs from
the hash of `scripts/consolidate.py` and `curation/*.csv` at `HEAD`. The hash depends on the content, so you can build before or after the commit. The files of the build must equal the committed files.
After a push it polls the live `version.txt` (source commit and `generated_at`) for 3 minutes and warns, without failing, if it does not match.

Git: `.gitignore` excludes `data/*` except `data/consolidated/institutii.csv`, so the source inputs
(`data/roepas/`, `data/declaratii-integritate/`) and the full outputs are local only.

## How consolidation works (consolidate.py)
- **Normalization**: `squash` (nbsp, unicode hyphens, whitespace) and `fold` (ascii, lowercase, alnum) underlie all matching.
- **Linker** links `(county, name)` to an ANAF row in tiers: `exact` -> `canonical` (`prep` collapses local
  authorities — Primăria/Comuna/Consiliul Local X — to `uat:<locality>`, county councils to `uat:judet:<x>`,
  plus school-name `ALIASES`) -> `unit` (military unit number, nationwide) -> `tokens` (IDF-weighted overlap
  >= 0.75, numbers must agree) -> `prefix` (ANI only: a cut-off name that starts exactly one ANAF name, 3+ content
  tokens). Only those tiers merge into the ANAF record. Source-only records of different sources with the same name and
  county combine (`same_name`, absorbed ids in `merged_ids`); ANAF records never take part. `weak` (0.5–0.75) is NOT merged:
  the row stays its own record with `possible_duplicate_of` = the candidate CIF. Output is a union with
  provenance in `sources` and `link`.
- **ANI-specific** (`link_declaratii`, `umbrella_labels`, `split_umbrella`, `declaratii_standalone`): the ANI
  institution field is a form dropdown with umbrella entries ("ALTE INSTITUTII DIN SUBORDINEA ...", bare
  "PRIMARIA") that are excluded unless a specific name was typed after them; the ANI county is unreliable, so
  fallbacks try a county named in the text, then Bucharest bodies (`national`), then a unique name anywhere
  (`elsewhere`). Local kinds (`DECL_LOCAL_KIND`: schools, clubs...) skip those fallbacks. Tuning knobs:
  `DECL_SPREAD`, `DECL_MIN_COUNT`.
- **Curated aliases** `curation/aliases.csv`: the linker reads the reviewed rows of `A` ids as exact names, and a `former_name` row also as a canonical name. `apply_curated_aliases` copies every reviewed row (any id kind) into `aliases` of the surviving record, so the explorer search finds it. `scripts/anaf_list_diff.py --write` adds one `former_name` row for each CIF that a new ANAF list renames, and `curation/merges.csv` rows for the new source-only records of renamed or dropped CIFs. A `merge` row with an `S` target runs after the SEAP step (a second pass).
- **Categories**: `RULES` (ordered regexes on folded names, first match wins), falling back to `ANCESTOR_HINTS`
  on parent names. Category labels are Romanian with diacritics.
- **Families**: curated `FAMILY_HEADS` first, then "network families" (name minus county/locality words shared
  across >= 5 members in >= 4 counties), merged by `merge_variants`; `pretty` + `DIACRITICS` restore display text.

## Explorer (explorer/index.html)
Single self-contained vanilla-JS page (no build, no deps) that fetches `metadata.json` + `rows.json`; it must be
served over HTTP, not opened as file://. Its look is the gov2 design system (see the next section): `assets/gov2/`
holds `gov2.css` and the local Inter and Fragment Mono; `<html data-g2-scheme="auto">` turns on the DS dark scheme. Rows use the compact schema from `write_explorer_data`: short keys
(`n` name, `c` category idx, `k` county idx, `m` family idx, `s` source bitmask anaf=1/roepas=2/registrul=4/
declaratii=8/posturi=16/seap=32/transparenta=64, `pt` 1 = parents from transparenta.eu, `f` cif, `p` parent cifs, `i` full record id such as `A4400956`, `mc` CIFs of unresolved match
candidates, `us` 1 = sector inferred from the name (`uat_source`), 2 = county from MF (`county_source`), `st` status (1 = radiat, 2 = fuzionat, 3 = in_lichidare; `listat` and `not_found` give no key), `sd` status date (ISO), `mi` ids absorbed by a same-name merge, `tz` tipizatul.eu institution name, `sr` SIRUTA code as a number, ...), empty values omitted. A known 0 stays: `pc`/`po` (procedure counts) are present when 0, absent when unknown. Adding a field means changing both
`write_explorer_data` and the decoding in `index.html`.
`metadata.json` also carries `dataset` (generation time; per input file the path, bytes, SHA-256, mtime, row count;
ANI exports add `exported_at` and `capped`). Ambiguous source rows stay separate records with `match_candidates`
(CSV column `match_candidate_cifs`). It also carries `state`, the "Structura statului" tree: the curated top layer (`STATE_NODES`,
`STATE_MEMBERS`, `STATE_ATTACH` in `consolidate.py`, keyed by CIF) plus the UAT and unclassified root CIFs.
The page hides the rows with `st` 1 or 2 by default (list, county profile, landing counts, families). The menu "Opțiuni" holds the filter
"Include entități radiate sau fuzionate" (hash `rad=1`). A search by the exact CIF finds such a row in all cases.
Views: `acasa` (landing: overview, families, county choropleth; opened by an empty hash), `list`, `stat`, `fam`,
`loc` (`k=<county>` gives the county profile: coat of arms, UAT map, seat/municipii/orașe/comune groups).
Maps are inline SVG from `explorer/assets/gis/`, loaded on first use: the county choropleth from `romania-counties.geojson`,
the county profile from `uat/<COD>.json` (one file per county with labels and SIRUTA, built by `scripts/build_uat_maps.py`);
coats of arms are `explorer/assets/steme-judete/<COD>_<Name>.png`. County seats are the `SEATS` constant.
Spec: `docs/specs/structura-statului.md`. In the page console, `explorer.reachableRoots()` must equal
`explorer.expectedRoots()`.

## Design system (gov2 DS)

This project uses the gov2 design system (DS), version 0.16.0.
DS repo: gov2-ro/gov2ro-design-system (local copy: ~/devbox/gov2/gov2ro-design-system).

- Read `COMPONENTS.md` in the DS before you build UI. Use a DS component when one fits.
- Do not edit the copy of the DS in this project: `explorer/assets/gov2/` (`gov2.css`, `fonts.css`, `fonts/`).
- To update the DS, copy `gov2.css` from a DS tag. Then set the version above.
- Before you update, read `CHANGELOG.md` in the DS back to the version above. The DS is 0.x, so a minor version can break. Look for **Breaking**.
- Put the project styles in `explorer/index.html` (the inline `<style>`, in `@layer app`), with the class prefix `org-`. Use the DS tokens (`--g2-*`). Keep consumer adapters here, not in the DS. Prefer DS defaults; document useful local variations and preserve accessible behaviour.
- Declare `@layer reset, gov2, utilities, app;` before every other stylesheet that creates layers. Put the reset in `reset`, utility classes in `utilities` and the project styles in `app`. A rule outside a layer outranks the DS. Do not add an activation attribute. See `docs/migration-from-0.6.0.md` in the DS.
- When the project needs a component, a variant or a token that other projects can use, open an issue in the DS:
  `gh issue create -R gov2-ro/gov2ro-design-system --label ds-proposal --title "[proposal] …" --body-file <file>`.
  Use the sections of `.github/ISSUE_TEMPLATE/ds-proposal.md`.
- Open an issue for a DS defect too, with the type "fix".
- Do not wait for the DS. Build a local version with the project prefix, and put the issue URL in a comment next to it.
- When the DS has the component, replace the local version.

## Scope
ANI-only names (mostly state companies missing from ANAF) belong in the list as candidates to resolve, not
noise — don't drop records just because they lack an ANAF CIF. Open roadmap items are in README.md.



## Tone of voice

Follow Simplified Technical English (ASD-STE100) for docs, error messages and agent-facing
text:

- One instruction per sentence; at most ~20 words (procedures), ~25 (descriptive).
- Active voice; name the actor.
- Simple tenses.
- One word, one meaning; the same term every time.
- No noun clusters over three words; keep the articles.
- Keep every condition and qualifier.

## Process notes

Two files carry the project's memory between sessions. Create each one with the first work
that needs it, and read both before starting.

**`docs/BACKLOG.md`** — roadmap, tasks, bugs. Statuses: `[ ]` open, `[~]` in progress, `[x]`
done, `[-]` dropped.
- Flip an item to `[x]` in the same change that finishes it.
- Add a defect or deferred work when you find it.
- Mark a dead end `[-]` **with the reason**, under *Verified limits*, so that nobody
  investigates it again.

**`docs/activity-log.md`** — dated entries, newest first, each with **Done / Hard / Decided**.
- Add an entry when a chunk of work lands.
- A decision carries its rationale and the cost of the alternative.
- Record wrong turns, and say what was measured and what was assumed. Keep the measured
  numbers: they are the baseline for regressions.


## Opus designs, Sonnet builds

The work splits by model. **When you are Opus**, defer implementation and well-defined
future work to Sonnet by default:

- **Opus** writes specs, ADRs and briefs; makes and records decisions; and reviews Sonnet's
  results against the brief before they are accepted.
- **Sonnet** carries out a brief: code, spikes, measurements, fixture changes, and the
  activity and backlog entries for that work.
- **Opus does the work itself** when the task is a few lines, or when the design is still
  moving and the doing is part of the deciding.

**Sonnet stops and asks** when a step would change a spec, an ADR, an invariant or a
dependency. It reports what it measured and what it assumed.

To hand over, Opus tells the owner that the brief is ready. The owner asks Opus to start a Sonnet agent on it.

**Versions follow the work and the process state.** The project is spec-driven, so a spec, an
ADR, a decision, a brief, a set of named tests, and a measured spike are deliverables, as much
as a user capability is. A version also marks where the process stands (for example "brief
ready", "build accepted"). After each committed chunk, tag it: bump the minor version for any
new work, documentation and spec work included; bump the patch only for a correction. The
version lives in annotated git tags (`vMAJOR.MINOR.PATCH`).
Do this without asking, and say when you did.

**Release lines for visitors.** `docs/RELEASES.md` has one entry for each tag that reaches the live site, newest first.
Add the entry when the tag goes live, in the commit that records the publish. When a visitor of org.gov2.ro sees or can use a change, add the sub-line
`  - Vizitatori: <one sentence in Romanian>`: at most 25 words, active voice, plain words, no internal names.
Write no sub-line for docs, tests, refactors or internal data. gov2.ro collects these lines; it writes none.
