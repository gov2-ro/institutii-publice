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


if __name__ == "__main__":
    unittest.main()
