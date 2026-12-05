# Spike report: a UAT for the records without `uat`

Date: 2026-12-05. Builder: Sonnet. Brief: `docs/briefs/siruta-no-uat-spike.md`. A measurement only: no data, script or curation file changed.
Scripts: `scripts/spikes/siruta_no_uat_spike.py` (copy of the scratchpad script; it imports `siruta_match` and `load_siruta_index` from `consolidate.py`; the build does not run it).

## Question
12,250 of 28,266 records have no `uat` and no `siruta`. Which source gives a UAT to some of them? A method passes when its precision on the test set is at least 99 %.

## Inputs (SHA-256)
- `data/consolidated/institutii.csv` (copy in the scratchpad): `d552df8a916087472cd7096d2269f15bafc1f263ba79763f63b97db38d34a687`
- `data/seap/authorities.csv`: `6c963661e3031cd149a5211e317af8fbc7baa4599522f256c1cf61f644e388d6`
- `data/lookup/status.csv`: `8e080b5d24e3398457222d672bcadbfaf2eaef517a7a073897540fad416a7353`
- `data/posturi/employers.csv`: `8d791fb981090df480a8ac34731a1daa8c5662c0f2e3d8a07bce780544602be6`
- `core-assets/data/geo/siruta-2025.csv`: `8788ec1aff3f0277771af8579ce482cdef93f9e4409b47f4ccbbd5fc76d22684`

## Test set and measures
- Test set: the 15,633 records that have a `siruta`. A method runs on each; the code it gives is compared with the record code.
- Precision = same code / codes given. Coverage = codes given / 15,633.
- Source methods (a, b, c) use the record county; if empty, the source county. The place text goes to `siruta_match(locality, county)`.
- A record matches a source by `cif` or `cif_tva` (a, b) or by `posturi_slugs` (c).
- Bucharest is reported apart. The record code there is often a sector (179141 to 179196), and the sources give the municipality (179132) or another sector. A "wrong" case of this kind is a level difference, not a place error, but it is still a different code.

## Results on the test set

| Method | Codes given | Same | Precision | Coverage | Precision without county Bucuresti | Passes 99 % |
|---|---|---|---|---|---|---|
| a. SEAP locality | 4,854 | 4,370 | 90.03 % | 31.0 % | 97.66 % (4,337 of 4,441) | no |
| b. MF locality | 1,652 | 1,609 | 97.40 % | 10.6 % | 98.89 % (1,427 of 1,443) | no |
| c. posturi locality | 1,801 | 1,482 | 82.29 % | 11.5 % | 94.54 % (1,454 of 1,538) | no |
| d1. name: kind word + tail | 4,092 | 4,025 | 98.36 % | 26.2 % | 98.86 % (3,995 of 4,041) | no |
| d2. name: marker + words after | 4,002 | 3,961 | 98.98 % | 25.6 % | 99.85 % (3,959 of 3,965) | yes, without Bucharest |

Bucharest only (county Bucuresti): a 413 given, 33 same, 380 differ only as 179132 against a sector; b 209 given, 182 same; c 263, 28 same; d1 51, 30 same; d2 37, 2 same (35 are 179132 against a sector).

### Rules
- **a, b, c.** Take the `locality` of the source row. Apply `siruta_match` with the county. A value that is a village gives no code (see Villages).
- **d1.** The folded name has at least 3 words and its first word is one of: scoala, gradinita, liceul, colegiul, primaria, politia, spitalul, caminul, biblioteca, dispensarul, scolii. Take the last 3, 2 or 1 words after the first word (longest first). The first that `siruta_match` accepts as one UAT of the county gives the code. Records without county are skipped.
- **d2.** The folded name has a marker word (comuna, comunei, com, orasul, orasului, oras, municipiul, municipiului, mun). Take the up to 3 words after the first marker (longest first). The first that `siruta_match` accepts gives the code.
- I wrote both rules once, from the brief, and did not tune them on the yield set. I did not tune them on the test set either. Method d has 2 variants, as the brief allows.
- d1 tail length on the test set: 1 word 2,940 of 2,987 (98.4 %); 2 words 890 of 907 (98.1 %); 3 words 195 of 198 (98.5 %).

### Wrong cases (30 shown per method, outside Bucharest; the full lists are in the scratchpad `wrong_nonB_<method>.txt`)
Format: county, name, record code, method code.

**a. SEAP** (104 wrong outside Bucharest). The pattern: a commune or a school in a commune; SEAP gives the county seat.
- Bacau, COMUNA BUHOCI, 21668, 20297 (Bacau). Same for COMUNA SECUIENI, NEGRI, PRAJESTI (all 20297).
- Botosani, COMUNA VORNICENI 39836; COMUNA CRISTESTI 36907; COMUNA COSULA 39975; each gets 35731 (Botosani).
- Buzau, COMUNA CISLAU 46313; CILIBIA 46251; VADU PASII 49956; each gets 44818 (Buzau).
- Arges, COMUNA VALEA DANULUI 19631, got 13622; COMUNA BALILESTI 14272, got 13169; COMUNA BUGHEA DE JOS 14922, got 13490.
- Calarasi, SCOALA GIMNAZIALA NR1 UNIREA 94651, got 92569; LICEUL TEHNOLOGIC NR. 1 103032, got 92569.
- Brasov, UNITATEA MILITARA 01932 40198, got 40438; GRADINITA CU PROGRAM PRELUNGIT ALBINUTA FAGARAS 40278, got 40198.
- Bihor, PENITENCIARUL ORADEA 26564, got 27686; SPITALUL CLINIC DE RECUPERARE MEDICALA BAILE FELIX 26582, got 26564.
- Botosani, JUDETUL BOTOSANI 35731, got 36006 (Dorohoi); Arad, COMUNA FRUMUSENI 12920, got 9262 (Arad).

