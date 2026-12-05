"""Fixtures for the SIRUTA column: the rule copy in scripts/consolidate.py (from ciulei place_match.py).

Run from the repo root:  python3 -m unittest discover -s tests
The tests use tests/fixtures/siruta/ (real codes, 18 rows); they need no input file, no network and no openpyxl.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import consolidate as c  # noqa: E402

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "siruta"


def code(uat, county):
    status, siruta, level, cands, reason = c.siruta_match(uat, county, INDEX)
    return siruta, reason


class SirutaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global INDEX
        INDEX = c.load_siruta_index(FIXTURE)

    def test_matches(self):
        cases = [("Municipiul Cluj-Napoca", "Cluj", "54975"), ("Municipiul Targu Mures", "Mures", "114319"),
                 ("Comuna Slatina", "Suceava", "150258"), ("Municipiul Slatina", "Olt", "125347"),
                 ("Orasul Stefanesti", "Arges", "13392"),
                 ("Comuna Stefanesti", "Arges", "13392"),          # a type word is not a filter
                 ("Stefanesti", "Valcea", "173748"),
                 ("Sectorul 3 al Municipiului Bucuresti", "Bucuresti", "179169"),
                 ("Bucuresti", "Bucuresti", "179132"), ("București", "București", "179132"),   # never 403
                 ("Comuna Racsa", "Satu Mare", "180091"), ("Comuna Ciugud", "Alba", "1071"),  # never the village
                 ("Brazii", "Arad", "10239"), ("Brazii", "Ialomita", "101243"),            # alias, county decides
                 ("Orasul Abrud", "Alba", "1151")]
        for uat, county, want in cases:
            with self.subTest(uat=uat, county=county):
                got = code(uat, county)[0]
                self.assertEqual(got, want)

    def test_sector_level(self):
        self.assertEqual(c.siruta_match("Sectorul 1 al Municipiului Bucuresti", "Bucuresti", INDEX)[2], "sector")
        self.assertEqual(c.siruta_match("Bucuresti", "Bucuresti", INDEX)[2], "uat")

    def test_no_code(self):
        self.assertEqual(code("Comuna Bucureasa", "Gorj"), ("", "unmatched"))      # SIRUTA 80178 is a village
        self.assertEqual(code("Comuna Abrud", "Albaa"), ("", "county unknown"))
        self.assertEqual(code("Municipiul Tirgu Mures", "Mures"), ("", "unmatched"))   # from the review file: old spelling
        self.assertEqual(code("Comuna Pirscoveni", "Olt"), ("", "unmatched"))
        self.assertEqual(code("Comuna Sfantul Gheorghe", "Ialomita"), ("", "unmatched"))
        self.assertEqual(code("Brazii", "Cluj"), ("", "unmatched"))       # an alias matches inside its own county only

    def test_apply(self):
        recs = [{"county": "Cluj", "uat": "Municipiul Cluj-Napoca"}, {"county": "Cluj", "uat": ""},
                {"county": "Mures", "uat": "Municipiul Tirgu Mures"}, {"county": "Mures", "uat": "Municipiul Tirgu Mures"}]
        stats, review = c.apply_siruta(recs, INDEX)
        self.assertEqual([r["siruta"] for r in recs], ["54975", "", "", ""])
        self.assertEqual((stats["with_uat"], stats["level_uat"], stats["no_code_unmatched"]), (3, 1, 2))
        self.assertEqual(review, [{"county": "Mures", "uat": "Municipiul Tirgu Mures", "records": 2,
                                   "reason": "unmatched", "candidates": ""}])

    def test_ambiguous_gives_no_code(self):
        index = c.build_siruta_index(
            [{"SIRUTA": "1", "DENLOC": "ALFA", "SIRSUP": "10", "TIP": "3", "NIV": "2"},
             {"SIRUTA": "2", "DENLOC": "ORAŞ ALFA", "SIRSUP": "10", "TIP": "2", "NIV": "2"}],
            [{"cod": "XX", "nume": "Xx", "nume_ascii": "Xx", "siruta": "10"}], [])
        self.assertEqual(c.siruta_match("Alfa", "Xx", index), ("unmatched", "", "", ["1", "2"], "ambiguous"))

    def test_missing_files(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(c.load_siruta_index(Path(d)))
        recs = [{"county": "Cluj", "uat": "Municipiul Cluj-Napoca"}]
        c.apply_siruta(recs, None)
        self.assertEqual(recs[0]["siruta"], "")



class CuratedSirutaTest(unittest.TestCase):
    def setUp(self):
        self.index = c.load_siruta_index(FIXTURE)
        self.recs = [{"id": "A4267117", "county": "Bucuresti", "uat": "Sectorul 3 al Municipiului Bucuresti"}]
        c.apply_siruta(self.recs, self.index)

    def write(self, text):
        d = tempfile.mkdtemp()
        p = Path(d) / "siruta.csv"
        p.write_text("id,siruta,checked_at,evidence\n" + text, encoding="utf-8")
        return p

    def test_override(self):
        self.assertEqual(self.recs[0]["siruta"], "179169")
        n = c.apply_curated_siruta(self.recs, self.index, self.write("A4267117,179132,2026-12-03,x\n"))
        self.assertEqual((n, self.recs[0]["siruta"]), (1, "179132"))

    def test_errors(self):
        for text in ("X1,179132,,\n", "A4267117,403,,\n", "A4267117,80178,,\n",
                     "A4267117,179132,,\nA4267117,179132,,\n"):
            with self.assertRaises(SystemExit):
                c.apply_curated_siruta(self.recs, self.index, self.write(text))


class ExplorerSirutaKeyTest(unittest.TestCase):
    def test_sr_key(self):
        import json
        base = {"category": "Altele", "family": None, "address": None, "cif_tva": None, "county": "Cluj", "uat": "x",
                "cif": "1", "name": "n", "sources": ["anaf"], "parents": [], "possible_duplicate_of": "", "link": {}}
        recs = [{**base, "id": "A1", "siruta": "54975"}, {**base, "id": "A2", "siruta": ""}, {**base, "id": "A3"}]
        tmp = Path(tempfile.mkdtemp())
        c.write_explorer_data(tmp, recs)
        rows = {r["i"]: r for r in json.loads((tmp / "rows.json").read_text(encoding="utf-8"))}
        self.assertEqual(rows["A1"]["sr"], 54975)
        self.assertNotIn("sr", rows["A2"])
        self.assertNotIn("sr", rows["A3"])


class EconomicUnitFamilyTest(unittest.TestCase):
    def test_subunit_has_no_local_family(self):
        recs = [{"id": "A1", "name": "COMUNA LIVEZILE", "category": c.LOCAL, "county": "Alba", "uat": "Comuna Livezile"},
                {"id": "S2", "name": "Comuna Livezile-Activitate economica", "category": c.LOCAL, "county": "Alba",
                 "uat": "Comuna Livezile"},
                {"id": "D3", "name": "PRIMARIA MUNICIPIULUI ROMAN ACTIVITATE ECONOMICA", "category": c.LOCAL,
                 "county": "Neamt", "uat": "Municipiul Roman"}]
        c.assign_families(recs)
        self.assertEqual(recs[0]["family"], "Comună")
        self.assertNotIn(recs[1]["family"], {"Comună", "Primărie"})
        self.assertNotIn(recs[2]["family"], {"Municipiu", "Primărie"})

if __name__ == "__main__":
    unittest.main()
