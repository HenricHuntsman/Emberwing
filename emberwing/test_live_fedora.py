from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
from types import SimpleNamespace

import live_fedora as live


def case(mib, base=100, count=50):
    return dict(live=[mib-1, mib, mib+1], blank=[base], turns=count)


class LiveTests(TestCase):
    def test_memory(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "memory.stat").write_text("anon 10485760\nfile 1048576\nshmem 524288\n")
            (directory / "cgroup.procs").write_text("1234\n")
            self.assertEqual(live.measure(directory), 10.5)
            (directory / "cgroup.procs").write_text("")
            with self.assertRaises(RuntimeError):
                live.measure(directory)

    def test_comparison(self):
        row = dict(round=1, firefox=case(400), default=case(410, 120), recent=case(300, 120))
        results = live.compare([row, dict(round=2, recent=case(150))])
        self.assertEqual(results["firefox_vs_recent"]["n"], 1)
        self.assertEqual(results["firefox_vs_recent"]["medians"]["saved_percent"], 25)
        self.assertEqual(results["firefox_vs_default"]["medians"]["saved_MiB"], -10)
        self.assertEqual(results["firefox_vs_recent"]["medians"]["incremental_saved_MiB"], 120)
        row["recent"]["turns"] = 22
        self.assertEqual(live.compare([row])["default_vs_recent"]["n"], 0)
        self.assertEqual(live.compare([{"round": 1}])["firefox_vs_recent"]["n"], 0)

    def test_confirmed_modes_only(self):
        with TemporaryDirectory() as tmp, patch.object(live, "group_for"), patch.object(
            live.subprocess, "Popen", return_value=SimpleNamespace(poll=lambda: 0)
        ), patch.object(live, "sample", return_value=[10]), patch(
            "builtins.input", side_effect=["", "55", "20"]
        ):
            row = dict(round=1, failures=[])
            live.collect("emberwing", "test", Path(tmp), row, lambda: None)
            self.assertEqual(row["default"]["turns"], 55)
            self.assertNotIn("recent", row)
            self.assertEqual(len(row["failures"]), 1)


if __name__ == "__main__":
    main()