**b. MF** (16 wrong outside Bucharest): non-local bodies.
- Timis, S.N. AEROPORTUL INTERNATIONAL TIMISOARA TRAIAN VUIA, 155243, got 155289.
- Constanta, E-DISTRIBUTIE DOBROGEA S.A., 60419, got 179169 (a Bucharest sector; the county is Constanta, so the sector code is also impossible for the county).
- Braila, ORGANIZATIA UTILIZATORILOR DE APA PENTRU IRIGATII (3 rows), 42682, got 44505 / 43331 / 43331.
- Valcea, R.N.P. Administratia Parcului National Cozia, 167909, got 167794.
- Timis, FILIALA JUDETEANA TIMIS A ASOCIATIEI COMUNELOR DIN ROMANIA, 157736, got 159366.
- Ialomita, ASOCIATIA DE DEZVOLTARE INTERCOMUNITARA ECOO 2009, 92765, got 92658; Bihor ... ECOLAND BIHOR, 26564, got 30915.
- Constanta, JT OIL TERMINAL CONSTANTA, 60507, got 60419; Brasov, REGIA PUBLICA LOCALA A PADURILOR MAIERUS, 40198, got 41382.
- Timis, ASOCIATIA ... TORONTAL 159384, got 155760; Timis, ... DIMITRIE TICHINDEAL 155760, got 159384; Harghita, ... FOREST 83320, got 85626; Suceava, ... MARGINEA-HORODNIC DE SUS 149290, got 151479.
- 16 in all; 14 are associations, water-user bodies, or companies with a seat different from the record seat.

**c. posturi** (84 wrong outside Bucharest): same pattern as SEAP.
- Alba, COMUNA GARBOVA 4482, got 1874; COMUNA PONOR 6397, got 1213.
- Botosani, COMUNA NICSENI 38456, HLIPICENI 37734, DRAGUSENI 37173, VACULESTI 39612; each gets 35731.
- Buzau, COMUNA FLORICA, MOVILA BANULUI, MARACINENI; each gets 44818. UNITATEA MILITARA 01940, got 44818 against 46377.
- Brasov, COMUNA VAMA BUZAULUI 42183, got 40465.

**d1.** 46 wrong outside Bucharest. Two causes:
- A person name equals a UAT name (the trap in the brief): Bacau COLEGIUL NATIONAL PEDAGOGIC STEFAN CEL MARE (20297, got 20670); Bihor Colegiul National Avram Iancu (26840, got 27285); Bistrita Nasaud COLEGIUL NATIONAL GEORGE COSBUC (32544, got 33177); Cluj SCOALA GIMNAZIALA MIHAI VITEAZU (55357, got 55277); Olt LICEUL TEORETIC NICOLAE TITULESCU (125347, got 127714); Timis LICEUL TEORETIC TRAIAN VUIA (156801, got 159071); Constanta LICEUL TEORETIC ANGHEL SALIGNY (60776, got 63318); Maramures LICEUL TEORETIC BOGDAN VODA (106979, got 107403); Neamt LICEUL TEHNOLOGIC ION CREANGA (123521, got 123102); Calarasi LICEUL TEHNOLOGIC NICOLAE BALCESCU (100610, got 104341).
- The tail is a county name or the town of a commune body: Braila SCOALA GIMNAZIALA COMUNA SILISTEA JUDETUL BRAILA (43992, got 42682, the county seat Braila); Giurgiu LICEUL TEHNOLOGIC MIHAI VITEAZUL COM.CALUGARENI JUD.GIURGIU (101662, got 100521); Iasi SCOALA GIMNAZIALA CONSTANTIN ERBICEANU ERBICENI JUD. IASI (97009, got 95060); Valcea SCOALA GIMNAZIALA GALICEA COM. GALICEA (168372, got 169994); Arad SCOALA GIMNAZIALA LIVADA ARAD (9333, got 9262).
- Also a village or a locality that is not the seat of the body: Bihor SCOALA GIMNAZIALA NR 1 SALISTE DE VASCAU (28889, got 27007); Tulcea SCOALA GIMNAZIALA MIHAI EMINESCU VALEA TEILOR (159614, got 161561); Maramures GRADINITA CU PROGRAM PRELUNGIT TIRGU LAPUS (106817, got 108222).

**d2.** 6 wrong outside Bucharest (all):
- Valcea, SCOALA GIMNAZIALA GALICEA COM. GALICEA, 168372, got 169994.
- Cluj, Primaria Comunei Calarasi-Cluj - Cluj-Napoca, 54975, got 56425.
- Prahova, Primaria Comunei Manesti Ph - Ploiesti, 130534, got 134194.
- Buzau, Primaria Comunei Naeni - Buzau, 44818, got 47854.
- Suceava, Primaria Comunei Satu Mare  Suceava, 146263, got 150196.
- Tulcea, Primaria Comunei Smardan  Tulcea - Macin, 159730, got 161286.
- Cause (not checked per record): 5 of 6 names end with the county seat after the commune ("- Ploiesti", "- Buzau"), so the record `uat` may be the seat and the test code may be the doubtful one. I did not change this count.

