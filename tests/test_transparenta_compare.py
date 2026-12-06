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


if __name__ == "__main__":
    unittest.main()
