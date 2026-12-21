import tempfile
import unittest
from pathlib import Path
from benchmark import CASES, fixture, metric, summary


class BenchmarkTests(unittest.TestCase):
    def test_metric(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "memory.stat").write_text("anon 10485760\nfile 1048576\nshmem 524288\n")
            self.assertEqual(metric(root), 10.5)
            (root / "memory.stat").write_text("file 1048576\n")
            with self.assertRaises(KeyError):
                metric(root)

    def test_fixture(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture(root)
            page = (root / "reader.html").read_text()
            self.assertNotIn("chrome:", page)
            for name in ("icon.png", "aboutEmberwing.css", "aboutEmberwing.js"):
                self.assertIn(name, page)
                self.assertTrue((root / name).is_file())

    def test_signed_deltas(self):
        rows = []
        for case, loaded in zip(CASES, [200, 140, 210, 150]):
            for extra in (0, 0, 900):
                rows.append(dict(case=case, blank=[100], loaded=[loaded+extra],
                                 recovery=[110], increase=loaded+extra-100))
        result = summary(rows)
        self.assertEqual(result["cross_browser"]["saved_percent"], 25)
        self.assertEqual(result["rendering_only"]["saved_MiB"], 60)
        self.assertEqual(result["matched_visible"]["saved_MiB"], -10)
        self.assertEqual(result["matched_full"]["incremental_saved_MiB"], -10)


if __name__ == "__main__":
    unittest.main()