## Yield on the 12,250 records without `uat`
Records with exactly one code from the method:

| Method | Value present | Codes (one code) | Villages (no code) | By id kind | Outside Bucuresti |
|---|---|---|---|---|---|
| a. SEAP | 325 | 303 | 2 | D 185, G 118 | 214 |
| b. MF | 1,123 | 868 | 232 | D 441, G 215, S 203, P 9 | 676 |
| c. posturi | 78 | 78 | 0 | G 57, D 19, P 2 | 76 |
| d1. kind + tail | 2,026 | 2,026 | 0 | G 1,201, D 578, P 224, S 23 | 1,983 |
| d2. marker | 527 | 527 | 0 | D 283, G 164, P 72, S 8 | 499 |

By category (largest only):
- d2: Administratie locala 213, Educatie 187, Altele 35, Ordine publica 25, Servicii publice locale 21. Total 527.
- d1: Educatie 1,734, Sanatate 163, Administratie locala 59, Ordine publica 33, Cultura 28. Total 2,026.
- b: Companii de stat 395, Agricultura 120, Asociatii 100, Altele 86, Cercetare 40.
- a: mostly Companii de stat and Altele (the full per-category counters are in `res.pkl` in the scratchpad).
- All methods that agree (one distinct code from at least one method): 3,151 records (G 1,485, D 1,174, P 272, S 220; Educatie 1,776, Companii de stat 369, Administratie locala 224, Sanatate 180).
- This union includes methods that fail 99 %. The union on the test set is 10,752 given, 10,184 same (94.7 %); it is no basis for a rule.
- No method gave a code to a record without a county (0 of 499). Name methods need the county. MF values are absent for those: `apply_status` already filled county and `uat` from MF for them.

Each method is for the ids with a county only. Wrong-code risk in Bucharest: a source gives 179132 or a sector for a body whose seat sector is unknown. I advise no code from sources a, b, c for county Bucuresti.

## Overlaps and disagreements
Overlap of methods on the yield set: d1 only 1,785; b only 569; d2 only 322; a and b 278; d1 and d2 197; c only 41; a only 18; c and d1 32; others fewer than 10.

113 records have two methods that give different codes:
- 90 are a against b (89 in Bucuresti: SEAP gives 179132, MF gives a sector). 1 outside Bucuresti pairs: Mures Apa Termic Transport SA Sighisoara (114514 against 114603); Prahova EXPLOATARE SISTEM ZONAL PRAHOVA (130534 against 130678); Brasov AEROPORTUL INTERNATIONAL BRASOV GHIMBAV (40198 against 40214); Caras Severin RNP ROMSILVA ... CHEILE NEREI (50790 against 53791). These are bodies with a seat in a UAT different from the county seat; SEAP gives the seat of the county, MF the body.
- 20 are d1 against d2, all in rural schools and halls: d1 takes the county name as tail ("judetul Giurgiu", "jud. Iasi") and gives the county seat, d2 gives the commune. d2 is right in the cases I read (for example Iasi, "Scoala cu clasele I-VIII Poieni, Com. Schitu Duca, Jud. Iasi": d1 95060, d2 98827 = Schitu Duca).
- 2 are a, b and d2; 1 is b against c.

On the test set, 223 records have two methods that give different codes.

## Villages (the locality is a NIV 3 row of the county, not a UAT)
| Source | Test set | Yield set |
|---|---|---|
| a. SEAP | 67 | 2 |
| b. MF | 5 | 232 |
| c. posturi | 0 | 0 |

- MF has 232 village values in the yield set (21 % of its 1,123 values). A later rule with `SIRSUP` could give a UAT to them. The test set has only 5, so I could not measure the precision of such a rule on known records; I advise a new measure before a decision.
- Name methods count no villages: the rule accepts only a UAT name.

## Recommendation
- **Passes 99 %:** d2 (marker word + place), when the county is not Bucuresti: 99.85 % (3,959 of 3,965) on a test set of 3,965 codes; yield 499 records, mostly Administratie locala 213 and Educatie 187. Do not apply d2 to Bucuresti: 35 of its 37 test codes are 179132 against a seat sector.
- **Does not pass:** b (98.89 % outside Bucharest, 16 wrong, nearly all associations, water-user bodies and companies; yield 676 outside Bucharest), d1 (98.86 %), a (97.66 %), c (94.54 %).
- **b is near the limit.** Its errors are in body kinds that are not local bodies. A rule that limits b to certain categories would probably pass, but I did not try it: the test set would then tune the rule. Opus decides whether to measure it as a new spike.
- **d1** fails mainly on person-name tails and on "judetul X" tails. A fix (remove a trailing "jud/judetul <county>" and skip the tail when the name has a person-name form) would need a new measure. d1 adds 1,785 records that d2 does not reach, so the fix has value.
- **a and c** give the county seat for rural bodies (the registered seat of the body, not the UAT of the commune). Do not use them.
- Safe order if a rule is built: record code only from d2; leave a code that d1 and d2 give differently empty.

