"""scripts/transparenta_compare.py: a stopped fetch leaves no entities-*.jsonl (consolidate.py reads the newest one).

Run from the repo root:  python3 -m unittest discover -s tests
No network: `post` is replaced.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import transparenta_compare as t  # noqa: E402


def page(nodes, more):
    return {"data": {"entities": {"nodes": nodes, "pageInfo": {"hasNextPage": more, "totalCount": 2}}}}


class FetchTest(unittest.TestCase):
    def setUp(self):
        self.post, self.pause = t.post, t.PAUSE
        t.PAUSE = 0

    def tearDown(self):
        t.post, t.PAUSE = self.post, self.pause

    def test_stop_leaves_no_cache(self):
        def fail(limit, offset):
            sys.exit("STOP: HTTP 404 at offset 0")
        t.post = fail
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "entities-2026-12-06.jsonl")
            with self.assertRaises(SystemExit):
                t.fetch(100, path)
            self.assertFalse(os.path.exists(path))

    def test_stop_on_second_page_leaves_no_cache(self):
        answers = iter([page([{"cui": "1"}], True)])
        def second_fails(limit, offset):
            try:
                return next(answers)
            except StopIteration:
                sys.exit("STOP: HTTP 500 at offset 1")
        t.post = second_fails
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "entities-2026-12-06.jsonl")
            with self.assertRaises(SystemExit):
                t.fetch(100, path)
            self.assertFalse(os.path.exists(path))

    def test_complete_fetch_writes_the_cache(self):
        answers = iter([page([{"cui": "1"}], True), page([{"cui": "2"}], False)])
        t.post = lambda limit, offset: next(answers)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "entities-2026-12-06.jsonl")
            t.fetch(100, path)
            self.assertEqual(set(t.read_entities(path)), {"1", "2"})
            self.assertFalse(os.path.exists(path + ".part"))


class LoaderGuardTest(unittest.TestCase):
    """consolidate.load_transparenta: an empty or broken newest entities file never replaces a good one."""

    def make(self, d, files):
        import json as j
        for name, text in files.items():
            Path(d, name).write_text(text, encoding="utf-8")
        Path(d, "last-report-2026-11-23.jsonl").write_text(j.dumps({"cui": "1", "found": True}) + "\n", encoding="utf-8")
        Path(d, "anaf-2026-11-23.json").write_text("{}", encoding="utf-8")

    def good(self):
        import json as j
        return j.dumps({"offset": 0, "limit": 100, "response": page([{"cui": "1"}, {"cui": "2"}], False)}) + "\n"

    def test_empty_newest_file_falls_back(self):
        import consolidate as c
        with tempfile.TemporaryDirectory() as d:
            self.make(d, {"entities-2026-11-23.jsonl": self.good(), "entities-2026-12-06.jsonl": ""})
            got = c.load_transparenta(Path(d))
        self.assertEqual(set(got["entities"]), {"1", "2"})

    def test_broken_newest_file_falls_back(self):
        import consolidate as c
        with tempfile.TemporaryDirectory() as d:
            self.make(d, {"entities-2026-11-23.jsonl": self.good(), "entities-2026-12-06.jsonl": "{not json\n"})
            got = c.load_transparenta(Path(d))
        self.assertEqual(set(got["entities"]), {"1", "2"})

    def test_only_empty_files_skip_the_source(self):
        import consolidate as c
        with tempfile.TemporaryDirectory() as d:
            self.make(d, {"entities-2026-12-06.jsonl": ""})
            self.assertIsNone(c.load_transparenta(Path(d)))


if __name__ == "__main__":
    unittest.main()
