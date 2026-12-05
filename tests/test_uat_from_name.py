"""A UAT for records without `uat`: the rules d2, d1-fix and b-fix of scripts/consolidate.py.

Run from the repo root:  python3 -m unittest discover -s tests
The tests use a small index built in the test (real SIRUTA codes); they need no input file.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import consolidate as c  # noqa: E402

ROWS = [("54975", "MUNICIPIUL CLUJ-NAPOCA", "127", "1"), ("55277", "MIHAI VITEAZU", "127", "3"),
        ("55259", "MUNICIPIUL TURDA", "127", "4"), ("56425", "CĂLĂRAŞI", "127", "3"),
        ("100521", "MUNICIPIUL GIURGIU", "104", "1"), ("101984", "CLEJANI", "104", "3"),
        ("167794", "ORAŞ BĂILE OLĂNEŞTI", "165", "2"), ("179132", "MUNICIPIUL BUCUREŞTI", "403", "9")]
JUDETE = [("CJ", "Cluj", "Cluj", "127"), ("GR", "Giurgiu", "Giurgiu", "104"), ("VL", "Vâlcea", "Valcea", "165"),
          ("B", "București", "Bucuresti", "403")]
INDEX = c.build_siruta_index(
    [{"SIRUTA": s, "DENLOC": d, "SIRSUP": p, "TIP": t, "NIV": "2"} for s, d, p, t in ROWS],
    [{"cod": a, "nume": b, "nume_ascii": n, "siruta": s} for a, b, n, s in JUDETE], [])


def rec(rid, name, county, category="Educație", cif=""):
    return {"id": rid, "name": name, "county": county, "uat": "", "siruta": "", "category": category, "cif": cif, "cif_tva": ""}


class UatFromNameTest(unittest.TestCase):
    def run_one(self, r, mf=(), others=()):
        recs = list(others) + [r]
        stats, review = c.apply_uat_from_name(recs, INDEX, list(mf))
        return r, stats, review

    def test_d2_marker(self):
        r, st, _ = self.run_one(rec("G1", "Primaria Comunei Clejani", "Giurgiu", "Administrație locală"))
        self.assertEqual((r["siruta"], r["uat"], r["uat_source"]), ("101984", "Comuna Clejani", "name"))

    def test_d1_kind_tail(self):
        r, *_ = self.run_one(rec("G2", "Scoala Gimnaziala Nr 3 Turda", "Cluj"))
        self.assertEqual((r["siruta"], r["uat_source"]), ("55259", "name"))

    def test_d1_person_name_trap(self):
        r, *_ = self.run_one(rec("G3", "Scoala Gimnaziala Mihai Viteazu", "Cluj"))
        self.assertEqual((r["siruta"], r["uat"]), ("", ""))

    def test_d1_county_tail_gives_commune(self):
        r, *_ = self.run_one(rec("G4", "Scoala cu clasele I-IV Neajlov Comuna Clejani Judetul Giurgiu", "Giurgiu"))
        self.assertEqual(r["siruta"], "101984")                       # not the seat, 100521
        r, *_ = self.run_one(rec("G5", "Scoala cu clasele I-VIII Poieni Jud. Giurgiu", "Giurgiu"))
        self.assertEqual(r["siruta"], "")                             # no place left after the county part

    def test_b_mf(self):
        mf = [{"cui": "123", "locality": "Turda", "county": "Cluj"}]
        r, st, _ = self.run_one(rec("S1", "Centrul de ingrijire", "Cluj", "Asistență socială și muncă", "123"), mf)
        self.assertEqual((r["siruta"], r["uat_source"]), ("55259", "mf"))
        r, *_ = self.run_one(rec("S2", "Societate", "Cluj", "Companii de stat", "123"), mf)      # category not allowed
        self.assertEqual(r["siruta"], "")

    def test_label_from_records_with_the_code(self):
        known = [dict(rec("A1", "x", "Cluj"), uat="Municipiul Turda", siruta="55259"),
                 dict(rec("A2", "x", "Cluj"), uat="Orasul Turda", siruta="55259"),
                 dict(rec("A3", "x", "Cluj"), uat="Orasul Turda", siruta="55259")]
        r, *_ = self.run_one(rec("G6", "Liceul Teoretic Turda", "Cluj"), others=known)
        self.assertEqual(r["uat"], "Orasul Turda")

    def test_label_fallback(self):
        self.assertEqual(c.uat_fallback_label("101984", INDEX), "Comuna Clejani")
        self.assertEqual(c.uat_fallback_label("167794", INDEX), "Orasul Baile Olanesti")
        self.assertEqual(c.uat_fallback_label("55259", INDEX), "Municipiul Turda")

    def test_bucuresti_and_no_county(self):
        r, *_ = self.run_one(rec("G7", "Primaria Municipiului Bucuresti", "Bucuresti"))
        self.assertEqual(r["siruta"], "")
        r, *_ = self.run_one(rec("G8", "Primaria Comunei Clejani", ""))
        self.assertEqual(r["siruta"], "")

    def test_methods_disagree(self):
        mf = [{"cui": "9", "locality": "Turda", "county": "Cluj"}]
        r, st, review = self.run_one(rec("S3", "Scoala Gimnaziala Calarasi", "Cluj", "Educație", "9"), mf)
        self.assertEqual((r["siruta"], r["uat"]), ("", ""))
        self.assertEqual((st["disagree"], review[0]["reason"], review[0]["candidates"]),
                         (1, "methods disagree", "b 55259 | d1 56425"))

    def test_uat_unchanged(self):
        r = dict(rec("G9", "Scoala Gimnaziala Turda", "Cluj"), uat="Comuna X")
        _, st, _ = self.run_one(r)
        self.assertEqual((r["uat"], r["siruta"], st["combined"]), ("Comuna X", "", 0))


if __name__ == "__main__":
    unittest.main()