## Assumptions
1. Test set = every record with `siruta` (15,633), including curated codes. The record `uat` comes from the seat address in ANAF, not from the name; so a "wrong" case can be a doubtful test code (see d2).
2. The county used is the record county, else the source county. For the 12,250 set no record without county got a code, so this choice had no effect on the yield.
3. A CUI matches by `cif` or `cif_tva`. Bucharest is a separate class; I did not map 179132 to a sector.
4. The kind-word list and the marker list are mine; the brief left the exact rule open. Folding uses `siruta_key`.
5. MF is read from `status.csv` (snapshot 2026-06-11), as the brief says.
6. Precision on the test set may differ from precision on the yield set: the test names are ANAF names, the yield names come from Registrul and ANI and are written differently. I did not measure this difference.
7. The numbers come from one run on the copy of `institutii.csv` with the hash above. The other agent rebuilds the file at the same time, so a later run can give other counts.


## Spike 2: d1-fix and b-fix, with a held-out test set

Date: 2026-12-05. Builder: Sonnet. Brief: `docs/briefs/siruta-no-uat-spike-2.md`. A measurement only. Script: `scripts/spikes/siruta_no_uat_spike2.py` (self-contained; reads `institutii.csv` in the working folder; imports `consolidate.py` as spike 1 does). Input: the same scratchpad copy of `institutii.csv` as spike 1 (28,266 rows).

### Split
- Test set = records with `siruta` and county other than Bucuresti: 14,247 records. Split by the first hex digit of `sha1(id)`: 0-7 is **tune** (7,141), 8-f is **test** (7,106).
- I wrote and adjusted each rule on the tune half only. I ran the test half after I froze the rules, in one run. **I did not change any rule after I saw the test half.** After that run I computed extra figures (d1 where d2 is empty, the yield, the overlaps). Those figures changed no rule.

### Rules
- **d1-fix.** Take the folded name (`siruta_key`) as words. The county is the record county.
  1. Remove a trailing county part, repeated: the word `jud`, `judet`, `judetul`, `j`; or the county name (or its code) when the word before it is one of those. A county name alone is not removed (a body in the county seat ends with the seat name, for example `Botosani`).
  2. The name has at least 3 words and the first word is a kind word (spike 1 list: scoala, gradinita, liceul, colegiul, primaria, politia, spitalul, caminul, biblioteca, dispensarul, scolii). Skip the name when the second word is `medicilor` or `asistentilor` (professional colleges).
  3. Take the last 3, 2 or 1 words (longest first). The first that `siruta_match` accepts as one UAT of the county gives the code.
  4. Person-name skip: give no code when the word before the tail, or the first word of the tail, is in a list of about 70 first names and titles (stefan, george, mihai, nicolae, ion, ioan, traian, anghel, avram, eftimie, sfantul, general, doctor, profesor ...; the list is in the script, `FIRST`). I made the list from the tune wrong cases and my own knowledge of common Romanian first names.
  - Rule 1 alone did not pass on the tune half until I limited the county-name removal to the case with a `jud` word before it. My first version removed `Botosani` from `Colegiul National Mihai Eminescu Botosani` and gave the wrong UAT (Eminescu). The tune half showed this.
- **b-fix.** Take the MF `locality` of the record `cif` or `cif_tva`. Apply `siruta_match` with the record county (else the MF county). Use it only when the record category is one of: Educatie, Servicii publice locale si regii, Asistenta sociala si munca, Cultura sport si tineret. Choice on the tune half: the categories with 0 wrong codes and at least 10 codes (tune counts: Educatie 196/196, Servicii publice locale 20/20, Asistenta sociala 16/16, Cultura 10/10). I added by my own reasoning that I leave out Companii de stat (99/99 on tune, but state companies have branches; spike 1 showed Aeroport Timisoara and E-Distributie wrong), and I left out the categories with fewer than 10 codes (they cannot be measured). Left out also, for errors on tune: Altele 162/165, Asociatii 116/121, Agricultura 73/74.
- **b-village.** Same MF locality and the same four categories. The locality is not a UAT but a village (NIV 3, not a sector) with a name key that is unique in the county; the code is its `SIRSUP`, when `SIRSUP` is a UAT of the same county.

### Precision (outside Bucuresti)
| Method | Tune given | Tune same | Tune precision | Test given | Test same | Test precision | Passes 99 % on test |
|---|---|---|---|---|---|---|---|
| d1 spike 1 (baseline, same split) | 2,022 | 2,005 | 99.16 % | 2,019 | 1,990 | 98.56 % | no |
| **d1-fix** | 1,944 | 1,939 | 99.74 % | 1,956 | 1,940 | **99.18 %** | yes |
| d1-fix where d2 gives no code | 1,617 | 1,612 | 99.69 % | 1,630 | 1,619 | 99.33 % | yes |
| d2 (spike 1, same split, for reference) | 1,947 | 1,946 | 99.95 % | 2,018 | 2,013 | 99.75 % | yes |
| b raw (all categories, for reference) | 728 | 719 | 98.76 % | 715 | 708 | 99.02 % | borderline |
| **b-fix** | 242 | 242 | 100.00 % | 233 | 233 | **100.00 %** | yes |
| b-village | 5 | 2 | not measurable | 0 | 0 | not measurable | unknown |

- d1-fix test half: 1,940 of 1,956; the lower bound is thin (16 wrong). b-fix has 0 wrong in 475 codes (both halves).
- b-village: the test set has 5 records with a village locality (all categories, tune half only; 3 wrong, 2 same: Calarasi Scoala Gimnaziala Nr.1 Razvani 92569 against 93888 (the record code is the county seat, doubtful); Ilfov ADI Deseuri 179481 against 102570; Harghita MENZA 83133 against 86487). The precision of this rule is not measurable on known records. I advise no build of it without another source of truth.

