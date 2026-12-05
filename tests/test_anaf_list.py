"""Tests for the ANAF list reader (cell_text) and the update check (scripts/check_anaf_list.py). No network, no xlrd."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import consolidate as c  # noqa: E402
import check_anaf_list as k  # noqa: E402

PACKAGE = {"result": {"resources": [
    {"id": "a", "url": "https://x/d/lista_ep_portal_01102026.xls", "size": 3996160, "created": "2026-10-06T12:38:38"},
    {"id": "b", "url": "", "size": None, "created": "2023-08-02T12:58:51"},
    {"id": "c", "url": "https://x/d/lista_ep_portal_01112026.xls", "size": 3996672, "created": "2026-11-06T11:28:26"},
    {"id": "d", "url": "https://x/d/listaepportal01042018.xls", "size": None, "created": "2018-04-19T10:50:03"},
    {"id": "e", "url": "https://x/d/nodate.xls", "size": 1, "created": "2020-01-02T00:00:00"},
]}}


class CellText(unittest.TestCase):
    def test_integral_float_loses_the_point(self):
        self.assertEqual(c.cell_text(4192812.0), "4192812")

    def test_other_values_stay(self):
        self.assertEqual(c.cell_text(4192812), 4192812)
        self.assertEqual(c.cell_text(1.5), 1.5)
        self.assertEqual(c.cell_text(""), "")
        self.assertIsNone(c.cell_text(None))
        self.assertEqual(c.cell_text("ALBA"), "ALBA")

    def test_squash_gives_the_same_text_for_both_readers(self):
        self.assertEqual(c.squash(c.cell_text(4192812.0)), c.squash(c.cell_text(4192812)))


class Check(unittest.TestCase):
    def test_name_date(self):
        self.assertEqual(k.name_date("lista_ep_portal_01112026.xls"), "2026-11-01")
        self.assertEqual(k.name_date("Lista_EP_portal_01102026.XLSX"), "2026-10-01")
        self.assertEqual(k.name_date("listaepportal01042018.xls"), "2018-04-01")
        self.assertIsNone(k.name_date("nodate.xls"))

    def test_resources_skip_empty_url_and_sort_by_date(self):
        r = k.list_resources(PACKAGE)
        self.assertEqual([x["date"] for x in r], ["2018-04-01", "2020-01-02", "2026-10-01", "2026-11-01"])

    def test_newer(self):
        status, newest = k.compare("lista_ep_portal_01102026.xls", k.list_resources(PACKAGE))
        self.assertEqual(status, "newer")
        self.assertEqual(newest["size"], 3996672)

    def test_current_ignores_case_and_suffix(self):
        status, _ = k.compare("Lista_EP_portal_01112026.xlsx", k.list_resources(PACKAGE))
        self.assertEqual(status, "current")

    def test_errors(self):
        with self.assertRaises(ValueError):
            k.compare("lista_ep_portal_01112026.xls", [])
        with self.assertRaises(ValueError):
            k.compare("nodate.xls", k.list_resources(PACKAGE))


if __name__ == "__main__":
    unittest.main()
