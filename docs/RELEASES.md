# Releases of org.gov2.ro

One entry for each version tag that reached the live site, newest first. The date is the day of the publish. Several tags can go live in one publish.
A `Vizitatori` sub-line (one Romanian sentence, at most 25 words) appears only when a visitor sees or can use a change.

- **v0.104.0** (2026-12-14): `docs/RELEASES.md` with the visitor lines since 2026-12-01.
- **v0.103.0** (2026-12-14): Pinz notes widget from jsDelivr (`@1`) on every page; privacy text on the page "Despre".
  - Vizitatori: Poți face notițe și evidențieri pe orice pagină; ele rămân în browserul tău până le trimiți prin e-mail.
- **v0.102.0** (2026-12-14): `summary.json` with the counts for the gov2.ro home page, served at the site root.
- **v0.101.1** (2026-12-14): correction of the crosswalk counts in the activity log.
- **v0.101.0** (2026-12-14): curation: military employers, Apele Române SGAs and CF Cluj merge into one record each; 28,269 to 28,209 records.
  - Vizitatori: Mai multe spitale și unități militare, Apele Române și Spitalul CF Cluj sunt acum legate de anunțurile lor de angajare.
- **v0.100.1** (2026-12-06): backlog date fix.
- **v0.100.0** (2026-12-06): CNSP second pass: 445 ids linked; the record with a CIF wins the last pass; 28 reviewed aliases.
  - Vizitatori: Căutarea găsește acum încă 28 de instituții după numele lor din catalogul serviciilor publice.
- **v0.99.1** (2026-12-06): backlog date fix.
- **v0.99.0** (2026-12-06): the build skips an empty or unreadable transparenta.eu cache.
- **v0.98.0** (2026-12-06): CNSP review queue, first pass: 412 CNSP ids linked.
- **v0.97.0** (2026-12-06): a stopped transparenta.eu fetch leaves no cache; `publish_pages.sh` checks the live site by `version.txt`.
- **v0.96.0** (2026-12-06): SIRUTA rebuild with the 140 core-assets aliases; records with a place and no code: 381 to 49.
  - Vizitatori: Peste 400 de instituții primesc codul SIRUTA al localității, iar Comuna Bistrița Bârgăului are acum codul corect.
- **v0.95.1** (2026-12-06): backlog date fix.
- **v0.95.0** (2026-12-06): CNSP names become search aliases (28 records).
  - Vizitatori: Căutarea găsește acum instituțiile și după numele lor din catalogul național al serviciilor publice.
- **v0.94.2** (2026-12-06): backlog date fix.
- **v0.94.1** (2026-12-06): curation: the labour ministry links to CNSP 2271 by its former name.
- **v0.94.0** (2026-12-06): backlog block for ciulei refreshed.
- **v0.93.1** (2026-12-06): backlog note.
- **v0.93.0** (2026-12-06): links kept across ANAF list changes; 386 CNSP institutions linked (columns `cnsp_ids`, `link_cnsp` in the CSV).
  - Vizitatori: Fișierul CSV arată acum pentru 386 de instituții legătura cu catalogul național al serviciilor publice.
- **v0.92.0** (2026-12-05): brief ready: ANAF relink and CNSP links.
- **v0.91.0** (2026-12-05): CNSP link request recorded in the backlog.
- **v0.90.1** (2026-12-05): backlog correction.
- **v0.90.0** (2026-12-05): ANAF list of 01.11.2026 (16 added, 16 dropped, 30 renamed); update check; `.xls` input.
  - Vizitatori: Lista instituțiilor folosește acum lista ANAF din 1 noiembrie 2026: 16 instituții noi, 16 scoase și 30 redenumite.
- **v0.89.0** (2026-12-05): brief ready: ANAF list update.
- **v0.88.0** (2026-12-05): SIRUTA 2025 and 2026 compared: identical for UATs and sectors.
- **v0.87.0** (2026-12-05): `uat` and `siruta` from the name and the MF locality for 2,327 records without `uat`.
  - Vizitatori: Site-ul arată acum localitatea și codul SIRUTA pentru 2.327 de instituții care nu aveau localitate.
- **v0.86.0** (2026-12-05): county map joins UATs by SIRUTA code first (row key `sr`); spikes for records without `uat`.
  - Vizitatori: Harta județului potrivește localitățile după codul SIRUTA, deci o localitate în plus apare acum corect pe hartă.
- **v0.85.0** (2026-12-05): briefs ready: map join by SIRUTA; spike for records without `uat`.
- **v0.84.0** (2026-12-05): SIRUTA follow-ups recorded.
- **v0.83.1** (2026-12-03): docs fix: the site serves NOTICE as `/NOTICE.txt`.
- **v0.83.0** (2026-12-03): curated SIRUTA override (Primăria Municipiului București); fiscal subunits leave the local-authority families.
  - Vizitatori: Primăria Municipiului București are acum codul SIRUTA corect, iar unele coduri fiscale secundare nu mai apar printre primării.
- **v0.82.1** (2026-12-03): backlog status fix.
- **v0.82.0** (2026-12-03): build accepted: `siruta` column in `institutii.csv` (15,633 of 16,016 records with a code).
  - Vizitatori: Fișierul CSV are o coloană nouă, SIRUTA, cu codul localității pentru 15.633 de instituții.
- **v0.81.0** (2026-12-03): brief ready: `siruta` column.