### d1-fix wrong cases on the test half (all 16)
Format: county, name, record code, method code.
- ('Arad', 'SCOALA GIMNAZIALA LIVADA ARAD', '9333', '9262')
- ('Arges', 'SPITALUL DE BOLI CRONICE CALINESTI', '13757', '15108')
- ('Bihor', 'SCOALA GIMNAZIALA NR 1 SALISTE DE VASCAU', '28889', '27007')
- ('Iasi', 'SCOALA GIMNAZIALA SCHEIA', '95612', '99290')
- ('Maramures', 'GRADINITA CU PROGRAM PRELUNGIT TIRGU LAPUS', '106817', '108222')
- ('Tulcea', 'SCOALA GIMNAZIALA MIHAI EMINESCU VALEA TEILOR', '159614', '161561')
- ('Valcea', 'SCOALA GIMNAZIALA GALICEA COM. GALICEA', '168372', '169994')
- ('Vaslui', 'SCOALA GIMNAZIALA CONSTANTIN ASIMINEI SAT EPURENI', '163681', '163789')
- ('Bistrita Nasaud', 'Colegiul Farmacistilor Bistrita Nasaud', '32394', '32544')
- ('Arad', 'Primaria Comunei Fantanele  Arad', '9280', '9262')
- ('Constanta', 'Primaria Comunei Mihail Kogalniceanu  Constanta', '62191', '60419')
- ('Braila', 'Primaria Comunei Ramnicelu Braila', '43732', '42682')
- ('Arad', 'Primaria Comunei Tarnova  Arad', '12509', '9262')
- ('Covasna', 'Căminul pentru Persoane Vârstnice Hăghig', '63394', '64390')
- ('Suceava', 'Colegiul Național Militar „Ștefan cel Mare” Suceava', '146502', '146263')
- ('Vaslui', 'Școala Gimnazială „Nicolae Milescu Spătaru” Ferești', '161945', '167295')
- Reading: 5 are `Primaria Comunei X <county seat>` (Arad x2, Constanta, Braila): d2 would code them too and the record `uat` is the seat; the test code is doubtful (as in spike 1). 4 are a school in a village of a commune where the name has the village name (Valea Teilor, Saliste de Vascau, Epureni, Hagig), or a name that equals a UAT name by chance (Livada, Scheia, Calinesti). 2 are colleges of a professional order (Farmacistilor) or a military college whose person name (`Stefan cel Mare`) comes before the seat tail `Suceava`; the record code differs from the code given, so the test code may be doubtful.

### Yield on the 12,250 records without `uat`, outside Bucuresti (11,020 records; 499 have no county and no method codes them)
| Method | Records with one code | By id kind | Main categories |
|---|---|---|---|
| d1-fix | 2,002 | G 1,170, D 564, P 245, S 23 | Educatie 1,730, Sanatate 144, Administratie locala 60, Ordine publica 32, Cultura 26 |
| d1 spike 1 (reference) | 1,983 | G 1,188, D 566, P 206, S 23 | |
| d2 (reference) | 499 | D 274, G 146, P 71, S 8 | Administratie locala 212, Educatie 187 |
| b-fix | 69 | S 20, D 27, G 21, P 1 | Servicii publice locale 25, Educatie 18, Asistenta sociala 14, Cultura 12 |
| b-village | 62 | S 60, D 2 | Educatie 56, Asistenta sociala 4 |

### Overlap and disagreement
- d1-fix and d2: 230 records have both, 1 disagrees: Giurgiu `SCOALA CU CLASELE I-IV NEAJLOV COMUNA CLEJANI GIURGIU`, d1 100521 (the county seat Giurgiu: the name ends with the county name and has no `jud` word), d2 101984 (Clejani); d2 is right. d1-fix adds **1,772** records that d2 does not code (outside Bucuresti).
- b-fix and d2: 3 in common, 0 disagree. b-fix and d1-fix: 9 in common, 0 disagree. b-fix adds **57** records that neither d1-fix nor d2 codes.
- b-village and d2: 4 in common, 0 disagree. b-village and d1-fix: 10 in common, **2 disagree** (Iasi `Scoala cu clasele I-VIII Pircovaci`: b-village 95355, d1-fix 95060; Suceava `Scoala cu clasele I-VIII Corocaiesti`: b-village 151022, d1-fix 146263). In both the d1-fix code is the county seat, taken from the county name at the end; the b-village code is plausible.
- The union of d2, d1-fix and b-fix (outside Bucuresti): **2,328** records (d2 499 + d1-fix new 1,772 + b-fix new 57).
- The yield of d1-fix is 1,772 of 2,002 outside d2. The d1-fix precision where d2 is empty is 99.33 % on the test half (above).

### Samples of 30 random yield records (outside Bucuresti; `sha1("spike2"+id)` order)
Format: id | name | county | code | `DENLOC` of the code | (b) MF locality.

