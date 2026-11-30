"""The scorer, offline, on small outputs shaped as the test runners write them.

    python3 -m unittest discover -s tests -v
"""
import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIX = Path(__file__).resolve().parent / "fixtures"


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


score = load("score")

KNOWN = [
    {"suite": "gotenberg-*", "program": "*", "test": "chromium_convert_html.feature: *(Optimize Images)", "kind": "on purpose",
     "reason": "Pictures keep their own compression."},
    {"suite": "paper", "program": "kern", "test": "*::test_generate_pdf_gotenberg_merging", "kind": "on purpose",
     "reason": "True to the input documents."},
]
TABLE = {"paper": {"key": "paper", "name": "Paperless-ngx", "language": "Python", "repo": "paperless-ngx/paperless-ngx", "ref": "v3.5.1",
                   "commit": "35b0439195bbdb87a6d519152e6782abe0720c3b", "kind": "application", "gotenberg": "8.40.0",
                   "kern_env": "", "starts": "", "runs": "pytest -m gotenberg", "differs": ""}}


def job(folder, **kw):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "job.json").write_text(json.dumps(kw))
    return folder


class Godog(unittest.TestCase):
    def test_gotenberg_passes_on_the_suites_own_retry(self):
        r = score.godog_result((FIX / "godog" / "gotenberg.log").read_text())
        self.assertTrue(r["finished"])
        self.assertEqual((r["scenarios"], r["passed"], len(r["failed"]), r["other"]), (6, 6, 0, 0))
        self.assertEqual([e["name"] for e in r["retried"]], ["POST /forms/chromium/convert/html (Flaky)"])
        self.assertEqual(r["go"], "ok")
        self.assertEqual(r["runs"], 2)

    def test_kern_failures_after_three_tries(self):
        r = score.godog_result((FIX / "godog" / "kern.log").read_text())
        self.assertEqual((r["scenarios"], r["passed"], len(r["failed"])), (6, 4, 2))
        self.assertEqual(sorted((e["file"], e["line"]) for e in r["failed"]),
                         [("features/chromium_convert_html.feature", 20), ("features/pdf_split.feature", 12)])
        self.assertEqual(len(r["retried"]), 1)
        first = score.parse_godog((FIX / "godog" / "kern.log").read_text())[0]
        self.assertEqual(first["failed"][0]["error"], "expected foo.pdf (62290 bytes) to be larger than 300 KB")
        self.assertEqual(first["failed"][0]["step"], 'Then the "foo.pdf" file size should be greater than 300 KB')
        self.assertEqual(r["go"], "FAIL")
        self.assertEqual(r["notes"], [])

    def test_a_run_that_stopped_has_no_result(self):
        text = (FIX / "godog" / "kern.log").read_text().split("6 scenarios")[0]
        self.assertFalse(score.godog_result(text)["finished"])
        self.assertFalse(score.godog_result("")["finished"])

    def test_colours_are_ignored(self):
        text = "\x1b[31m--- Failed steps:\x1b[0m\n\n  \x1b[31mScenario: A (B) # features/a.feature:3\x1b[0m\n" \
               "    Then x # features/a.feature:4\n      Error: no\n\n\n\x1b[32m2 scenarios (\x1b[32m1 passed\x1b[0m, \x1b[31m1 failed\x1b[0m)\n"
        r = score.godog_result(text)
        self.assertEqual((r["scenarios"], r["passed"], [e["name"] for e in r["failed"]]), (2, 1, ["A (B)"]))


