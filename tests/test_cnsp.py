"""Tests for the CNSP link step of scripts/consolidate.py (link_cnsp, link_cnsp_rows). Tiny synthetic ANAF lists."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_consolidate import row, linker  # noqa: E402
import consolidate as c  # noqa: E402


def cn(id, name, parent="", placeholder="False"):
    return {"id": str(id), "name": name, "parent_name": parent, "is_placeholder": placeholder}


L = linker([
    row(1, "Agentia Nationala de Administrare Fiscala", county="Bucuresti"),
    row(2, "Agentia pentru Protectia Mediului Alba", county="Alba"),
    row(3, "Agentia pentru Protectia Mediului Ilfov", county="Ilfov"),
    row(4, "Garda Forestiera Oradea", county="Bihor"),
    row(5, "Universitatea Zorilor", county="Bucuresti"),
    row(6, "Garda Nationala de Mediu", county="Bucuresti"),
    row(7, "Garda Nationala de Mediu", county="Bucuresti"),
])


class Cnsp(unittest.TestCase):
    def test_prefix_is_removed(self):
        self.assertEqual(c.cnsp_link_name("MF-Agentia Nationala de Administrare Fiscala"),
                         "Agentia Nationala de Administrare Fiscala")
        self.assertEqual(c.cnsp_link_name("Poliția Română - Direcția Rutieră"), "Poliția Română - Direcția Rutieră")

    def test_prefixed_name_links(self):
        tier, idx, _, _ = c.link_cnsp(L, "MF-Agentia Nationala de Administrare Fiscala", "")
        self.assertEqual((tier, L.anaf[idx[0]]["cif"]), ("exact", "1"))

    def test_county_in_the_name(self):
        tier, idx, _, _ = c.link_cnsp(L, "Agentia pentru Protectia Mediului Alba", "Ministerul Mediului")
        self.assertEqual((tier, L.anaf[idx[0]]["cif"]), ("exact", "2"))

    def test_county_branch_has_no_fallback(self):
        # Alba has no such row; the row of Ilfov must not take it (the fallback "elsewhere" is for names with no county)
        self.assertIsNone(c.link_cnsp(L, "Garda Forestiera Alba", "")[0])

    def test_name_without_county_falls_back_to_the_one_row_elsewhere(self):
        tier, idx, _, _ = c.link_cnsp(L, "Garda Forestiera Oradea", "")
        self.assertEqual((tier, L.anaf[idx[0]]["cif"]), ("elsewhere", "4"))

    def test_county_of_the_parent(self):
        tier, idx, _, _ = c.link_cnsp(L, "Agentia pentru Protectia Mediului", "Prefectura Ilfov")
        self.assertIn(tier, (None, "weak", "tokens", "ambiguous"))      # the county is Ilfov, not Bucuresti
        self.assertNotEqual(tier, "exact")

    def test_tokens_in_default_county_is_not_accepted(self):
        L2 = linker([row(30, "Clubul Sportiv Municipal Bucuresti", county="Bucuresti")])
        tier, idx, _, cands = c.link_cnsp(L2, "Clubul Sportiv Municipal Bistrita", "")
        self.assertEqual(tier, "tokens in default county")
        links, review = c.link_cnsp_rows(L2, [cn(40, "Clubul Sportiv Municipal Bistrita")])
        self.assertEqual((dict(links), [(r["id"], why, cd[0]["cif"]) for r, why, cd in review]),
                         ({}, [("40", "tokens in default county", "30")]))

    def test_last_pass_links_by_name_or_alias_of_one_record(self):
        recs = [{"id": "R1", "name": "Registrul Auto Roman", "county": "Bucuresti", "aliases": []},
                {"id": "G2", "name": "Altceva", "county": "Bucuresti", "aliases": ["Inspectoratul Test"]},
                {"id": "G3", "name": "Dublu", "county": "Alba", "aliases": []},
                {"id": "G4", "name": "Dublu", "county": "Ilfov", "aliases": []},
                {"id": "G5", "name": "Agentia Mediu Alba", "county": "Alba", "aliases": []},
                {"id": "G6", "name": "Agentia Mediu Alba", "county": "Ilfov", "aliases": []}]
        review = [(cn(1, "MF-Registrul Auto Roman"), "no candidate", []), (cn(2, "Inspectoratul Test"), "weak candidate", []),
                  (cn(3, "Dublu"), "no candidate", []), (cn(4, "Agentia Mediu Alba"), "no candidate", []),
                  (cn(5, "Registrul Auto Roman"), "tie", []), (cn(6, "Nimic"), "no candidate", [])]
        kinds = c.link_cnsp_records(L, review, recs)
        self.assertEqual(dict(kinds), {"R": 1, "G": 2})
        self.assertEqual([(r["id"], r["cnsp_ids"], r["link_cnsp"]) for r in recs if r.get("cnsp_ids")],
                         [("R1", ["1"], "record"), ("G2", ["2"], "record"), ("G5", ["4"], "record")])
        self.assertEqual(sorted(r["id"] for r, _, _ in review), ["3", "5", "6"])

    def test_last_pass_prefers_a_record_name_to_an_alias(self):
        recs = [{"id": "A1", "name": "Casa Studentilor", "county": "Arges", "aliases": ["Casa Studentilor Timisoara"]},
                {"id": "A2", "name": "Casa Studentilor Timisoara", "county": "Timis", "aliases": []}]
        review = [(cn(1, "Casa Studentilor Timisoara"), "tokens in default county", [])]
        c.link_cnsp_records(L, review, recs)
        self.assertEqual([(r["id"], r.get("cnsp_ids")) for r in recs], [("A1", None), ("A2", ["1"])])

    def test_last_pass_ignores_a_bare_name_of_a_source_record_with_no_county(self):
        recs = [{"id": "A1", "name": "M.A.I. Casa de Pensii", "county": "Bucuresti", "aliases": ["Casa de Pensii"]},
                {"id": "D2", "name": "Casa de Pensii", "county": "Gorj", "aliases": []}]
        review = [(cn(1, "Casa de Pensii"), "tokens in default county", [])]
        c.link_cnsp_records(L, review, recs)
        self.assertEqual(([r.get("cnsp_ids") for r in recs], len(review)), ([None, None], 1))

    def test_last_pass_takes_the_one_record_with_a_cif(self):
        recs = [{"id": "A7", "name": "Laborator Vin Valea", "county": "Prahova", "cif": "7", "aliases": ["Laborator Vin"],
                 "parents": [{"cif": "1", "name": "Ministerul Agriculturii"}]},
                {"id": "D8", "name": "Laborator Vin", "county": "Dolj", "aliases": []}]
        review = [(cn(1, "Laborator Vin", parent="Ministerul Agriculturii"), "no candidate", [])]
        c.link_cnsp_records(L, review, recs)
        self.assertEqual(([r.get("cnsp_ids") for r in recs], review), ([["1"], None], []))

    def test_last_pass_keeps_a_tie_when_the_parent_differs(self):
        recs = [{"id": "A9", "name": "MAI Casa de Pensii", "county": "Bucuresti", "cif": "9", "aliases": ["Casa de Pensii"],
                 "parents": [{"cif": "2", "name": "Ministerul Afacerilor Interne"}]},
                {"id": "D3", "name": "Casa de Pensii", "county": "Gorj", "aliases": []}]
        review = [(cn(1, "Casa de Pensii", parent="Ministerul Apararii Nationale"), "no candidate", [])]
        c.link_cnsp_records(L, review, recs)
        self.assertEqual([r.get("cnsp_ids") for r in recs], [None, None])
        self.assertEqual([(why, [x["cif"] for x in cd]) for _, why, cd in review], [("tie in last pass", ["9", "D3"])])

    def test_tie_is_not_linked(self):
        links, review = c.link_cnsp_rows(L, [cn(10, "Garda Nationala de Mediu")])
        self.assertEqual((dict(links), [(r["id"], why) for r, why, _ in review]), ({}, [("10", "tie")]))

    def test_placeholder_is_skipped(self):
        links, review = c.link_cnsp_rows(L, [cn(11, "Universitatea Zorilor", placeholder="True")])
        self.assertEqual((dict(links), [(r["id"], why) for r, why, _ in review]), ({}, [("11", "placeholder")]))

    def test_each_id_is_in_one_place(self):
        rows = [cn(20, "Universitatea Zorilor"), cn(21, "MF-Universitatea Zorilor"), cn(22, "Nu exista nicaieri"),
                cn(23, "Garda Nationala de Mediu")]
        links, review = c.link_cnsp_rows(L, rows)
        linked = [r["id"] for v in links.values() for _, r in v]
        unlinked = [r["id"] for r, _, _ in review]
        self.assertEqual(sorted(linked + unlinked), ["20", "21", "22", "23"])
        self.assertEqual(len(set(linked) & set(unlinked)), 0)
        self.assertEqual(len(links), 1)                         # ids 20 and 21 share one record
        self.assertEqual(sorted(r["id"] for r in next(iter(links.values())) and [r for _, r in next(iter(links.values()))]),
                         ["20", "21"])


if __name__ == "__main__":
    unittest.main()


class CnspAliases(unittest.TestCase):
    def test_new_name_becomes_alias_without_prefix(self):
        rec = {"name": "MINISTERUL FINANTELOR", "aliases": ["MF"]}
        c.add_cnsp_aliases(rec, ["MF-Agentia Nationala de Administrare Fiscala", "Ministerul Finantelor"])
        self.assertEqual(rec["aliases"], ["Agentia Nationala de Administrare Fiscala", "MF"])

    def test_same_name_adds_nothing(self):
        rec = {"name": "Ministerul Culturii"}
        c.add_cnsp_aliases(rec, ["MINISTERUL CULTURII"])
        self.assertNotIn("aliases", rec)