**d1-fix, records that d2 does not code**
- G31031 | COLEGIUL NATIONAL IONITA ASAN CARACAL | Olt | 125472 MUNICIPIUL CARACAL
- Dcabc55ce | SCOALA GIMNAZIALA NR 4 BORSA | Maramures | 106746 ORAŞ BORŞA
- Daa67dc22 | SCOALA GIMNAZIALA SAVA POPOVICI BARCIANU RASINARI | Sibiu | 143520 RĂŞINARI
- Dd055dde8 | SCOALA GIMNAZIALA NICOLAE BALCESCU CRAIOVA | Dolj | 69900 MUNICIPIUL CRAIOVA
- Pgradinita-nr-2-voluntari | GRĂDINIŢA NR 2 VOLUNTARI | Ilfov | 179551 ORAŞ VOLUNTARI
- G39066 | LICEUL PEDAGOGIC TULCEA | Tulcea | 159614 MUNICIPIUL TULCEA
- De2f5ffee | SCOALA GIMNAZIALA NR 1 IASLOVAT | Suceava | 151442 IASLOVĂŢ
- G18201 | Politia Comunitara Craiova | Dolj | 69900 MUNICIPIUL CRAIOVA
- G07262 | Caminul Cultural Vlasinesti | Botosani | 39792 VLĂSINEŞTI
- Pliceul-tehnologic-justinian-marina-baile-olanesti-judetul-valcea | Liceul Tehnologic „Justinian Marina”, Băile Olănești, județul Vâlcea | Valcea | 167696 ORAŞ BĂILE OLĂNEŞTI
- G35068 | GRADINITA CU PROGRAM PRELUNGIT NR.12 MEDIAS | Sibiu | 143619 MUNICIPIUL MEDIAŞ
- Pscoala-gimnaziala-al-i-cuza-podu-iloaiei-judetul-iasi | Școala Gimnazială „Al. I. Cuza” Podu Iloaiei , județul Iași | Iasi | 98373 ORAŞ PODU ILOAIEI
- Pliceul-tehnologic-stefan-banulescu-calarasi | Liceul Tehnologic „Ștefan Bănulescu”, Călărași | Calarasi | 92569 MUNICIPIUL CĂLĂRAŞI
- Pscoala-gimnaziala-nr1-1-decembrie | ȘCOALA GIMNAZIALĂ NR.1 -1 DECEMBRIE | Ilfov | 102543 1 DECEMBRIE
- Pscoala-gimnaziala-grozavesti-corbii-mari-judetul-dambovita | Școala Gimnazială Grozăvești Corbii Mari, județul Dâmbovița | Dambovita | 66857 CORBII MARI
- G12278 | Scoala cu clasele I-VIII Galbinasi Judetul Calarasi | Calarasi | 179962 GĂLBINAŞI
- G04203 | GRADINITA NR. 29 BACAU | Bacau | 20297 MUNICIPIUL BACĂU
- G33145 | SCOALA GIMNAZIALA ADY SINCAI CEHU SILVANIEI | Salaj | 139740 ORAŞ CEHU SILVANIEI
- G18422 | SCOALA CU CLS. I - VIII, TESLUI | Dolj | 74411 TESLUI
- D320b407e | GRADINITA CU PROGRAM PRELUNGIT NR 3 SLATINA | Olt | 125347 MUNICIPIUL SLATINA
- G37218 | SCOALA CU CLASELE I-VIII PERETU | Teleorman | 153543 PERETU
- D5899caf7 | GRADINITA CU PROGRAM PRELUNGIT NR 14 TECUCI | Galati | 75203 MUNICIPIUL TECUCI
- D0e4f89b9 | SCOALA GIMNAZIALA ROBERT FICHEUX NR 1 VOLUNTARI | Ilfov | 179551 ORAŞ VOLUNTARI
- G33043 | GRADINITA NR.2 ZALAU | Salaj | 139704 MUNICIPIUL ZALĂU
- Pscoala-gimnaziala-nr-1-marsa | Școala Gimnazială Nr. 1 Mârșa | Giurgiu | 104225 MÂRŞA
- G34058 | GRADINITA CU PROGRAM PRELUNGIT NR.7 SATU MARE | Satu Mare | 136483 MUNICIPIUL SATU MARE
- G22313 | Scoala Generala Nr.8 "Miron Cristea" Toplita | Harghita | 83632 MUNICIPIUL  TOPLIŢA
- G02147 | Spitalul Clinic Municipal Arad | Arad | 9262 MUNICIPIUL ARAD
- G07181 | scoala de Arte si Meserii - Invatamant Special Botosani | Botosani | 35731 MUNICIPIUL BOTOŞANI
- G12119 | GRADINITA CU PROGRAM NORMAL BOBOCEL GRADISTEA | Calarasi | 93664 GRĂDIŞTEA

