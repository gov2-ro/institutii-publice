"""Regression fixtures for scripts/consolidate.py: matching ambiguity and category rules.

Run from the repo root:  python3 -m unittest discover -s tests
The tests use tiny synthetic ANAF lists and need neither openpyxl nor the ignored source inputs.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import consolidate as c  # noqa: E402


def row(cif, name, county="Valcea", uat="Comuna Test"):
    return {"county": county, "cif": str(cif), "cif_tva": None, "name": name, "uat": uat, "address": None,
            "parent_cifs": []}


def linker(rows, fillers=400):
    """Fillers keep token IDF high (the linker ignores very common words when it looks for candidates).
    The 'Ilfov' filler makes 'ilfov' a known county name."""
    base = [row(900000 + k, f"Zzfiller{k} Qqfiller{k}", county="Ilfov" if k == 0 else "Alba", uat="Comuna F")
            for k in range(fillers)]
    return c.Linker(rows + base)


class ExactCanonical(unittest.TestCase):
    def test_exact_tie_is_not_merged_and_lists_candidates(self):
        L = linker([row(30, "Tribunalul Valcea", uat="Municipiul Ramnicu Valcea"),
                    row(10, "Tribunalul Valcea", uat="Municipiul Ramnicu Valcea")])
        tier, idx, score, cands = L.link("Valcea", "TRIBUNALUL VALCEA")
        self.assertEqual(tier, "ambiguous")
        self.assertEqual([x["cif"] for x in cands], ["10", "30"])      # sorted by -score, cif
        self.assertEqual({x["tier"] for x in cands}, {"exact"})

    def test_hint_resolves_a_tie_when_it_singles_out_one_row(self):
        L = linker([row(1, "Scoala Gimnaziala", uat="Comuna Alfa"), row(2, "Scoala Gimnaziala", uat="Orasul Horezu")])
        tier, idx, score, cands = L.link("Valcea", "Scoala Gimnaziala", "Horezu")
        self.assertEqual((tier, [L.anaf[i]["cif"] for i in idx], cands), ("exact", ["2"], []))

    def test_hint_that_does_not_distinguish_leaves_the_tie(self):
        L = linker([row(1, "Scoala Gimnaziala", uat="Comuna Alfa"), row(2, "Scoala Gimnaziala", uat="Orasul Beta")])
        for hint in (None, "Nowhere", "a"):                     # none, no match, or several matches
            tier, idx, score, cands = L.link("Valcea", "Scoala Gimnaziala", hint)
            self.assertEqual(tier, "ambiguous", hint)
            self.assertEqual([x["cif"] for x in cands], ["1", "2"])

    def test_generic_school_names_in_two_uats_stay_distinct(self):
        L = linker([row(1, "SCOALA GIMNAZIALA", uat="Comuna Alfa"), row(2, "SCOALA GIMNAZIALA", uat="Comuna Beta")])
        self.assertEqual(L.link("Valcea", "Scoala Gimnaziala")[0], "ambiguous")
        got = {h: L.anaf[L.link("Valcea", "Scoala Gimnaziala", h)[1][0]]["cif"] for h in ("Alfa", "Beta")}
        self.assertEqual(got, {"Alfa": "1", "Beta": "2"})

    def test_commune_wins_over_its_service_with_the_same_canonical_key(self):
        L = linker([row(1, "CONSILIUL LOCAL STOENESTI - SERVICIUL APA"), row(2, "COMUNA STOENESTI")])
        tier, idx, score, cands = L.link("Valcea", "Primaria Comunei Stoenesti")
        self.assertEqual((tier, L.anaf[idx[0]]["cif"]), ("canonical", "2"))

    def test_genitive_municipality_name_is_a_local_authority(self):
        self.assertEqual(c.prep("MUNICIPIULUI MANGALIA"), ("uat", "uat:mangalia"))
        self.assertEqual(c.prep("MUNICIPIUL MANGALIA"), ("uat", "uat:mangalia"))
        self.assertEqual(c.prep("CONSILIUL JUDETEAN CONSTANTA")[1], "uat:judet:constanta")
        L = linker([row(1, "MUNICIPIUL MANGALIA", county="Constanta")])
        self.assertEqual(L.link("Constanta", "MUNICIPIULUI MANGALIA")[0], "canonical")


class UnitTier(unittest.TestCase):
    def test_same_county_singles_out_one_unit(self):
        L = linker([row(1, "Unitatea Militara 02512 Alfa", county="Bucuresti"),
                    row(2, "Unitatea Militara 02512 Beta", county="Constanta")])
        tier, idx, score, cands = L.link("Constanta", "UM 02512 M Constanta")
        self.assertEqual((tier, L.anaf[idx[0]]["cif"]), ("unit", "2"))

    def test_units_in_one_county_are_ambiguous(self):
        L = linker([row(1, "Unitatea Militara 02512 Alfa", county="Bucuresti"),
                    row(2, "Unitatea Militara 02512 Beta", county="Bucuresti")])
        tier, idx, score, cands = L.link("Constanta", "UM 02512 M Constanta")
        self.assertEqual((tier, [x["cif"] for x in cands]), ("ambiguous", ["1", "2"]))


class Tokens(unittest.TestCase):
    def test_dsp_ilfov_is_not_dsp_bucuresti(self):
        rows = [row(4400956, "DIRECTIA DE SANATATE PUBLICA A MUNICIPIULUI BUCURESTI", county="Bucuresti"),
                row(11445640, "DIRECTIA DE SANATATE PUBLICA A JUDETULUI ILFOV", county="Bucuresti")]
        L = linker(rows)
        tier, idx, score, cands = L.link("Bucuresti", "Directia de Sanatate Publica Ilfov - Sector 1", "Sector 1")
        self.assertEqual((tier, L.anaf[idx[0]]["cif"]), ("tokens", "11445640"))
        tier, idx, score, cands = L.link("Bucuresti", "Directia de Sanatate Publica a Municipiului Bucuresti")
        self.assertEqual((tier, L.anaf[idx[0]]["cif"]), ("exact", "4400956"))

    def test_without_geographic_evidence_the_dsp_pair_stays_ambiguous(self):
        rows = [row(4400956, "DIRECTIA DE SANATATE PUBLICA A MUNICIPIULUI BUCURESTI", county="Bucuresti"),
                row(11445640, "DIRECTIA DE SANATATE PUBLICA A JUDETULUI ILFOV", county="Bucuresti")]
        tier, idx, score, cands = linker(rows).link("Bucuresti", "Directia de Sanatate Publica")
        self.assertEqual((tier, [x["cif"] for x in cands]), ("ambiguous", ["11445640", "4400956"]))

    def test_das_dorohoi_is_not_das_botosani(self):
        rows = [row(4392462, "DIRECTIA ASISTENTA SOCIALA", county="Botosani", uat="Municipiul Dorohoi"),
                row(15305089, "DIRECTIA DE ASISTENTA SOCIALA", county="Botosani", uat="Municipiul Botosani")]
        L = linker(rows)
        tier, idx, score, cands = L.link("Botosani", "Directia de Asistenta Sociala Botosani", "Botosani")
        self.assertEqual((tier, L.anaf[idx[0]]["cif"]), ("tokens", "15305089"))
        tier, idx, score, cands = L.link("Botosani", "Directia de Asistenta Sociala Botosani")   # no hint
        self.assertEqual(tier, "ambiguous")
        self.assertEqual([x["cif"] for x in cands], ["15305089", "4392462"])      # equal scores: by CIF text

    def test_incompatible_number_does_not_shadow_an_eligible_row(self):
        rows = [row(1, "Scoala Gimnaziala Nr 2 Mihai Viteazul"), row(2, "Scoala Gimnaziala nr. 1 Mihai Viteazul")]
        L = linker(rows)
        tier, idx, score, cands = L.link("Valcea", "Scoala Gimnaziala Mihai Viteazul nr 1")
        self.assertIn(tier, c.TIER_RANK)
        self.assertEqual(L.anaf[idx[0]]["cif"], "2")

    def test_other_number_alone_is_not_a_match(self):
        L = linker([row(1, "Scoala Gimnaziala Nr 2 Mihai Viteazul")])
        self.assertIsNone(L.link("Valcea", "Scoala Gimnaziala Mihai Viteazul nr 1")[0])

    def test_token_tie_lists_sorted_candidates_and_no_merge(self):
        rows = [row(7, "Liceul Teoretic Mihai Eminescu"), row(5, "Liceul Teoretic Eminescu Mihai")]
        tier, idx, score, cands = linker(rows).link("Valcea", "Eminescu Mihai Liceul Teoretic")
        self.assertEqual(tier, "ambiguous")
        self.assertEqual([(x["cif"], x["tier"]) for x in cands], [("5", "tokens"), ("7", "tokens")])

    def test_candidate_fields(self):
        one = [{"cif": "1", "tier": "weak", "score": 0.6}]
        two = one + [{"cif": "2", "tier": "weak", "score": 0.6}]
        self.assertEqual(c.candidate_fields(one), ("1", []))
        self.assertEqual(c.candidate_fields(two), (None, two))
        self.assertEqual(c.candidate_fields([]), (None, []))
        merged = c.union_candidates([two, [{"cif": "2", "tier": "tokens", "score": 0.9}]])
        self.assertEqual([(x["cif"], x["score"]) for x in merged], [("2", 0.9), ("1", 0.6)])


class Categories(unittest.TestCase):
    def test_agriculture_umbrella_does_not_make_culture(self):
        self.assertEqual(c.categorize("OPAQUE NAME", ["MINISTERUL AGRICULTURII SI DEZVOLTARII RURALE"]), c.AGRI)
        self.assertEqual(c.categorize("OPAQUE NAME", ["MINISTERUL CULTURII"]), c.CULT)

    def test_abbreviation_fragment_is_not_a_company(self):
        self.assertEqual(c.categorize("D S V S A ALBA LABORATOR SANITAR VETERINAR"), c.AGRI)

    def test_real_companies_stay_companies(self):
        for name in ("ELECTRICA S A", "CONPET SA", "X S.R.L.", "C N A I R S A SECTIA DRUMURI NATIONALE TARGU MURES",
                     "TELECOMUNICATII C F R SA", "COMPANIA NATIONALA DE ADMINISTRARE A INFRASTRUCTURII RUTIERE"):
            self.assertEqual(c.categorize(name), c.COMPANY, name)

    def test_mangalia_municipality_is_local_authority(self):
        self.assertEqual(c.categorize("MUNICIPIULUI MANGALIA"), c.LOCAL)


def source_rec(id_, name, county="Alba", **extra):
    """A source-only record in the shape main() builds (only the fields merge_same_name and infer_sectors read)."""
    src = {"R": "roepas", "G": "registrul", "D": "declaratii", "P": "posturi"}[id_[0]]
    return {"id": id_, "name": name, "county": county, "uat": None, "cif": None, "category": c.OTHER,
            "sources": [src], "link": {}, "possible_duplicate_of": None, "_cands": [],
            **({"registrul_nums": [id_[1:]]} if src == "registrul" else {}),
            **({"declaratii_count": 7, "declaratii_group": None, "declaratii_by_county": None}
               if src == "declaratii" else {}), **extra}


class Sectors(unittest.TestCase):
    def test_labels_are_unified(self):
        want = "Sectorul 3 al Municipiului Bucuresti"
        for raw in ("Sector 3", "Sectorul 3", "SECTORUL 3 AL MUNICIPIULUI BUCURESTI", "sector3"):
            self.assertEqual(c.sector_label(raw), want, raw)
        for raw in ("Sector 7", "Comuna Test", None):
            self.assertEqual(c.sector_label(raw), raw)

    def test_sector_from_name(self):
        f = c.sector_in_name
        self.assertEqual(f("ADMINISTRATIA DOMENIULUI PUBLIC SECTOR 1"), "Sectorul 1 al Municipiului Bucuresti")
        self.assertEqual(f("Primaria Sectorului 6"), "Sectorul 6 al Municipiului Bucuresti")
        self.assertEqual(f("Directia X sect. 4"), "Sectorul 4 al Municipiului Bucuresti")
        self.assertEqual(f("Directia sector 2 si sector 2"), "Sectorul 2 al Municipiului Bucuresti")
        self.assertIsNone(f("Directia sector 1 si sector 2"))      # two sectors: no guess
        self.assertIsNone(f("Directia sector 7"))                  # not a Bucuresti sector
        self.assertIsNone(f("Directia Generala"))

    def test_infer_only_for_bucuresti_without_uat(self):
        recs = [source_rec("G1", "ADMINISTRATIA PIETELOR SECTOR 2", "Bucuresti"),
                source_rec("G2", "ADMINISTRATIA PIETELOR SECTOR 2", "Alba"),
                source_rec("G3", "ADMINISTRATIA PIETELOR SECTOR 1 SI SECTOR 2", "Bucuresti"),
                source_rec("G4", "ADMINISTRATIA PIETELOR SECTOR 3", "Bucuresti", uat="Sector 1")]
        stats = c.infer_sectors(recs)
        self.assertEqual([r["uat"] for r in recs], ["Sectorul 2 al Municipiului Bucuresti", None, None,
                                                    "Sectorul 1 al Municipiului Bucuresti"])
        self.assertEqual(recs[0]["uat_source"], "name")
        self.assertNotIn("uat_source", recs[3])
        self.assertEqual((stats["inferred"], stats["unified"], stats["ambiguous"]), (1, 1, 1))


class SameName(unittest.TestCase):
    def test_priority_union_and_provenance(self):
        recs = [source_rec("D9", "Judecatoria Filiasi"), source_rec("G5", "JUDECATORIA FILIASI"),
                source_rec("R2", "Judecatoria Filiasi", website="x.ro", sources=["roepas"])]
        stats = c.merge_same_name(recs)
        self.assertEqual([r["id"] for r in recs], ["R2"])
        r = recs[0]
        self.assertEqual(r["sources"], ["roepas", "registrul", "declaratii"])
        self.assertEqual(r["link"], {"registrul": "same_name", "declaratii": "same_name"})
        self.assertEqual((r["merged_ids"], r["registrul_nums"], r["declaratii_count"]), (["G5", "D9"], ["5"], 7))
        self.assertEqual(stats["ids"], 2)

    def test_candidates_union_and_single_multiple_rule(self):
        one = lambda cif: [{"cif": cif, "tier": "weak", "score": 0.6}]
        same = [source_rec("G5", "Judecatoria Filiasi", possible_duplicate_of="1", _cands=one("1")),
                source_rec("D9", "Judecatoria Filiasi", possible_duplicate_of="1", _cands=one("1"))]
        c.merge_same_name(same)
        self.assertEqual((same[0]["possible_duplicate_of"], "match_candidates" in same[0]), ("1", False))
        diff = [source_rec("G5", "Judecatoria Filiasi", possible_duplicate_of="1", _cands=one("1")),
                source_rec("D9", "Judecatoria Filiasi", possible_duplicate_of="2", _cands=one("2"))]
        c.merge_same_name(diff)
        self.assertIsNone(diff[0]["possible_duplicate_of"])
        self.assertEqual([x["cif"] for x in diff[0]["match_candidates"]], ["1", "2"])

    def test_stays_separate(self):
        cases = {
            "same source twice": [source_rec("G1", "Judecatoria Filiasi"), source_rec("G2", "Judecatoria Filiasi")],
            "other county": [source_rec("G1", "Judecatoria Filiasi"), source_rec("D1", "Judecatoria Filiasi", "Dolj")],
            "generic name": [source_rec("G1", "PRIMARIA"), source_rec("D1", "PRIMARIA")],
            "generic family head": [source_rec("G1", "SCOALA GIMNAZIALA"), source_rec("D1", "SCOALA GIMNAZIALA")],
            "village school": [source_rec("G1", "Scoala Gimnaziala Ion Creanga"),
                               source_rec("D1", "Scoala Gimnaziala Ion Creanga")],
            "different sectors": [source_rec("G1", "Directia Venituri - Sector 1", "Bucuresti"),
                                  source_rec("D1", "Directia Venituri - Sector 2", "Bucuresti")],
        }
        for label, recs in cases.items():
            n = len(recs)
            c.merge_same_name(recs)
            self.assertEqual(len(recs), n, label)
            self.assertTrue(all("merged_ids" not in r for r in recs), label)

    def test_anaf_records_are_never_touched(self):
        anaf = {**source_rec("G1", "Judecatoria Filiasi"), "id": "A1", "cif": "1", "sources": ["anaf"]}
        recs = [anaf, source_rec("D1", "Judecatoria Filiasi")]
        c.merge_same_name(recs)
        self.assertEqual(len(recs), 2)


class SectorAndNationwide(unittest.TestCase):

    def test_sector_suffix_matches_name_without_sector(self):
        recs = [source_rec("R1", "Banca Nationala - Sector 3", "Bucuresti"), source_rec("G1", "Banca Nationala", "Bucuresti")]
        c.merge_same_name(recs)
        self.assertEqual([(r["id"], r["merged_ids"]) for r in recs], [("R1", ["G1"])])

    def test_nationwide_needs_bucuresti_and_unique_name(self):
        recs = [source_rec("R1", "Registrul Auto Roman", "Bucuresti"), source_rec("G1", "Registrul Auto Roman", "Alba")]
        c.merge_same_name(recs, nationwide=True)
        self.assertEqual([(r["id"], r["merged_ids"]) for r in recs], [("R1", ["G1"])])
        recs = [source_rec("G1", "Biroul X", "Alba"), source_rec("D1", "Biroul X", "Dolj")]
        c.merge_same_name(recs, nationwide=True)
        self.assertEqual(len(recs), 2)

    def test_strip_sector_suffix_keeps_collisions(self):
        recs = [source_rec("R1", "Banca - Sector 3", "Bucuresti"), source_rec("R2", "Directia - Sector 1", "Bucuresti"),
                source_rec("R3", "Directia - Sector 2", "Bucuresti")]
        c.strip_sector_suffix(recs)
        self.assertEqual([r["name"] for r in recs], ["Banca", "Directia - Sector 1", "Directia - Sector 2"])
        self.assertEqual(recs[0]["aliases"], ["Banca - Sector 3"])

    def test_curated_merge_and_parent(self):
        anaf = {**source_rec("R9", "MINISTERUL X"), "id": "A1", "cif": "1", "sources": ["anaf"], "parents": []}
        gone, sub = source_rec("R1", "Ministerul Y"), source_rec("R2", "Directia Z")
        recs = [anaf, gone, sub]
        stats = c.apply_curated_merges(recs, [
            {"id": "R1", "kind": "merge", "target_id": "A1", "new_name": ""}, {"id": "R2", "kind": "parent", "target_id": "A1", "new_name": ""}])
        self.assertEqual([r["id"] for r in recs], ["A1", "R2"])
        self.assertEqual((anaf["merged_ids"], anaf["sources"], anaf["aliases"]), (["R1"], ["anaf", "roepas"], ["Ministerul Y"]))
        self.assertEqual(sub["parents"][0]["cif"], "1")
        self.assertEqual(dict(stats), {"merge": 1, "parent": 1})


class SameBody(unittest.TestCase):

    def test_link_set_and_bad_ids_stop(self):
        import tempfile, pathlib
        recs = [{"id": "A1"}, {"id": "A2"}]
        with tempfile.TemporaryDirectory() as d:
            ok = pathlib.Path(d) / "ok.csv"
            ok.write_text("id,same_body_as\nA2,A1\n", encoding="utf-8")
            self.assertEqual(c.apply_same_body(recs, ok), 1)
            self.assertEqual((recs[1]["same_body_as"], "same_body_as" in recs[0]), ("A1", False))
            bad = pathlib.Path(d) / "bad.csv"
            bad.write_text("id,same_body_as\nA2,A9\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                c.apply_same_body(recs, bad)


class LooseNames(unittest.TestCase):

    def test_spelling_and_same_source_twice_merge(self):
        recs = [source_rec("G1", "INSPECTORATUL DE POLIŢIE JUDEŢEAN VALCEA", "Valcea"),
                source_rec("G2", "Inspectoratul de Politie Judetean Valcea", "Valcea"),
                source_rec("D1", "INSPECTORATUL DE POLITIE JUDETEAN VALCEA", "Valcea")]
        stats = c.merge_loose_names(recs)
        self.assertEqual((len(recs), recs[0]["id"], recs[0]["merged_ids"], stats["ids"]), (1, "G1", ["G2", "D1"], 2))

    def test_local_and_two_anaf_stay_apart(self):
        recs = [source_rec("G1", "Scoala Gimnaziala Ion Creanga", "Alba"), source_rec("D1", "Scoala Gimnaziala Ion Creanga", "Alba")]
        c.merge_loose_names(recs)
        self.assertEqual(len(recs), 2)
        a1 = {**source_rec("R9", "Directia X"), "id": "A1", "cif": "1", "sources": ["anaf"]}
        a2 = {**a1, "id": "A2", "cif": "2"}
        recs = [a1, a2, source_rec("D1", "Directia X")]
        c.merge_loose_names(recs)
        self.assertEqual(len(recs), 3)


class AbsorbedIds(unittest.TestCase):
    OLD = "id,merged_ids\nA1,B1 | B2\nB3,\n"

    def test_absorbed_id_back_as_record_stops(self):
        recs = [{"id": "A1", "merged_ids": ["B1"]}, {"id": "B2"}, {"id": "B3"}]
        with self.assertRaises(SystemExit):
            c.check_absorbed_ids(recs, [("v1", self.OLD)])

    def test_ok_with_trail_and_lost_id_stops(self):
        ok = [{"id": "A1", "merged_ids": ["B1", "B2"]}, {"id": "B3"}]
        c.check_absorbed_ids(ok, [("v1", self.OLD)])
        with self.assertRaises(SystemExit):
            c.check_absorbed_ids([{"id": "A1", "merged_ids": ["B1", "B2"]}], [("v1", self.OLD)])      # B3 vanished

    def test_p_id_whose_slug_is_gone_is_retired(self):
        old = "id,merged_ids\nA1,\nPx,\nPy,\n"
        recs = [{"id": "A1"}, {"id": "Py"}]
        c.check_absorbed_ids(recs, [("v1", old)], posturi_slugs={"y"})
        with self.assertRaises(SystemExit):
            c.check_absorbed_ids(recs, [("v1", old)], posturi_slugs={"x", "y"})

    def test_a_id_whose_cif_left_the_anaf_list_follows_the_cif(self):
        old = "id,merged_ids\nA1,\nA2,\n"
        recs = [{"id": "S1", "cif": "1"}]                  # ANAF dropped CIF 1; SEAP still has it. ANAF dropped CIF 2.
        c.check_absorbed_ids(recs, [("v1", old)])
        self.assertEqual(recs[0]["merged_ids"], ["A1"])   # A2 is retired with a note

    def test_same_ani_name_in_another_county_gets_a_trail(self):
        old = "id,name,merged_ids\nD1,Spitalul X,\nD2,Spitalul X,\n"
        recs = [{"id": "D2", "name": "Spitalul X"}]
        c.check_absorbed_ids(recs, [("v1", old)])
        self.assertEqual(recs[0]["merged_ids"], ["D1"])

    def test_id_listed_by_a_release_follows_its_survivor(self):
        old = "id,name,merged_ids\nG1,X,D1\n"
        recs = [{"id": "A9", "name": "X", "merged_ids": ["G1"]}]       # G1 was absorbed into A9; D1 was dropped on the way
        c.check_absorbed_ids(recs, [("v1", old)])
        self.assertEqual(recs[0]["merged_ids"], ["G1", "D1"])
        with self.assertRaises(SystemExit):
            c.check_absorbed_ids([{"id": "A9", "name": "X"}], [("v1", old)])

    def test_curated_merge_uses_survivor_of_absorbed_id(self):
        keep = {**source_rec("R9", "Ministerul X"), "id": "A1", "cif": "1", "sources": ["anaf"], "merged_ids": ["G5"]}
        sub = source_rec("R1", "Y")
        recs = [keep, sub]
        c.apply_curated_merges(recs, [{"id": "R1", "kind": "merge", "target_id": "G5", "new_name": ""}])
        self.assertEqual((len(recs), keep["merged_ids"]), (1, ["G5", "R1"]))

    def test_unknown_posturi_id_is_skipped_with_a_warning(self):
        import contextlib, io
        keep = {**source_rec("R9", "X"), "id": "A1", "cif": "1", "sources": ["anaf"]}
        recs = [keep]
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            stats = c.apply_curated_merges(recs, [{"id": "Pgone", "kind": "merge", "target_id": "A1", "new_name": ""}])
        self.assertEqual((len(recs), stats["skipped_posturi"], "Pgone" in err.getvalue()), (1, 1, True))

    def test_unknown_id_of_another_kind_stops_the_build(self):
        keep = {**source_rec("R9", "X"), "id": "A1", "cif": "1", "sources": ["anaf"]}
        with self.assertRaises(SystemExit):
            c.apply_curated_merges([keep], [{"id": "R7", "kind": "merge", "target_id": "A1", "new_name": ""}])
        with self.assertRaises(SystemExit):
            c.apply_curated_merges([keep], [{"id": "Pgone", "kind": "merge", "target_id": "A404", "new_name": ""}])


class DeferredMerges(unittest.TestCase):
    def recs(self):
        mk = lambda i, **k: {"id": i, "name": "x", "sources": ["roepas"], "link": {}, "category": "Altele", "cif": None, **k}
        return [mk("R1")]

    def test_s_target_waits_for_the_second_pass(self):
        curated = [{"id": "R1", "kind": "merge", "target_id": "S9", "checked_at": "", "evidence": "", "new_name": ""}]
        recs, deferred = self.recs(), []
        stats = c.apply_curated_merges(recs, curated, None, deferred)
        self.assertEqual((stats["deferred"], len(deferred), [r["id"] for r in recs]), (1, 1, ["R1"]))
        recs.append({"id": "S9", "name": "x", "sources": ["seap"], "link": {}, "category": "Altele", "cif": "9"})
        stats = c.apply_curated_merges(recs, deferred, None)
        self.assertEqual(([r["id"] for r in recs], stats["merge"], recs[0]["merged_ids"]), (["S9"], 1, ["R1"]))

    def test_missing_s_target_in_the_second_pass_stops(self):
        curated = [{"id": "R1", "kind": "merge", "target_id": "S9", "checked_at": "", "evidence": "", "new_name": ""}]
        with self.assertRaises(SystemExit):
            c.apply_curated_merges(self.recs(), curated, None)


class CuratedAliases(unittest.TestCase):

    def test_rows_reach_aliases_by_survivor(self):
        import tempfile, pathlib
        keep = {"id": "G5", "name": "Institutul X", "aliases": [], "merged_ids": ["D9"]}
        other = {"id": "A1", "name": "Agentia Y", "aliases": []}
        with tempfile.TemporaryDirectory() as d:
            f = pathlib.Path(d) / "a.csv"
            f.write_text("institution_id,alias,kind,basis,status\n"
                         "D9,IX,acronym,b,reviewed\n"
                         "G5,institutul  x,acronym,b,reviewed\n"
                         "A1,AY,acronym,b,proposed\n", encoding="utf-8")
            n = c.apply_curated_aliases([keep, other], f)
        self.assertEqual((n, keep["aliases"], other["aliases"]), (1, ["IX"], []))


class UniqueAliases(unittest.TestCase):

    def test_shared_generic_and_own_name_are_dropped(self):
        a = {"id": "A1", "name": "JUDETUL ALBA", "aliases": ["Consiliul Judetean", "Consiliul Judetean Alba", "Judetul Alba"]}
        b = {"id": "A2", "name": "JUDETUL ARAD", "aliases": ["Consiliul Judetean", "Consiliul Judetean Arad"]}
        n = c.unique_aliases([a, b])
        self.assertEqual((a["aliases_unique"], b["aliases_unique"], n),
                         (["Consiliul Judetean Alba"], ["Consiliul Judetean Arad"], 2))


class UniqueAliasesShortForm(unittest.TestCase):

    def test_placeless_short_form_of_the_name_is_dropped(self):
        recs = [{"id": f"A{i}", "name": f"INSPECTORATUL DE JANDARMI JUDETEAN C{i}", "county": f"C{i}", "uat": "",
                 "aliases": []} for i in range(60)]
        recs[0]["aliases"] = ["Inspectoratul de Jandarmi", "Inspectoratul de Jandarmi Judetean C0 Nord"]
        c.unique_aliases(recs)
        self.assertEqual(recs[0]["aliases_unique"], ["Inspectoratul de Jandarmi Judetean C0 Nord"])

class PrefixTier(unittest.TestCase):
    ANAF = "AGENTIA NATIONALA A MEDICAMENTULUI SI A DISPOZITIVELOR MEDICALE DIN ROMANIA"

    def test_cut_off_ani_name_links_to_the_one_anaf_row(self):
        L = linker([row(1, self.ANAF)])
        tier, idx, score, cands = L.link("Valcea", "AGENTIA NATIONALA A MEDICAMENTULUI SI A DISPOZITIVELOR MEDIC",
                                         prefix=True)
        self.assertEqual((tier, L.anaf[idx[0]]["cif"]), ("prefix", "1"))
        self.assertNotEqual(L.link("Valcea", "AGENTIA NATIONALA A MEDICAMENTULUI SI A DISPOZITIVELOR MEDIC")[0],
                            "prefix")                              # only ANI asks for it

    def test_two_anaf_rows_with_a_mid_word_cut_are_ambiguous(self):
        L = linker([row(1, self.ANAF + " BUCURESTI"), row(2, self.ANAF + " FILIALA")])
        tier, idx, score, cands = L.link("Valcea", "AGENTIA NATIONALA A MEDICAMENTULUI SI A DISPOZITIVELOR MEDIC",
                                         prefix=True)
        self.assertEqual((tier, [x["cif"] for x in cands], {x["tier"] for x in cands}),
                         ("ambiguous", ["1", "2"], {"prefix"}))

    def test_generic_head_cut_on_a_word_boundary_does_not_link(self):
        # one row in this county, but the head continues into other names elsewhere: not a cut-off name
        L = linker([row(1, "Serviciul de Utilitati Publice Buftea"),
                    row(2, "Serviciul de Utilitati Publice Otopeni", county="Alba")])
        self.assertNotEqual(L.link("Valcea", "Serviciul de Utilitati Publice", prefix=True)[0], "prefix")

    def test_guards(self):
        L = linker([row(1, "Agentia Nationala Pentru Plati Unitare Centrala"),
                    row(2, "Scoala Gimnaziala Ion Creanga Satu Nou"), row(3, "Directia Generala Venituri Nr 12")])
        link = lambda n: L.link("Valcea", n, prefix=True)[0]
        self.assertNotEqual(link("Agentia Nationala"), "prefix")                       # fewer than 3 content tokens
        self.assertNotEqual(link("Scoala Gimnaziala Ion Creanga"), "prefix")           # local kind
        self.assertNotEqual(link("Directia Generala Venituri Nr 1"), "prefix")         # cut would split a number
        self.assertEqual(L.link("Alba", "Agentia Nationala Pentru Plati", prefix=True)[0], None)   # other county


class CuratedWebsites(unittest.TestCase):
    def rec(self, cif, url=None):
        return {"cif": cif, "website": url, "website_url": url}

    def test_fill_replace_same_and_provenance(self):
        recs = [self.rec("1"), self.rec("2", "https://old.ro"), self.rec("3", "https://same.ro"),
                self.rec("4", "https://keep.ro"), self.rec(None, "https://roepas-only.ro")]
        curated = {"1": "https://new.ro", "2": "https://fixed.ro", "3": "https://same.ro", "9": "https://x.ro"}
        stats, unknown = c.apply_curated_websites(recs, curated)
        self.assertEqual(dict(stats), {"filled": 1, "replaced": 1, "same": 1})
        self.assertEqual(unknown, ["9"])
        self.assertEqual([r["website_url"] for r in recs],
                         ["https://new.ro", "https://fixed.ro", "https://same.ro", "https://keep.ro",
                          "https://roepas-only.ro"])
        self.assertEqual([r.get("website_source") for r in recs],
                         ["curation", "curation", "curation", "roepas", "roepas"])

    def test_file_is_validated(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "websites.csv"
            self.assertEqual(c.load_curated_websites(path), {})            # no file, no curation
            path.write_text("cif,website,checked_at,evidence\n5,https://www.Ex.ro/,2026-10-26,title\n")
            root, c.ROOT = c.ROOT, Path(d)                                  # record_input wants a path under ROOT
            try:
                self.assertEqual(c.load_curated_websites(path), {"5": "https://www.ex.ro"})
                path.write_text("cif,website\n5,https://a.ro\n5,https://b.ro\n")
                with self.assertRaises(SystemExit):
                    c.load_curated_websites(path)
                path.write_text("cif,website\n6,not a site\n")
                with self.assertRaises(SystemExit):
                    c.load_curated_websites(path)
            finally:
                c.ROOT = root
                c.PROVENANCE.clear()


class CuratedTipizatul(unittest.TestCase):
    def test_applied_value_and_absorbed_id(self):
        recs = [{"id": "A1", "merged_ids": ["R7"]}, {"id": "A2"}, {"id": "A3"}]
        n = c.apply_curated_tipizatul(recs, [{"id": "A1", "institution": "Școala Ștefan"},
                                             {"id": "A2", "institution": "Alta"}])
        self.assertEqual(n, 2)
        self.assertEqual([r.get("tipizatul_name") for r in recs], ["Școala Ștefan", "Alta", None])
        c.apply_curated_tipizatul(recs, [{"id": "R7", "institution": "Prin id absorbit"}])
        self.assertEqual(recs[0]["tipizatul_name"], "Prin id absorbit")

    def test_stops_on_unknown_id_and_on_one_record_twice(self):
        recs = [{"id": "A1", "merged_ids": ["R7"]}]
        with self.assertRaises(SystemExit):
            c.apply_curated_tipizatul(recs, [{"id": "A9", "institution": "x"}])
        with self.assertRaises(SystemExit):
            c.apply_curated_tipizatul(recs, [{"id": "A1", "institution": "x"}, {"id": "R7", "institution": "y"}])

    def test_file_is_validated(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "tipizatul.csv"
            self.assertEqual(c.load_curated_tipizatul(path), [])           # no file, no links
            root, c.ROOT = c.ROOT, Path(d)                                  # record_input wants a path under ROOT
            try:
                path.write_text("id,institution,tier,checked_at\nA1,\"Ministerul X, Y\",exact,2026-11-06\n")
                self.assertEqual(c.load_curated_tipizatul(path)[0]["institution"], "Ministerul X, Y")
                path.write_text("id,institution\nA1,x\nA1,y\n")
                with self.assertRaises(SystemExit):
                    c.load_curated_tipizatul(path)
                path.write_text("id,institution\nA1,x\nA2,x\n")
                with self.assertRaises(SystemExit):
                    c.load_curated_tipizatul(path)
            finally:
                c.ROOT = root
                c.PROVENANCE.clear()


class Provenance(unittest.TestCase):
    def test_kibana_export_time(self):
        name = "Lens Visualization [2026-10-19T20_26_13.348+03_00] 3.csv"
        self.assertEqual(c.kibana_export_time(name), "2026-10-19T20:26:13.348+03:00")
        self.assertIsNone(c.kibana_export_time("other.csv"))


class PosturiTiers(unittest.TestCase):
    """Names from the posturi export (data/posturi/employers.csv), linked through the existing tiers."""

    def test_each_tier_links_a_posturi_name(self):
        L = linker([row(1, "COMUNA BOD", "Brasov", "Comuna Bod"),
                    row(2, "ORAS LIVADA", "Satu Mare", "Orasul Livada"),
                    row(3, "UNITATEA MILITARA 01470", "Vrancea", "Municipiul Focsani"),
                    row(4, "LICEUL DE MARINA CONSTANTA", "Constanta", "Municipiul Constanta")])
        cases = [("Brașov", "Comuna Bod", "exact", "1"), ("Satu Mare", "Orașul Livada", "canonical", "2"),
                 ("Vrancea", "U.M. 01470", "unit", "3"), ("Constanța", "Liceul de Marină", "tokens", "4")]
        for county, name, tier, cif in cases:
            got, idx, _, _ = L.link(county, name)
            self.assertEqual((got, L.anaf[idx[0]]["cif"]), (tier, cif), name)

    def test_weak_candidate_is_not_merged(self):
        common = [row(100 + k, f"SCOALA GIMNAZIALA COMUNA ZZ{k}", "Alba") for k in range(1500)]   # common words get a low IDF
        L = linker([row(5, "SCOALA GIMNAZIALA COMUNA DAROVA", "Timis", "Comuna Darova")] + common)
        tier, idx, score, cands = L.link("Timiș", "UAT DAROVA", "")
        self.assertEqual((tier, [x["cif"] for x in cands]), ("weak", ["5"]))
        self.assertNotIn(tier, c.TIER_RANK)
        self.assertEqual(c.candidate_fields(cands)[0], "5")

    def test_name_without_candidate_is_standalone(self):
        L = linker([row(1, "COMUNA BOD", "Brasov", "Comuna Bod")])
        name = "Societatea LIMANU VERDE SERVICII DE CURĂȚENIE S.R.L."
        self.assertEqual(L.link("Constanța", name), (None, [], 0.0, []))

    def test_row_without_county_does_not_link_by_name(self):
        L = linker([row(1, "COMUNA BOD", "Brasov", "Comuna Bod")])
        self.assertIsNone(L.link("", "COMUNA BOD")[0])


class PosturiNameRules(unittest.TestCase):
    """DATA-ORG-03: name noise of posturi employers and the equivalent words. Names are real, from the export."""

    def test_clean_strips_county_tail_and_uat_head(self):
        cases = [
            ("U.A.T. Comuna Matca, județul Galați", "Comuna Matca"),
            ("Spitalul Județean de Urgență Alexandria, judetul Teleorman", "Spitalul Județean de Urgență Alexandria"),
            ("Spitalul Clinic Județean de Urgență „Pius Brînzeu”, Timișoara, județul Timiș",
             "Spitalul Clinic Județean de Urgență „Pius Brînzeu”"),
            ("A.B.A. Buzău-Ialomiţa, nr. 308, jud. Prahova", "A.B.A. Buzău-Ialomiţa"),
            ("U.A.T Comuna Păltiniș, județul Botoșani", "Comuna Păltiniș"),
            ("UAT LUNCA, JUDETUL MURES", "LUNCA"),
            ("Academia Română Filiala Cluj-Napoca, județul Cluj", "Academia Română Filiala Cluj-Napoca"),
            ("Spitalul Clinic de Copii „Dr. Victor Gomoiu” București", "Spitalul Clinic de Copii „Dr. Victor Gomoiu” București"),
        ]
        for raw, clean in cases:
            self.assertEqual(c.posturi_clean(raw)[0], clean, raw)

    def test_bare_uat_locality_is_a_local_authority(self):
        self.assertEqual(c.posturi_link_name("UAT Vultureni"), "Comuna Vultureni")
        self.assertEqual(c.posturi_link_name("UAT Municipiul Blaj, județul Alba"), "Municipiul Blaj")
        self.assertEqual(c.posturi_link_name("Comuna Bod"), "Comuna Bod")      # no U.A.T.: unchanged

    def test_uat_row_links_to_the_commune_not_the_school(self):
        L = linker([row(1, "COMUNA VULTURENI", "Vaslui", "Comuna Vultureni"),
                    row(2, "SCOALA GIMNAZIALA VULTURENI", "Vaslui", "Comuna Vultureni"),
                    row(3, "COMUNA MATCA", "Galati", "Comuna Matca"),
                    row(4, "SCOALA GIMNAZIALA NR 1 MATCA", "Galati", "Comuna Matca")])
        for county, raw, cif in (("Vaslui", "UAT Vultureni", "1"), ("Galați", "U.A.T. Comuna Matca, județul Galați", "3")):
            tier, idx, _, _ = L.link(county, c.posturi_link_name(raw))
            self.assertEqual((tier, L.anaf[idx[0]]["cif"]), ("exact", cif), raw)

    def test_local_authority_never_takes_a_school_by_tokens(self):
        L = linker([row(2, "SCOALA GIMNAZIALA TERPEZITA", "Dolj", "Comuna Terpezita")])
        tier, idx, _, _ = L.link("Dolj", c.posturi_link_name("UAT Terpezița"))
        self.assertNotIn(tier, c.TIER_RANK)

    def test_equivalent_words_compare_equal(self):
        L = linker([row(1, "SPITAL MUNICIPAL BRAD", "Hunedoara"), row(2, "COMPLEXUL SPORTIV NATIONAL ARCUL DE TRIUMF", "Bucuresti"),
                    row(3, "SPITALUL CLINIC C.F. CLUJ NAPOCA", "Cluj"), row(4, "COLEGIUL NATIONAL UNIREA TG. MURES", "Mures"),
                    row(5, "SPITALUL DE COPII DOCTOR VICTOR GOMOIU", "Bucuresti")])
        cases = [("Hunedoara", "Spitalul Municipal Brad", "1"), ("București", "Complex Sportiv Național Arcul de Triumf", "2"),
                 ("Cluj", "SPITAL CLINIC CF CLUJ NAPOCA", "3"), ("Mureș", "Colegiul Național Unirea Târgu Mureș", "4"),
                 ("București", "Spitalul de Copii Dr. Victor Gomoiu", "5")]
        for county, name, cif in cases:
            tier, idx, _, _ = L.link(county, name)
            self.assertEqual((tier, L.anaf[idx[0]]["cif"]), ("exact", cif), name)

    def test_unified_word_keeps_the_weight_of_its_written_form(self):
        rows = [row(i, f"SPITALUL ZZ{i}", "Alba") for i in range(30)] + [row(99, "SPITAL ABC", "Alba")]
        L = linker(rows)
        written = L.tokens(c.prep("SPITALUL ABC", unify=False)[1])
        w = L.weights(L.tokens(c.prep("SPITALUL ABC")[1]), written)
        self.assertEqual(w["spital"], L.idf["spitalul"])      # not the IDF of "spital" (30 rows vs 1)

    def test_kindergarten_never_links_to_a_school_by_tokens(self):
        L = linker([row(1, "SCOALA GIMNAZIALA CONSTANTIN BRANCUSI TG-JIU", "Gorj", "Municipiul Targu Jiu"),
                    row(2, "GRADINITA CU PROGRAM PRELUNGIT CONSTANTIN BRANCUSI", "Gorj", "Municipiul Targu Jiu")])
        tier, idx, _, _ = L.link("Gorj", "GRADINITA CU PROGRAM PRELUNGIT CONSTANTIN BRANCUSI TG JIU")
        self.assertNotIn(tier, c.TIER_RANK)
        tier, idx, _, _ = L.link("Gorj", "SCOALA GIMNAZIALA CONSTANTIN BRANCUSI TARGU JIU")
        self.assertEqual((tier, L.anaf[idx[0]]["cif"]), ("exact", "1"))

    def test_kindergarten_still_links_to_a_kindergarten(self):
        L = linker([row(2, "GRADINITA CU PROGRAM PRELUNGIT CONSTANTIN BRANCUSI TG-JIU", "Gorj", "Municipiul Targu Jiu")])
        tier, idx, _, _ = L.link("Gorj", "GRADINITA CONSTANTIN BRANCUSI TARGU JIU")
        self.assertEqual((tier in c.TIER_RANK, L.anaf[idx[0]]["cif"]), (True, "2"))

    def test_curated_alias_is_one_more_exact_name(self):
        rows = [row(7, "AUTORITATEA PENTRU DIGITALIZAREA ROMANIEI", "Bucuresti", "Municipiul Bucuresti")]
        L = c.Linker(rows + linker([]).anaf, [("7", "ADR")])
        tier, idx, _, _ = L.link("București", "ADR")
        self.assertEqual((tier, L.anaf[idx[0]]["cif"]), ("exact", "7"))
        self.assertIsNone(L.link("Cluj", "ADR")[0])          # an alias holds in the county of its record
        self.assertIsNone(c.Linker(rows + linker([]).anaf).link("București", "ADR")[0])

    def test_former_name_alias_is_a_canonical_name_too(self):
        rows = [row(7, "COMUNA BARA", "Neamt", "Comuna Bara")]
        L = c.Linker(rows + linker([]).anaf, [("7", "COMUNA BIRA", "former_name")])
        tier, idx, _, _ = L.link("Neamț", "Primaria COMUNA BÎRA")
        self.assertEqual((tier, L.anaf[idx[0]]["cif"]), ("canonical", "7"))
        L = c.Linker(rows + linker([]).anaf, [("7", "COMUNA BIRA", "short_name")])
        self.assertNotEqual(L.link("Neamț", "Primaria COMUNA BÎRA")[0], "canonical")

    def test_curated_alias_is_found_anywhere(self):
        rows = [row(7, "AUTORITATEA PENTRU DIGITALIZAREA ROMANIEI", "Bucuresti", "Municipiul Bucuresti")]
        L = c.Linker(rows + linker([]).anaf, [("7", "ADR")])
        self.assertEqual(L.anaf[L.anywhere("ADR")]["cif"], "7")
        self.assertIsNone(c.Linker(rows + linker([]).anaf).anywhere("ADR"))

    def test_fallbacks_for_a_name_in_the_wrong_county(self):
        rows = [row(7, "AUTORITATEA PENTRU DIGITALIZAREA ROMANIEI", "Bucuresti", "Municipiul Bucuresti"),
                row(8, "Administratia Bazinala de Apa Buzau-Ialomita", "Buzau", "Municipiul Buzau"),
                row(9, "Scoala Gimnaziala Ion Creanga", "Buzau", "Municipiul Buzau")]
        L = c.Linker(rows + linker([]).anaf, [("8", "ABA Buzau-Ialomita")])
        self.assertEqual(c.link_fallbacks(L, "Autoritatea pentru Digitalizarea Romaniei")[0], "national")
        t = c.link_fallbacks(L, "ABA Buzau-Ialomita")
        self.assertEqual((t[0], L.anaf[t[1][0]]["cif"]), ("elsewhere", "8"))
        self.assertIsNone(c.link_fallbacks(L, "Scoala Gimnaziala Ion Creanga"))      # local kind: no fallback

    def test_equiv_is_shared_by_prep(self):
        self.assertEqual(c.prep("Primaria Orasul Tg. Frumos"), c.prep("Orasul Targu Frumos"))
        self.assertEqual(c.equiv("spitalul dr x"), "spital doctor x")


class PosturiRecords(unittest.TestCase):
    def prow(self, slug, name, county="Teleorman", locality="", postings=1):
        return (None, [], 0.0, {"slug": slug, "name": name, "county": county, "locality": locality,
                                "postings": postings}, [])

    def test_slugs_of_one_body_make_one_record(self):
        rows = [self.prow("dgaspc-teleorman", "Directia Generala de Asistenta Sociala si Protectia Copilului Teleorman",
                          postings=2),
                self.prow("dgaspc-teleorman-3", "Direcția Generală de Asistență Socială și Protecția Copilului Teleorman",
                          locality="Roșiorii de Vede", postings=5)]
        (tier, idx, score, r, cands), = c.posturi_standalone(rows)
        self.assertEqual((r["slugs"], r["postings"], r["id_slug"], r["locality"]),
                         (["dgaspc-teleorman-3", "dgaspc-teleorman"], 7, "dgaspc-teleorman", "Roșiorii de Vede"))

    def test_local_kinds_with_different_localities_stay_apart(self):
        rows = [self.prow("a", "Școala Gimnazială", "Cluj", "Turda"), self.prow("b", "Școala Gimnazială", "Cluj", "Dej")]
        self.assertEqual(len(c.posturi_standalone(rows)), 2)

    def test_other_county_stays_apart(self):
        rows = [self.prow("a", "Spitalul Municipal", "Cluj"), self.prow("b", "Spitalul Municipal", "Dolj")]
        self.assertEqual(len(c.posturi_standalone(rows)), 2)

    def test_local_kind_without_locality_joins_the_one_with_a_locality(self):
        rows = [self.prow("caminul-x", "Caminul pentru Persoane Varstnice X", "Galati"),
                self.prow("caminul-x-2", "Căminul pentru Persoane Vârstnice X", "Galati", "Galați", 2)]
        (_, _, _, r, _), = c.posturi_standalone(rows)
        self.assertEqual(r["id_slug"], "caminul-x")

    def test_posturi_record_merges_by_name_and_keeps_slugs(self):
        recs = [source_rec("G5", "Spitalul General CF Simeria", "Hunedoara"),
                {**source_rec("Pspitalul-general-cf-simeria", "SPITALUL GENERAL CF SIMERIA", "Hunedoara",
                              sources=["posturi"]), "posturi_slugs": ["spitalul-general-cf-simeria"],
                 "posturi_postings": 4}]
        c.merge_same_name(recs)
        self.assertEqual([r["id"] for r in recs], ["G5"])
        r = recs[0]
        self.assertEqual((r["sources"], r["posturi_slugs"], r["posturi_postings"], r["merged_ids"]),
                         (["registrul", "posturi"], ["spitalul-general-cf-simeria"], 4,
                          ["Pspitalul-general-cf-simeria"]))

    def test_review_queue_lists_standalone_records_by_postings(self):
        import tempfile
        mk = lambda i, n, p, dup=None: {**source_rec(i, n, sources=["posturi"]), "posturi_postings": p,
                                         "possible_duplicate_of": dup}
        recs = [mk("Pa", "Alfa", 2), mk("Pb", "Beta", 9, "7"), source_rec("G1", "Gama"), mk("Pc", "Delta", 9)]
        with tempfile.TemporaryDirectory() as d:
            out = c.write_posturi_review(Path(d) / "r.csv", recs, {"7": {"name": "BETA ANAF"}})
        self.assertEqual([r["id"] for r in out], ["Pb", "Pc", "Pa"])
        self.assertEqual((out[0]["candidate_name"], out[1]["candidate_name"]), ("BETA ANAF", None))

    def test_loader_skips_a_missing_file_and_rejects_a_duplicate_slug(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(c.load_posturi(Path(d) / "none.csv"), [])
            f = Path(d) / "e.csv"
            f.write_text("slug,name,county,locality,postings,first_seen,last_seen\n"
                         "a,Alfa,Cluj,,1,,\na,Alfa,Cluj,,1,,\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                c.load_posturi(f)


class BuildHash(unittest.TestCase):
    """build_hash(root): SHA-256 of scripts/consolidate.py and curation/*.csv. Uses a temporary folder."""

    def make_root(self, d, files):
        for rel, text in files.items():
            f = Path(d) / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text, encoding="utf-8")
        return Path(d)

    BASE = {"scripts/consolidate.py": "code\n", "curation/a.csv": "id\n1\n", "curation/b.csv": "id\n2\n"}

    def test_build_hash_changes_with_input(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            root = self.make_root(d, self.BASE)
            base = c.build_hash(root)
            (root / "curation/b.csv").write_text("id\n3\n", encoding="utf-8")
            curated = c.build_hash(root)
            (root / "curation/b.csv").write_text("id\n2\n", encoding="utf-8")
            self.assertEqual(c.build_hash(root), base)                  # restored content: same hash
            (root / "scripts/consolidate.py").write_text("code2\n", encoding="utf-8")
            script = c.build_hash(root)
            self.make_root(d, {"curation/c.csv": "id\n"})                # a new curated file
            added = c.build_hash(root)
        self.assertEqual(len({base, curated, script, added}), 4)

    def test_build_hash_is_stable(self):
        import os
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            r1 = self.make_root(d1, self.BASE)
            r2 = self.make_root(d2, dict(reversed(list(self.BASE.items()))))     # other creation order
            self.assertEqual(c.build_hash(r1), c.build_hash(r2))
            code = "import sys; sys.path.insert(0, sys.argv[1]); import consolidate as c; print(c.build_hash(sys.argv[2]))"
            scripts = str(Path(c.__file__).resolve().parent)
            seen = {subprocess.run([sys.executable, "-c", code, scripts, str(r1)], capture_output=True, text=True,
                                   check=True, env={**os.environ, "PYTHONHASHSEED": seed}).stdout.strip()
                    for seed in ("1", "2")}
            self.assertEqual(seen, {c.build_hash(r1)})


class SourcesBlock(unittest.TestCase):
    """metadata.json `sources`: one entry per source; copy_date comes from the build inputs where they carry a date."""

    def test_copy_date_from_inputs(self):
        saved = list(c.PROVENANCE)
        try:
            c.PROVENANCE[:] = [{"source": "mf", "snapshot": "2026-06-11"},
                               {"source": "declaratii", "exported_at": "2026-10-19T20:26:13.348+03:00"},
                               {"source": "declaratii", "exported_at": "2026-10-18T10:00:00.000+03:00"},
                               {"source": "posturi", "modified_at": "2026-11-23T09:53:55+00:00"}]
            got = {s["id"]: s for s in c.sources_block()}
        finally:
            c.PROVENANCE[:] = saved
        self.assertEqual(got["mf"]["copy_date"], "2026-06-11")
        self.assertEqual(got["mf"]["version"], "actualizat iulie 2026")
        self.assertEqual(got["ani"]["copy_date"], "2026-10-19")
        self.assertEqual(got["posturi"]["copy_date"], "2026-11-23")
        fixed = next(x["copy_date"] for x in c.SOURCES if x["id"] == "anaf")
        self.assertEqual(got["anaf"]["copy_date"], fixed)               # no date in the input: the fixed value stays
        self.assertEqual(len(got), len(c.SOURCES))
        self.assertIn("CC BY 4.0", got["maps"]["licence"])               # both map texts named
        self.assertIn("CC BY-SA 4.0", got["maps"]["licence"])


class SummaryBlock(unittest.TestCase):
    """summary.json for gov2.ro: counts from the compact explorer data; category URL is the explorer's hash filter."""

    def test_counts_and_urls(self):
        meta = {"categories": ["Educație", "Altele"], "counties": ["Bucuresti", "Cluj"],
                "dataset": {"generated_at": "2026-12-06T02:46:52+02:00"}, "sources": [{"id": "anaf", "name": "ANAF", "copy_date": "2026-11-01"}]}
        rows = [{"c": 1, "s": 1, "k": 0}, {"c": 0, "s": 17, "k": 1}, {"c": 0, "s": 16}, {"c": 0, "s": 16, "k": 1, "st": 1}]
        got = c.summary_block(meta, rows)
        self.assertEqual((got["total"], got["linked_posturi"], got["generated_at"]), (3, 2, "2026-12-06T00:46:52Z"))
        self.assertEqual([(x["label"], x["n"]) for x in got["categories"]], [("Educație", 2), ("Altele", 1)])
        self.assertEqual(got["categories"][0]["url"], "https://org.gov2.ro/#cat=Educa%C8%9Bie")
        self.assertEqual([(x["key"], x["n"]) for x in got["counties"]], [("B", 1), ("CJ", 1)])
        self.assertEqual(got["sources"], [{"key": "anaf", "label": "ANAF", "copy_date": "2026-11-01"}])


if __name__ == "__main__":
    unittest.main()
