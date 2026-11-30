"""Splitting Gotenberg's suite by feature file, offline, on small feature files.

    python3 -m unittest discover -s tests -v
"""
import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FEATURES = Path(__file__).resolve().parent / "fixtures" / "features"

spec = importlib.util.spec_from_file_location("shards", ROOT / "scripts" / "shards.py")
shards = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shards)


class Parse(unittest.TestCase):
    def test_scenarios_as_godog_runs_them(self):
        files = shards.load(FEATURES)
        self.assertEqual(sorted(files), ["features/alpha.feature", "features/beta.feature", "features/sub/gamma.feature"])
        names = [s["name"] for s in files["features/alpha.feature"]]
        # an outline once for each example row, its placeholders filled; nothing read inside a doc string
        self.assertEqual(names, ["POST /forms/chromium/convert/html (Default)", "POST /forms/chromium/convert/html (Filtered)",
                                 "POST /forms/chromium/convert/html (Scheme ftp)", "POST /forms/chromium/convert/html (Scheme devtools)"])
        self.assertEqual(sum(len(s) for s in files.values()), 7)   # an outline without examples runs nothing

    def test_lines_and_tags(self):
        alpha = shards.load(FEATURES)["features/alpha.feature"]
        self.assertEqual(alpha[0]["line"], 9)
        self.assertEqual(alpha[0]["tags"], ["chromium", "chromium-convert-html"])
        self.assertEqual(alpha[1]["tags"], ["chromium", "chromium-convert-html", "chromium-ssrf"])
        self.assertEqual((alpha[2]["line"], alpha[2]["row"]), (23, 30))
        self.assertIn("examples-tag", alpha[2]["tags"])
        gamma = shards.load(FEATURES)["features/sub/gamma.feature"]
        self.assertEqual(gamma[0]["tags"], ["health", "version"])

    def test_godogs_tag_filter(self):
        self.assertTrue(shards.matches("", ["a"]))
        self.assertTrue(shards.matches("a,b", ["b"]))
        self.assertTrue(shards.matches("@a", ["a"]))
        self.assertFalse(shards.matches("a&&b", ["a"]))
        self.assertTrue(shards.matches("a&&~b", ["a"]))
        self.assertFalse(shards.matches("a&&~b", ["a", "b"]))
        self.assertTrue(shards.matches("~b", []))
        files = shards.load(FEATURES, "chromium-ssrf,pdfengines-merge")
        self.assertEqual(sum(len(s) for s in files.values()), 3)


class Split(unittest.TestCase):
    def test_each_file_in_one_group_and_the_same_groups_every_time(self):
        weights = {"a": 92, "b": 77, "c": 48, "d": 20, "e": 19, "f": 5, "g": 2, "h": 2}
        groups = shards.split(weights, 3)
        self.assertEqual(sorted(u for g in groups for u in g), sorted(weights))
        self.assertEqual(groups, shards.split(dict(reversed(list(weights.items()))), 3))
        loads = [sum(weights[u] for u in g) for g in groups]
        self.assertLessEqual(max(loads) - min(loads), 92)

    def test_more_groups_than_files(self):
        groups = shards.split({"a": 1}, 3)
        self.assertEqual(groups, [["a"], [], []])

    def test_apply_leaves_this_groups_files_only(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(FEATURES, tmp / "features")
            out = tmp / "scenarios.tsv"
            seen = []
            for k in (1, 2):
                d = tmp / f"run{k}"
                shutil.copytree(FEATURES, d)
                r = subprocess.run([sys.executable, str(ROOT / "scripts" / "shards.py"), str(d), f"{k}/2", "--apply",
                                    "--scenarios", str(out)], capture_output=True, text=True, check=True)
                listed = r.stdout.split()
                left = sorted("features/" + p.relative_to(d).as_posix() for p in d.rglob("*.feature"))
                self.assertEqual(sorted(listed), left)
                seen += listed
                rows = out.read_text().splitlines()
                self.assertEqual(rows[0], "file\tline\trow\tname\ttags")
                self.assertTrue(all(row.split("\t")[0] in listed for row in rows[1:]))
            self.assertEqual(sorted(seen), ["features/alpha.feature", "features/beta.feature", "features/sub/gamma.feature"])
        finally:
            shutil.rmtree(tmp)

    def test_a_bad_shard_is_refused(self):
        for bad in ("0/2", "3/2", "x", "1/0"):
            with self.assertRaises(SystemExit):
                shards.shard_of(bad)


if __name__ == "__main__":
    unittest.main()