**b-fix**
- D8ed08cba | CENTRUL DE INGRIJIRE SI ASISTENTA REGHIN | Mures | 114809 MUNICIPIUL REGHIN | MF Reghin
- G08276 | REGIA AUTONOMA ADMINISTRATIA ZONEI LIBERE BRAILA | Braila | 42682 MUNICIPIUL BRĂILA | MF Brăila
- D8de2c942 | REGIA NATIONALA A PADURILOR ROMSILVA MUZEUL CINEGETIC AL CARPATILOR POSADA RA | Prahova | 131336 ORAŞ COMARNIC | MF Comarnic
- Df002c096 | CENTRUL DE INGRIJIRE SI ASISTENTA GLODENI | Mures | 117113 GLODENI | MF Glodeni
- D11bba9d1 | REGIA DE ADMINISTRARE A DOMENIULUI PUBLIC SI PRIVAT AL JUDETULUI ARGES R A | Arges | 13169 MUNICIPIUL PITEŞTI | MF Piteşti
- S12938965 | Scoala Gimnaziala nr.1 Bals | Olt | 125418 ORAŞ BALŞ | MF Balş
- D649b3971 | CRESA PETRE D ROSCA BALS | Olt | 125418 ORAŞ BALŞ | MF Balş
- G16018 | Centrul de Cultura al Judetului Covasna | Covasna | 63394 MUNICIPIUL SFÂNTU GHEORGHE | MF Sfântu Gheorghe
- G35251 | SERVICIUL PUBLIC DE ADMINISTRARE A DOMENIULUI PUBLIC SI PRIVAT AL MUNICIPIULUI SIBIU | Sibiu | 143450 MUNICIPIUL SIBIU | MF Sibiu
- G13224 | UNIVERSITATEA EFTIMIE MURGU | Caras Severin | 50790 MUNICIPIUL REŞIŢA | MF Reşiţa
- S12828202 | SCOALA GIMNAZIALA NR. 3 CUGIR | Alba | 1696 ORAŞ CUGIR | MF Cugir
- S17130552 | SCOALA GIMNAZIALA VINATORI | Iasi | 100086 VÂNĂTORI | MF Vânători
- G29016 | Camin pentru persoane varstnice | Mures | 114319 MUNICIPIUL TÂRGU MUREŞ | MF Târgu Mureş
- D5afb5e41 | CENTRUL DE RECUPERARE SI REABILITARE NEUROPSIHIATRICA BRANCOVENESTI | Mures | 115897 BRÂNCOVENEŞTI | MF Brâncoveneşti
- Dd77cf70c | TEATRUL GEORGE CIPRIAN | Buzau | 44818 MUNICIPIUL BUZĂU | MF Buzău
- S29335047 | SCOALA GIMNAZIALA NR.1, CERNAVODA | Constanta | 60776 ORAŞ CERNAVODĂ | MF Cernavodă
- Dd5212ac4 | SOCIETATEA COMPLEXUL ENERGETIC VALEA JIULUI | Hunedoara | 86990 MUNICIPIUL PETROŞANI | MF Petroşani
- G25275 | REGIA AUTONOMA DE GOSPODARIE COMUNALA SI LOCATIVA | Iasi | 95391 MUNICIPIUL PAŞCANI | MF PASCANI
- G03285 | Administratia Domeniului Public Pitesti | Arges | 13169 MUNICIPIUL PITEŞTI | MF Piteşti
- G39131 | REGIA AUTONOMA ADMINISTRATIA ZONEI LIBERE SULINA | Tulcea | 159767 ORAŞ SULINA | MF Sulina
- G28138 | Regia Autonoma Pentru Activitati Nucleare | Mehedinti | 109773 MUNICIPIUL DROBETA-TURNU SEVERIN | MF Drobeta-Turnu Severin
- G08265 | COMPANIA DE UTILITATI PUBLICE DUNAREA BRAILA | Braila | 42682 MUNICIPIUL BRĂILA | MF Brăila
- D9de81a51 | SERVICIUL PUBLIC ADMINISTRARE BAZE SPORTIVE SI DE AGREMENT AL MUNICIPIULUI SIBIU | Sibiu | 143450 MUNICIPIUL SIBIU | MF Sibiu
- S30092898 | CLUB SPORTIV AURORA BAICOI | Prahova | 130981 ORAŞ BĂICOI | MF Băicoi
- Dbd10fbdd | SERVICIUL PUBLIC DE TRANSPORT LOCAL SLOBOZIA | Ialomita | 92658 MUNICIPIUL SLOBOZIA | MF Slobozia
- S32209537 | GRADINITA CU PROGRAM PRELUNGIT NR. 21 | Iasi | 95060 MUNICIPIUL IAŞI | MF Iaşi
- S4291891 | GRADINITA CU PROGRAM PRELUNGIT NR.2 SIMLEU SILVANIEI | Salaj | 139884 ORAŞ ŞIMLEU SILVANIEI | MF Şimleu Silvaniei
- G17042 | Centrul de Recuperare si Reabilitare a Persoanelor cu Handicap Moreni-Tuicani | Dambovita | 65841 MUNICIPIUL  MORENI | MF Moreni
- S19066120 | SCOALA GIMNAZIALA DAN BERINDEI | Teleorman | 151870 MUNICIPIUL ROŞIORI DE VEDE | MF Roşiori de Vede
- D91443dc9 | SERVICIUL PUBLIC DE GESTIONARE A CAINILOR FARA STAPAN | Sibiu | 143450 MUNICIPIUL SIBIU | MF Sibiu

