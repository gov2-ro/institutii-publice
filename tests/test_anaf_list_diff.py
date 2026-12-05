"""Tests for scripts/anaf_list_diff.py: the list diff, the rename rule and the drop proposal. Inline data, no xlrd."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import anaf_list_diff as d  # noqa: E402


def row(name, county="Alba", **kw):
    return {"county": county, "name": name, "uat": "X", "address": "a", "cif_tva": None, "parent_cifs": [], **kw}


OLD = {"1": row("SCOALA GIMNAZIALA RAU SADULUI"), "2": row("Scoala  Veche"), "3": row("GONE"), "4": row("LICEUL X"),
       "5": row("ALPHA"), "6": row("BETA")}
NEW = {"1": row("SCOALA PRIMARA RAU SADULUI"), "2": row("SCOALA VECHE"), "4": row("LICEUL Y"), "5": row("GAMMA"),
       "6": row("DELTA"), "7": row("BETA"), "9": row("NEW")}


class Diff(unittest.TestCase):
    def test_counts(self):
        r = d.diff_lists(OLD, NEW)
        self.assertEqual((r["added"], r["dropped"]), (["7", "9"], ["3"]))
        self.assertEqual([x[0] for x in r["renamed"]], ["1", "2", "4", "5", "6"])

    def test_other_field(self):
        new = {**NEW, "1": row("SCOALA PRIMARA RAU SADULUI", address="b")}
        self.assertEqual(d.diff_lists(OLD, new)["changed"], {"address": ["1"]})

    def test_date_from_file_name(self):
        self.assertEqual(d.list_date("x/lista_ep_portal_01112026.xls"), "01.11.2026")


class Rename(unittest.TestCase):
    def rows(self, existing=()):
        r = d.diff_lists(OLD, NEW)
        return d.rename_rows(r["renamed"], NEW, OLD, "01.10.2026", "01.11.2026", existing)

    def test_rows_and_skips(self):
        rows, skipped = self.rows()
        self.assertEqual([r["institution_id"] for r in rows], ["A1", "A4", "A5"])
        self.assertEqual({s[0]: s[3] for s in skipped}, {"2": "same folded name",
                                                          "6": "another record of the county has the old name"})
        self.assertEqual(rows[0]["kind"], "former_name")
        self.assertIn("'SCOALA PRIMARA RAU SADULUI'", rows[0]["basis"])
        self.assertEqual(rows[0]["alias"], "SCOALA GIMNAZIALA RAU SADULUI")

    def test_row_in_file_is_skipped(self):
        rows, skipped = self.rows({("A1", "scoala gimnaziala rau sadului")})
        self.assertEqual([r["institution_id"] for r in rows], ["A4", "A5"])
        self.assertIn(("1", "row in the file already"), [(s[0], s[3]) for s in skipped])


class Merge(unittest.TestCase):
    def rec(self, id, cif="", **kw):
        return {"id": id, "cif": cif, "county": "Alba", "name": "x", "sources": "seap", "merged_ids": "",
                "posturi_slugs": "", **kw}

    def rows(self, current, changed=None, release=None, linker=None):
        release = release if release is not None else [
            {"id": "A3", "roepas_ids": "11 | 12", "registrul_nums": "77", "posturi_slugs": "gone-slug", "cif": "3",
             "merged_ids": ""}]
        return d.merge_rows(changed or {"3": "dropped"}, OLD, NEW, release, current, "01.10.2026", "01.11.2026", "2026-12-05",
                            linker)

    def test_dropped(self):
        current = [self.rec("S3", "3"), self.rec("R11", sources="roepas"), self.rec("G77", sources="registrul"),
                   self.rec("Pgone-slug", sources="posturi", posturi_slugs="gone-slug"),
                   self.rec("D1", sources="declaratii", name="GONE"),
                   self.rec("D2", sources="declaratii", name="OTHER"),
                   self.rec("A9", "9", sources="anaf", name="GONE")]
        rows = self.rows(current)
        self.assertEqual(sorted(r["id"] for r in rows), ["D1", "G77", "Pgone-slug", "R11"])
        self.assertEqual({r["target_id"] for r in rows}, {"S3"})

    def test_renamed_target_is_the_a_record(self):
        rows = self.rows([self.rec("A3", "3", sources="anaf"), self.rec("R11", sources="roepas")], {"3": "renamed"})
        self.assertEqual([(r["id"], r["target_id"]) for r in rows], [("R11", "A3")])

    def test_old_record_is_not_new(self):
        release = [{"id": "A3", "roepas_ids": "11", "registrul_nums": "", "posturi_slugs": "", "cif": "3", "merged_ids": ""},
                   {"id": "R11", "roepas_ids": "11", "registrul_nums": "", "posturi_slugs": "", "cif": "", "merged_ids": ""}]
        self.assertEqual(self.rows([self.rec("S3", "3"), self.rec("R11", sources="roepas")], release=release), [])

    def test_no_target_no_rows(self):
        self.assertEqual(self.rows([self.rec("D1", sources="declaratii", name="GONE")]), [])

    def test_d_record_by_the_old_linker(self):
        old = {"3": row("SCOALA VECHE DE TEST")}
        lk = d.c.Linker([dict(r, cif=k) for k, r in old.items()])
        cur = [self.rec("A3", "3", sources="anaf"), self.rec("D5", sources="declaratii", name="SCOALA VECHE DE TEST")]
        rows = d.merge_rows({"3": "renamed"}, old, NEW, [], cur, "a", "b", "t", lk)
        self.assertEqual([(r["id"], r["target_id"]) for r in rows], [("D5", "A3")])


if __name__ == "__main__":
    unittest.main()
