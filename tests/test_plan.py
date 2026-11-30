"""The planner, offline: choosing versions, checking inputs and listing jobs, with a registry that
answers from a table.

    python3 -m unittest discover -s tests -v
"""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("plan", ROOT / "scripts" / "plan.py")
plan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plan)

D = {n: "sha256:" + c * 64 for n, c in (("a", "a"), ("b", "b"), ("c", "c"), ("d", "d"))}


class FakeRegistry:
    def __init__(self, digests):
        self.digests = digests       # {(repo, tag): digest}

    def digest(self, repo, ref):
        try:
            return self.digests[(repo, ref)]
        except KeyError:
            raise SystemExit(f"{repo}:{ref}: no such tag")

    def tags(self, repo):
        return [t for (r, t) in self.digests if r == repo]


class Versions(unittest.TestCase):
    def test_latest_is_the_highest_version_latest_points_at(self):
        digests = {"latest": D["b"], "0.12.20": D["c"], "0.12.19": D["b"], "0.12.9": D["a"]}
        self.assertEqual(plan.latest(list(digests), digests.get), "0.12.19")

    def test_versions_sort_as_numbers(self):
        digests = {"0.12.9": D["a"], "0.12.10": D["b"]}
        self.assertEqual(plan.latest(list(digests), digests.get), "0.12.10")

    def test_kern_by_version_latest_and_pinned(self):
        reg = FakeRegistry({("marqius/kern", "0.12.19"): D["a"], ("marqius/kern", "latest"): D["a"], ("marqius/kern", "0.12.18"): D["b"]})
        self.assertEqual(plan.pin_kern("0.12.18", "", "marqius/kern", reg), ("0.12.18", f"marqius/kern@{D['b']}"))
        self.assertEqual(plan.pin_kern("v0.12.18", "", "marqius/kern", reg), ("0.12.18", f"marqius/kern@{D['b']}"))
        self.assertEqual(plan.pin_kern("", "", "marqius/kern", reg), ("0.12.19", f"marqius/kern@{D['a']}"))
        self.assertEqual(plan.pin_kern("0.12.19", f"marqius/kern@{D['c']}", "marqius/kern", reg), ("0.12.19", f"marqius/kern@{D['c']}"))
        self.assertEqual(plan.pin_kern("docker.io/marqius/kern:0.12.18", "", "marqius/kern", reg), ("0.12.18", f"marqius/kern@{D['b']}"))

    def test_bad_inputs_are_refused(self):
        reg = FakeRegistry({})
        for bad in ("0.12.19; rm -rf /", "$(id)", "a b", "../x"):
            with self.assertRaises(SystemExit):
                plan.pin_kern(bad, "", "marqius/kern", reg)
        with self.assertRaises(SystemExit):
            plan.pin_kern("0.12.19", "marqius/kern:0.12.19", "marqius/kern", reg)     # not pinned by a digest
        with self.assertRaises(SystemExit):
            plan.pin_gotenberg("9.10.3", "", 8, reg)                                  # a 9.x version for Gotenberg 8
        with self.assertRaises(SystemExit):
            plan.pin_gotenberg("8.40", "", 8, reg)

    def test_references(self):
        self.assertEqual(plan.split_ref("marqius/kern:0.12.19"), ("marqius/kern", "0.12.19", None))
        self.assertEqual(plan.split_ref(f"docker.io/marqius/kern@{D['a']}"), ("marqius/kern", None, D["a"]))
        self.assertEqual(plan.split_ref("alpine"), ("library/alpine", None, None))


class Matrix(unittest.TestCase):
    def test_two_jobs_for_each_suite(self):
        rows = plan.suites()
        bars = {"8.40.0": f"gotenberg/gotenberg@{D['a']}", "9.10.3": f"gotenberg/gotenberg@{D['b']}"}
        m = plan.clients_matrix(rows, [], "0.12.19", f"marqius/kern@{D['c']}", bars)
        self.assertEqual(len(m), 2 * len(rows))
        sharp9 = [x for x in m if x["suite"] == "sharp9"]
        self.assertEqual({x["program"]: x["image"] for x in sharp9},
                         {"gotenberg": bars["9.10.3"], "kern": f"marqius/kern@{D['c']}"})
        self.assertEqual(len(plan.clients_matrix(rows, ["pyc", "paper"], "0.12.19", "k", bars)), 4)
        with self.assertRaises(SystemExit):
            plan.clients_matrix(rows, ["nosuch"], "0.12.19", "k", bars)


if __name__ == "__main__":
    unittest.main()