**b-village**
- S29050040 | SCOALA GIMNAZIALĂ ,,ROMUL MOTORCA ,,AGRISU MARE | Arad | 12509 TÂRNOVA | MF Agrişu Mare
- S28156663 | SCOALA GIMNAZIALA CANDESTI | Buzau | 50102 VERNEŞTI | MF Cândeşti
- S28097931 | SCOALA CU CLASELE I-VIII NEREJU MIC | Vrancea | 176944 NEREJU | MF Nereju Mic
- S4205467 | CENTRUL DE INGRIJIRE SI ASISTENTA SOCIALA "SF.MARIA" BALDOVINESTI | Braila | 44391 VĂDENI | MF Baldovineşti
- S28538353 | SCOALA GIMNAZIALA NR.1 SAT RADENI | Vaslui | 163486 DRAGOMIREŞTI | MF Rădeni
- S28278881 | SCOALA GIMNAZIALA TUREAC | Bistrita Nasaud | 35090 TIHA BÂRGĂULUI | MF Tureac
- S17140670 | SCOALA GIMNAZIALA SÎRCA | Iasi | 95792 BĂLŢAŢI | MF Sârca
- S17152836 | SCOALA"DIMITRIE ANGHEL" CORNESTI | Iasi | 97919 MIROSLAVA | MF Corneşti
- S51196697 | ADI PENTRU INFIINTARE SISTEM INTELIGENT DE DISTRIBUTIE GAZE NATURALE IN COMUNELE MILCOIU, NICOLAE BALCESCU SI DANICEI | Valcea | 171628 NICOLAE BĂLCESCU | MF Rotărăşti
- S4469540 | CENTRUL DE CULTURA BRATIANU | Arges | 16757 LEORDENI | MF Ciolceşti
- S17493418 | SCOALA GIMNAZIALA IGHISU NOU | Sibiu | 143619 MUNICIPIUL MEDIAŞ | MF Ighişu Nou
- S32620299 | SCOALA GIMNAZIALA PIATRA | Olt | 128105 ORAŞ PIATRA-OLT | MF Piatra
- S29062966 | SCOALA GIMNAZIALA "PROFESOR OPREA MIHAI" | Prahova | 130712 BRAZI | MF Negoieşti
- S29006290 | SCOALA GIMNAZIALA SAT NEDELEA COMUNA ARICESTII RAHTIVANI | Prahova | 132075 ARICEŞTII RAHTIVANI | MF Nedelea
- S24437410 | SCOALA GIMNAZIALA NR. 1, SAT PARPANITA-NEGRESTI | Vaslui | 161856 ORAŞ NEGREŞTI | MF Parpaniţa
- S35193346 | Gradinita cu Program normal Roza Venerini | Neamt | 120888 CORDUN | MF Pildeşti
- S28979953 | SCOALA GIMNAZIALA CERNETI | Mehedinti | 109826 ŞIMIAN | MF Cerneţi
- S29001624 | SCOALA GIMNAZIALA SAT DIRVARI COMUNA VALEA CALUGAREASCA | Prahova | 135949 VALEA CĂLUGĂREASCĂ | MF Dârvari
- S28777121 | SCOALA GIMNAZIALA NR.2 | Giurgiu | 104831 ROATA DE JOS | MF Cartojani
- S33589590 | SCOALA GIMNAZIALA GAINESTI | Suceava | 150258 SLATINA | MF Găineşti
- S33556917 | SCOALA GIMNAZIALA DIMITRIE CANTEMIR FETESTI | Ialomita | 92701 MUNICIPIUL FETEŞTI | MF Feteşti-Gara
- S18006421 | SCOALA PROFESIONALA RASCRUCI | Cluj | 56210 BONŢIDA | MF Răscruci
- S29075524 | SCOALA GIMNAZIALA IZVIN | Timis | 158314 ORAŞ RECAŞ | MF Izvin
- S23829408 | Centrul de Recuperare si Reabilitare Rîu Vadului | Sibiu | 146021 BOIŢA | MF Lazaret
- S28219311 | SCOALA GIMNAZIALA NR.1 POENARI | Giurgiu | 105623 ULMI | MF Poenari
- S28743544 | SCOALA GIMNAZIALA FINTEUSU MIC | Maramures | 108712 SATULUNG | MF Finteuşu Mic
- S18260526 | SCOALA GIMNAZIALA GULIA | Suceava | 148006 ORAŞ DOLHASCA | MF Gulia
- S17533458 | SCOALA CHICEREA | Iasi | 95293 TOMEŞTI | MF Chicerea
- S17155646 | SCOALA GIMNAZIALA CÎRJOAIA | Iasi | 96478 COTNARI | MF Cârjoaia
- S29513241 | SCOALA GIMNAZIALA CONSTANTIN BRANCOVEANU | Arges | 13392 ORAŞ ŞTEFĂNEŞTI | MF Valea Mare-Podgoria

### Recommendation
- **d1-fix passes** (99.18 % on the test half, 99.33 % where d2 is empty). Build it after d2, as a second rule: apply it only to records that d2 does not code, outside Bucuresti, and give no code when d1-fix and d2 differ (1 case). The risk: a thin margin (16 wrong in 1,956); the wrong cases are a school in a village and names that equal a UAT name. A gate on the number of wrong cases in a future measure would be 1 %.
- **b-fix passes** (100 %, 0 wrong in 475). The yield is small (69, 57 new). Build it with the category list above. Do not extend it to Companii de stat, Altele, Asociatii or Agricultura without a new measure.
- **b-village does not pass the method**: no known record can test it. 2 of 10 overlaps with d1-fix differ. Do not build.
- Bucuresti: no method (spike 1 advice stays). The 499 records without a county stay without a code.

### Assumptions
1. The record `siruta` is the truth, as in spike 1. It comes from the ANAF seat address, so a "wrong" case can be a doubtful test code (the `Primaria Comunei X <seat>` names).
2. The first-name list `FIRST` is mine; it was fitted to the tune wrong cases and my own knowledge. The test half shows that it is not tied to the tune half (precision rose 98.56 -> 99.18).
3. The sample order is a hash of `spike2` plus the id; it is fixed.
4. Counts come from one run on the scratchpad copy of `institutii.csv`. The other agent rebuilds the file at the same time, so later counts can differ.

Built 2026-12-05 (brief `briefs/uat-from-name.md`): d2, d1-fix and b-fix are in `consolidate.py` (`apply_uat_from_name`); 2,327 records coded, 1 disagreement. The build reproduced the yield figures of this report (d2 499, d1-fix 2,002, b-fix 69).