class GotenbergSuite(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def lane(self, name, program, log, shard="1/1"):
        d = job(self.tmp / name, kind="gotenberg", key="gotenberg-8", suite="8.40.0", program=program, shard=shard,
                kern_version="0.12.19" if program != "gotenberg" else "", image={"given": f"{program}:x"}, steps={"setup": "0"})
        if log:
            shutil.copy(FIX / "godog" / log, d / "godog.log")
        return d

    def test_a_kern_failure_counts_only_where_gotenberg_passed(self):
        self.lane("g", "gotenberg", "gotenberg.log")
        self.lane("k", "kern", "kern.log")
        res = score.build(self.tmp, KNOWN, TABLE)
        s = score.suite(res, "gotenberg-8")
        c = s["lanes"]["kern"]["compare"]
        self.assertEqual((c["scenarios"], c["gotenberg_passed"], c["kern_passed"]), (6, 6, 4))
        self.assertEqual(len(c["lost"]), 2)
        known = {e["id"]: e["known"] for e in c["lost"]}
        self.assertEqual(known["chromium_convert_html.feature: POST /forms/chromium/convert/html (Optimize Images)"]["kind"], "on purpose")
        self.assertIsNone(known["pdf_split.feature: POST /forms/pdfengines/split (Mode pages)"])
        self.assertEqual(res["kern_version"], "0.12.19")

    def test_a_failure_gotenberg_has_too_is_not_counted(self):
        self.lane("g", "gotenberg", "kern.log")       # the same failures on both sides
        self.lane("k", "kern", "kern.log")
        c = score.suite(score.build(self.tmp, KNOWN, TABLE), "gotenberg-8")["lanes"]["kern"]["compare"]
        self.assertEqual((len(c["lost"]), len(c["both_failed"]), c["kern_passed"]), (0, 2, 4))

    def test_a_group_without_results_is_named_and_not_compared(self):
        self.lane("g1", "gotenberg", "gotenberg.log", "1/2")
        self.lane("g2", "gotenberg", "gotenberg.log", "2/2")
        self.lane("k1", "kern", "kern.log", "1/2")
        self.lane("k2", "kern", None, "2/2")          # its machine wrote no output
        res = score.build(self.tmp, KNOWN, TABLE)
        lane = score.suite(res, "gotenberg-8")["lanes"]["kern"]
        self.assertEqual([m["shard"] for m in lane["missing"]], ["2/2"])
        self.assertEqual((lane["compare"]["shards"], lane["compare"]["of_shards"]), (1, 2))
        v = score.numbers(res)
        self.assertIsNone(v["kern_8_passed"])        # not claimed for the whole suite
        self.assertEqual(v["tests_8"], 12)

    def test_feature_files_counted_from_the_planners_list(self):
        d = self.lane("g", "gotenberg", "gotenberg.log")
        (d / "scenarios.tsv").write_text("file\tline\trow\tname\ttags\n"
                                         "features/chromium_convert_html.feature\t8\t\tA\t\n"
                                         "features/chromium_convert_html.feature\t20\t\tB\t\n"
                                         "features/chromium_convert_html.feature\t40\t\tC\t\n"
                                         "features/pdf_split.feature\t12\t14\tD\t\n"
                                         "features/pdf_split.feature\t12\t15\tD\t\n"
                                         "features/pdf_split.feature\t30\t\tE\t\n")
        lane = score.suite(score.build(self.tmp, KNOWN, TABLE), "gotenberg-8")["lanes"]["gotenberg"]
        self.assertEqual(lane["by_file"]["features/pdf_split.feature"], {"scenarios": 3, "failed": 0})
        self.assertEqual(lane["notes"], [])


class Clients(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_readers(self):
        j = score.junit(FIX / "runners" / "junit.xml")
        self.assertEqual(sorted(v[0] for v in j.values()), ["failed", "passed", "skipped"])
        self.assertIn("first PDF to be merged", j["src.paperless.tests.parsers.test_mail_parser_live.TestParserLive::test_generate_pdf_gotenberg_merging"][1])
        t = score.trx(FIX / "runners" / "sharp.trx")
        self.assertEqual(t["LibreOfficeTests::MergeOfficeDocs_Works"], ["failed", "Expected 200, got 500"])
        self.assertEqual(t["PdfTests::Only9x"][0], "skipped")
        g = score.gojson(FIX / "runners" / "go-test.json")
        self.assertEqual(g["TestMerge"][0], "failed")
        self.assertIn("expected 2 pages, got 1", g["TestMerge"][1])
        self.assertEqual(g["TestSkipped"][0], "skipped")
        c = score.cargo(FIX / "runners" / "cargo-test.txt")
        self.assertEqual(c["tests::test_web_options_scale"][0], "failed")
        self.assertIn("400 Bad Request", c["tests::test_web_options_scale"][1])
        self.assertEqual(c["src/lib.rs - Client (line 12)"][0], "passed")

    def side(self, program, rows, report=True, steps=None):
        d = job(self.tmp / program, kind="client", key="paper", suite="paper", program=program,
                kern_version="0.12.19" if program == "kern" else "", image={"given": f"{program}:x"},
                steps=steps or {"common": "0", "setup": "0", "image": "0", "run": "0"})
        if report:
            cases = "".join(f'<testcase classname="T" name="{n}">' + ("<failure message='no'/>" if s == "failed" else "<skipped/>" if s == "skipped" else "")
                            + "</testcase>" for n, s in rows)
            (d / "junit.xml").write_text(f"<testsuite>{cases}</testsuite>")

    def test_only_tests_gotenberg_passes_count(self):
        self.side("gotenberg", [("a", "passed"), ("b", "passed"), ("c", "failed"), ("d", "passed"), ("test_generate_pdf_gotenberg_merging", "passed")])
        self.side("kern", [("a", "passed"), ("b", "failed"), ("c", "failed"), ("test_generate_pdf_gotenberg_merging", "failed"), ("e", "passed")])
        s = score.suite(score.build(self.tmp, KNOWN, TABLE), "paper")
        c = s["compare"]
        self.assertEqual((c["gotenberg_passed"], c["kern_passed"]), (4, 1))
        lost = {e["id"]: e for e in c["lost"]}
        self.assertEqual(sorted(lost), ["T::b", "T::d", "T::test_generate_pdf_gotenberg_merging"])
        self.assertEqual(lost["T::d"]["status"], "missing")    # missing from kern's report: it counts
        self.assertEqual(lost["T::test_generate_pdf_gotenberg_merging"]["known"]["kind"], "on purpose")
        self.assertEqual([e["id"] for e in c["both_failed"]], ["T::c"])
        self.assertEqual([e["id"] for e in c["gained"]], ["T::e"])

    def test_a_side_that_did_not_run_is_not_compared(self):
        self.side("gotenberg", [("a", "passed")])
        self.side("kern", [], report=False, steps={"common": "0", "setup": "1"})
        s = score.suite(score.build(self.tmp, KNOWN, TABLE), "paper")
        self.assertIsNone(s["compare"])
        self.assertEqual(s["sides"]["kern"]["why"], "its setup 1")


class Writing(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "repo"
        (self.root / "templates").mkdir(parents=True)
        shutil.copy(ROOT / "templates" / "scoreboard.md", self.root / "templates")
        shutil.copy(ROOT / "README.md", self.root / "README.md")
        self.saved = score.ROOT
        score.ROOT = self.root
        art = self.tmp / "art"
        for name, program, log in (("g", "gotenberg", "gotenberg.log"), ("k", "kern", "kern.log")):
            d = job(art / name, kind="gotenberg", key="gotenberg-8", suite="8.40.0", program=program, shard="1/1",
                    kern_version="0.12.19" if program == "kern" else "", image={"given": "x"}, steps={})
            shutil.copy(FIX / "godog" / log, d / "godog.log")
        self.results = score.build(art, KNOWN, TABLE)
        self.results["run_url"] = "https://github.com/o/r/actions/runs/123"

    def tearDown(self):
        score.ROOT = self.saved
        shutil.rmtree(self.tmp)

    def test_the_template_is_filled_completely(self):
        text = score.block(self.results, "results/marqius-kern-0.12.19")
        self.assertNotIn("{{", text)
        self.assertIn("| 6 | 6 | 4 | 2 |", text)
        self.assertIn("On purpose. Pictures keep their own compression.", text)
        self.assertIn("reason not recorded yet", text)
        self.assertTrue(text.startswith(score.START) and text.endswith(score.END))

    def test_an_unknown_placeholder_is_an_error(self):
        with self.assertRaises(KeyError):
            score.render("{{no_such_value}}", {})

    def test_filing_writes_results_history_readme_and_subjects(self):
        msg, subj = self.tmp / "msg.txt", self.tmp / "subjects.txt"
        written = score.file_run(self.results, msg, subj)
        names = sorted(p.relative_to(self.root).as_posix() for p in written)
        self.assertEqual(names, ["results/history.tsv", "results/marqius-kern-0.12.19/gotenberg-8.md",
                                 "results/marqius-kern-0.12.19/results.json"])
        readme = (self.root / "README.md").read_text()
        self.assertIn("**marqius-kern 0.12.19**", readme)
        self.assertNotIn("{{kern_8_passed}}", readme)
        self.assertEqual(readme.count(score.START), 1)
        self.assertTrue(msg.read_text().startswith("Results for marqius-kern 0.12.19 [skip ci]"))
        self.assertEqual(len(subj.read_text().splitlines()), 3)
        page = (self.root / "results" / "marqius-kern-0.12.19" / "gotenberg-8.md").read_text()
        self.assertIn("Optimize Images", page)
        self.assertIn("Passed on the suite's own retry", page)
        # filing again adds a line to the history and keeps one table in the README
        score.file_run(self.results)
        self.assertEqual(len((self.root / "results" / "history.tsv").read_text().splitlines()), 3)
        self.assertEqual((self.root / "README.md").read_text().count(score.START), 1)


class RepositoryFiles(unittest.TestCase):
    def test_known_differences_load(self):
        rows = score.load_known(ROOT / "known-differences.tsv")
        self.assertGreater(len(rows), 10)
        self.assertTrue(all(r["kind"] in score.KINDS for r in rows))

    def test_optimize_images_is_explained_in_both_suites(self):
        known = score.load_known(ROOT / "known-differences.tsv")
        for suite in ("gotenberg-8", "gotenberg-9"):
            r = score.known_reason(known, suite, "kern", "chromium_convert_html.feature: POST /forms/chromium/convert/html (Optimize Images)")
            self.assertEqual(r["kind"], "on purpose")

    def test_every_suite_has_its_recipe(self):
        table = score.suites_table()
        self.assertEqual(len(table), 13)
        for key_ in table:
            recipe = (ROOT / "scripts" / "clients" / "suites" / f"{key_}.sh").read_text()
            self.assertIn(f"setup_{key_}()", recipe)
            self.assertIn(f"run_{key_}()", recipe)

    def test_the_readme_has_one_table_to_fill(self):
        text = (ROOT / "README.md").read_text()
        self.assertEqual((text.count(score.START), text.count(score.END)), (1, 1))

    def test_workflows_parse(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML is not installed here")
        for p in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
            data = yaml.safe_load(p.read_text())
            self.assertIn("jobs", data, p.name)
            # every action pinned to a full commit, with its version in a comment
            for line in p.read_text().splitlines():
                if "uses: " in line and "./.github/" not in line:
                    self.assertRegex(line, r"uses: [\w./-]+@[0-9a-f]{40} # v?\d", f"{p.name}: {line.strip()}")


if __name__ == "__main__":
    unittest.main()
