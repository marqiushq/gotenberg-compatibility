#!/usr/bin/env python3
"""The scoreboard: every job's raw results, as the test runners wrote them, turned into one JSON file,
a page per suite and the README's table. Standard library only.

    python3 scripts/score.py ARTIFACTS [--json FILE] [--summary FILE]
    python3 scripts/score.py ARTIFACTS --file [--message FILE] [--subjects FILE]

ARTIFACTS holds one folder per job (as GitHub's download-artifact writes them, or the OUT folders of
scripts/gotenberg-suite.sh and scripts/clients.sh run by hand), each with its job.json and what its
test runner wrote: Godog's output (godog.log or godog.log.gz) for Gotenberg's own suites; JUnit XML,
TRX, `go test -json` or `cargo test` output for the client suites.

--file files the run under results/marqius-kern-VERSION/ (results.json and one page per suite), adds a
line to results/history.tsv, rewrites the README's table from the newest results on file, and writes
the commit message and the SHA-256 of every file it wrote (for the attestation).

The rule: a test counts against marqius-kern only where Gotenberg passed the same test on the same
kind of machine. Gotenberg's own suite runs a failed scenario again (up to three times) and counts it
as passed if a run passes; both programs are counted that way. Each failure that counts is shown with
its reason when known-differences.tsv has one, else with what the test runner said.
"""
import argparse
import datetime
import fnmatch
import gzip
import hashlib
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
START, END = "<!-- scoreboard:start -->", "<!-- scoreboard:end -->"
LANES = {"gotenberg": "Gotenberg", "kern": "Marqius Kern", "kern-9": "Marqius Kern, Gotenberg 9's API only"}
KINDS = {"on purpose": "on purpose", "not yet": "not in this version", "differs": "a different answer"}
SUITE_REPO = "https://github.com/gotenberg/gotenberg"


def short(text, n=400):
    text = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", text or "")
    lines = [x.strip() for x in text.replace("\r", "\n").splitlines() if x.strip()]
    s = " | ".join(lines)
    return s if len(s) <= n else s[: n - 1] + "…"


def vkey(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or "")) or (0,)


# ---------------------------------------------------------------- Gotenberg's suites: Godog's output

ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
SUMMARY = re.compile(r"^(\d+) scenarios? \(([^)]*)\)\s*$")
NO_SCENARIOS = re.compile(r"^No scenarios\s*$")
FAILED_HEAD = re.compile(r"^--- Failed steps:\s*$")
SCENARIO = re.compile(r"^\s*(?:Scenario(?: Outline| Template)?|Example):\s*(.*?)\s+#\s+(features/\S+?\.feature):(\d+)(?::\d+)?\s*$")
ERROR = re.compile(r"^\s*Error:\s?(.*)$")
GO_RESULT = re.compile(r"^(ok|FAIL)\s+\S+")


def parse_godog(text):
    """Godog's runs in one output: the first run, then each retry of what failed. Each run is
    {"scenarios": N, "counts": {"passed": a, "failed": b, ...}, "failed": [entry, ...]}, an entry being
    {"file", "line", "name", "step", "error"} from Godog's "--- Failed steps:" list, which it prints
    after a run, once all its scenarios are done (the scenarios themselves print interleaved)."""
    runs, block, cur = [], None, None
    for raw in ANSI.sub("", text).splitlines():
        if FAILED_HEAD.match(raw):
            block, cur = [], None
            continue
        m = SUMMARY.match(raw)
        if m or NO_SCENARIOS.match(raw):
            counts = {}
            if m:
                for part in m.group(2).split(","):
                    mm = re.match(r"\s*(\d+) (\w+)", part)
                    if mm:
                        counts[mm.group(2)] = int(mm.group(1))
            runs.append({"scenarios": int(m.group(1)) if m else 0, "counts": counts, "failed": block or []})
            block, cur = None, None
            continue
        if block is None:
            continue
        s = SCENARIO.match(raw)
        if s:
            cur = {"file": s.group(2), "line": int(s.group(3)), "name": s.group(1), "step": "", "error": ""}
            block.append(cur)
            continue
        if cur is None:
            continue
        e = ERROR.match(raw)
        if e:
            if not cur["error"]:
                cur["error"] = short(e.group(1), 300)
            continue
        st = raw.strip()
        if st and not cur["step"] and re.search(r"#\s+features/\S+$", st):
            cur["step"] = re.sub(r"\s+#\s+features/\S+$", "", st)
    return runs


def godog_result(text):
    """What one run of the suite ended with: scenarios, passed, failed (the scenarios still failing
    after the suite's own retries), other (undefined or pending), retried (failed, then passed on a
    retry). finished is False when Godog printed no summary (the run stopped before its end)."""
    runs = parse_godog(text or "")
    go = None
    for raw in (text or "").splitlines():
        m = GO_RESULT.match(ANSI.sub("", raw))
        if m:
            go = m.group(1)
    if not runs:
        return {"finished": False, "go": go}
    first, last = runs[0], runs[-1]
    final = last["failed"] if len(runs) > 1 else first["failed"]
    notes = []
    for r in runs:
        if r["counts"].get("failed", 0) != len(r["failed"]):
            notes.append(f"Godog counted {r['counts'].get('failed', 0)} failed scenarios and listed {len(r['failed'])}")
    for prev, r in zip(runs, runs[1:]):
        if r["scenarios"] != len(prev["failed"]):
            notes.append(f"a retry ran {r['scenarios']} scenarios after {len(prev['failed'])} failed")
    first_failed = len(first["failed"])
    passed = first["counts"].get("passed", 0) + max(0, first_failed - len(final))
    keys_final = Counter(key(e) for e in final)
    retried = [e for e in first["failed"] if not take(keys_final, key(e))]
    return {"finished": True, "go": go, "scenarios": first["scenarios"], "passed": passed, "failed": final,
            "other": max(0, first["scenarios"] - first["counts"].get("passed", 0) - first["counts"].get("failed", 0)),
            "retried": retried, "runs": len(runs), "notes": notes}


def key(e):
    return (e["file"], e["line"], e["name"])


def take(counter, k):
    """Takes one K from the multiset COUNTER: True if there was one."""
    if counter.get(k, 0) > 0:
        counter[k] -= 1
        return True
    return False


def test_id(e):
    return f"{e['file'].rsplit('/', 1)[-1]}: {e['name']}"


# ---------------------------------------------------------------- client suites: their runners' reports

def junit(path):
    out = {}
    root = ET.parse(path).getroot()
    for tc in root.iter("testcase"):
        cls, name = tc.get("classname") or tc.get("class") or "", tc.get("name") or ""
        k = f"{cls}::{name}" if cls else name
        fail = tc.find("failure")
        if fail is None:
            fail = tc.find("error")
        if fail is not None:
            out[k] = ["failed", short((fail.get("message") or "") + "\n" + (fail.text or ""))]
        elif tc.find("skipped") is not None:
            sk = tc.find("skipped")
            out[k] = ["skipped", short((sk.get("message") or "") + "\n" + (sk.text or ""), 200)]
        else:
            out[k] = ["passed", ""]
    return out


def trx(path):
    ns = {"t": "http://microsoft.com/schemas/VisualStudio/TeamTest/2010"}
    root = ET.parse(path).getroot()
    classes = {}
    for ut in root.iterfind(".//t:TestDefinitions/t:UnitTest", ns):
        m = ut.find("t:TestMethod", ns)
        if m is not None:
            classes[ut.get("id")] = (m.get("className") or "").split(",")[0].rsplit(".", 1)[-1]
    out = {}
    for r in root.iterfind(".//t:Results/t:UnitTestResult", ns):
        k = f"{classes.get(r.get('testId'), '')}::{r.get('testName')}"
        outcome = r.get("outcome", "")
        msg = r.find("t:Output/t:ErrorInfo/t:Message", ns)
        text = msg.text if msg is not None else ""
        if outcome == "Passed":
            out[k] = ["passed", ""]
        elif outcome in ("NotExecuted", "Inconclusive", "Pending"):
            out[k] = ["skipped", short(text, 200)]
        else:
            out[k] = ["failed", short(text)]
    return out


def gojson(path):
    out, said = {}, {}
    for line in path.read_text(errors="replace").splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        t = e.get("Test")
        if not t:
            continue
        if e.get("Action") == "output":
            said.setdefault(t, []).append(e.get("Output", ""))
        elif e.get("Action") in ("pass", "fail", "skip"):
            st = {"pass": "passed", "fail": "failed", "skip": "skipped"}[e["Action"]]
            text = "".join(x for x in said.get(t, []) if not x.startswith(("=== RUN", "--- ", "=== PAUSE", "=== CONT")))
            out[t] = [st, short(text) if st != "passed" else ""]
    return out


def cargo(path):
    text = path.read_text(errors="replace")
    out = {}
    for m in re.finditer(r"^test (.+?) \.\.\. (ok|FAILED|ignored)\b", text, re.M):
        out[m.group(1).strip()] = {"ok": "passed", "FAILED": "failed", "ignored": "skipped"}[m.group(2)]
    msgs = {}
    for m in re.finditer(r"^---- (.+?) stdout ----\n(.*?)(?=^---- |^failures:|\Z)", text, re.M | re.S):
        msgs[m.group(1).strip()] = short(m.group(2))
    return {k: [v, msgs.get(k, "") if v == "failed" else ""] for k, v in out.items()}


READERS = (("*.trx", trx), ("junit*.xml", junit), ("xunit*.xml", junit), ("TEST-*.xml", junit),
           ("go-test.json", gojson), ("cargo-test.txt", cargo))


def runner_report(folder):
    """({test: [status, message]}, [report files]) from the runner's reports in FOLDER (not from the
    containers' logs kept beside them)."""
    tests, used = {}, []
    for pattern, reader in READERS:
        for p in sorted(Path(folder).rglob(pattern)):
            if "containers" in p.relative_to(folder).parts:
                continue
            try:
                tests.update(reader(p))
                used.append(p.name)
            except (ET.ParseError, OSError, ValueError) as e:
                print(f"warning: {p}: {e}", file=sys.stderr)
    return tests, used


# ---------------------------------------------------------------- known differences

def load_known(path=None):
    rows = []
    p = Path(path) if path else ROOT / "known-differences.tsv"
    for n, line in enumerate(p.read_text(encoding="utf-8").splitlines() if p.exists() else [], 1):
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) != 5:
            raise SystemExit(f"{p}:{n}: expected 5 columns (suite, program, test, kind, reason), found {len(parts)}")
        suite, program, test, kind, reason = (x.strip() for x in parts)
        if kind not in KINDS:
            raise SystemExit(f"{p}:{n}: kind '{kind}' is not one of {', '.join(KINDS)}")
        rows.append({"suite": suite, "program": program, "test": test, "kind": kind, "reason": reason})
    return rows


def known_reason(known, suite, program, test):
    """The first line of known-differences.tsv that matches: {"kind", "reason"}, or None."""
    for r in known:
        if fnmatch.fnmatchcase(suite, r["suite"]) and fnmatch.fnmatchcase(program, r["program"]) \
                and fnmatch.fnmatchcase(test, r["test"]):
            return {"kind": r["kind"], "reason": r["reason"]}
    return None


# ---------------------------------------------------------------- the jobs

def read_text(folder, *names):
    for n in names:
        p = folder / n
        if p.exists():
            data = p.read_bytes()
            if n.endswith(".gz"):
                data = gzip.decompress(data)
            return data.decode("utf-8", errors="replace")
    return None


def load_jobs(artifacts):
    jobs = []
    for p in sorted(Path(artifacts).rglob("job.json")):
        try:
            j = json.loads(p.read_text(encoding="utf-8"))
        except ValueError as e:
            print(f"warning: {p}: {e}", file=sys.stderr)
            continue
        j["folder"] = p.parent
        jobs.append(j)
    return jobs


def shard_of(j):
    m = re.fullmatch(r"(\d+)/(\d+)", str(j.get("shard") or "1/1"))
    return (int(m.group(1)), int(m.group(2))) if m else (1, 1)


def expected_scenarios(folder):
    """{feature uri: scenarios} from the scenarios.tsv the job's planner wrote, or {}."""
    text = read_text(folder, "scenarios.tsv")
    out = Counter()
    for line in (text or "").splitlines()[1:]:
        parts = line.split("\t")
        if parts and parts[0]:
            out[parts[0]] += 1
    return dict(out)


def image_of(j):
    im = j.get("image") or {}
    return {k: im.get(k, "") for k in ("given", "digest", "id", "tested_as", "env", "reports", "version_label")}


def did_run(j, ran):
    steps = j.get("steps") or {}
    bad = [f"{k} {v}" for k, v in steps.items() if str(v) not in ("0", "success")]
    if ran:
        return ""
    return ("its " + ", ".join(bad)) if bad else "no results"


# ---------------------------------------------------------------- scoring: Gotenberg's suites

def score_gotenberg(key_, jobs, known):
    lanes = {}
    for j in jobs:
        k, n = shard_of(j)
        lane = lanes.setdefault(j["program"], {"n": n, "shards": {}, "image": image_of(j), "suite": j.get("suite", "")})
        lane["n"] = max(lane["n"], n)
        text = read_text(j["folder"], "godog.log.gz", "godog.log")
        r = godog_result(text) if text else {"finished": False, "go": None}
        r["why"] = "" if r["finished"] else did_run(j, False) or "the suite stopped before its end"
        r["expected"] = expected_scenarios(j["folder"])
        r["seconds"] = j.get("seconds")
        lane["shards"][k] = r
    rank = {p: i for i, p in enumerate(LANES)}
    lanes = dict(sorted(lanes.items(), key=lambda kv: (rank.get(kv[0], len(rank)), kv[0])))
    out = {"key": key_, "kind": "gotenberg", "suite": next((l["suite"] for l in lanes.values()), ""), "lanes": {}}
    base = lanes.get("gotenberg")
    n = max((l["n"] for l in lanes.values()), default=1)
    for prog, lane in lanes.items():
        missing = [k for k in range(1, n + 1) if k not in lane["shards"] or not lane["shards"][k]["finished"]]
        done = [lane["shards"][k] for k in range(1, n + 1) if k not in missing]
        res = {"program": prog, "image": lane["image"], "shards": n,
               "missing": [{"shard": f"{k}/{n}", "why": (lane["shards"].get(k) or {}).get("why") or "no results"} for k in missing],
               "scenarios": sum(r["scenarios"] for r in done), "passed": sum(r["passed"] for r in done),
               "failed": [dict(e, id=test_id(e)) for r in done for e in r["failed"]],
               "other": sum(r["other"] for r in done),
               "retried": [dict(e, id=test_id(e)) for r in done for e in r["retried"]],
               "notes": sorted({x for r in done for x in r.get("notes", [])}),
               "seconds": {f"{k}/{n}": lane["shards"][k].get("seconds") for k in sorted(lane["shards"])}}
        exp = Counter()
        for r in done:
            exp.update(r["expected"])
        res["by_file"] = {u: {"scenarios": c, "failed": sum(1 for e in res["failed"] if e["file"] == u)} for u, c in sorted(exp.items())}
        if exp and sum(exp.values()) != res["scenarios"]:
            res["notes"].append(f"the feature files hold {sum(exp.values())} scenarios; Godog ran {res['scenarios']}")
        out["lanes"][prog] = res
    # each kern lane against Gotenberg's, over the shards both finished
    for prog, lane in lanes.items():
        if prog == "gotenberg":
            continue
        res = out["lanes"][prog]
        if not base:
            res["compare"] = None
            continue
        both = [k for k in range(1, n + 1) if k in lane["shards"] and lane["shards"][k]["finished"]
                and k in base["shards"] and base["shards"][k]["finished"]]
        lost, gained, shared = [], [], []
        g_passed = k_other = g_other = scen = 0
        for k in both:
            g, kk = base["shards"][k], lane["shards"][k]
            g_fail = Counter(key(e) for e in g["failed"])
            k_fail = Counter(key(e) for e in kk["failed"])
            for e in kk["failed"]:
                (shared if take(g_fail, key(e)) else lost).append(e)
            for e in g["failed"]:
                if not take(k_fail, key(e)):
                    gained.append(e)
            g_passed += g["passed"]
            g_other += g["other"]
            k_other += kk["other"]
            scen += g["scenarios"]
        items = []
        for e in lost:
            tid = test_id(e)
            items.append(dict(e, id=tid, known=known_reason(known, key_, prog, tid)))
        unnamed = max(0, k_other - g_other)
        res["compare"] = {
            "shards": len(both), "of_shards": n, "scenarios": scen, "gotenberg_passed": g_passed,
            "kern_passed": g_passed - len(lost) - unnamed, "lost": items, "lost_unnamed": unnamed,
            "gained": [dict(e, id=test_id(e)) for e in gained], "both_failed": [dict(e, id=test_id(e)) for e in shared]}
    return out


# ---------------------------------------------------------------- scoring: client suites

def suites_table():
    rows = {}
    p = ROOT / "suites.tsv"
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            c = line.split("\t")
            rows[c[0]] = dict(key=c[0], name=c[1], language=c[2], repo=c[3], ref=c[4], commit=c[5], kind=c[6],
                              gotenberg=c[7], kern_env="" if c[8] == "-" else c[8], starts="" if c[9] == "-" else c[9],
                              runs=c[10] if len(c) > 10 else "", differs=c[11] if len(c) > 11 and c[11] != "-" else "")
    return rows


def score_client(key_, jobs, known, table):
    sides = {}
    for j in jobs:
        tests, used = runner_report(j["folder"])
        ran = bool(tests)
        sides[j["program"]] = {"tests": tests, "reports": used, "ran": ran, "why": did_run(j, ran),
                               "image": image_of(j), "seconds": j.get("seconds"), "exit": j.get("exit"),
                               "versions": read_text(j["folder"], "versions.txt") or "",
                               "answers": read_text(j["folder"], "answers.txt") or ""}
    g, k = sides.get("gotenberg"), sides.get("kern")
    out = {"key": key_, "kind": "client", "suite": table.get(key_, {"key": key_, "name": key_}), "sides": {}}
    for prog, s in sides.items():
        c = Counter(v[0] for v in s["tests"].values())
        out["sides"][prog] = {"ran": s["ran"], "why": s["why"], "reports": s["reports"], "image": s["image"],
                              "seconds": s["seconds"], "exit": s["exit"], "versions": s["versions"], "answers": s["answers"],
                              "tests": len(s["tests"]), "passed": c["passed"], "failed": c["failed"], "skipped": c["skipped"]}
    if not g or not g["ran"] or not k or not k["ran"]:
        out["compare"] = None
        out["tests"] = {t: [g["tests"].get(t, ["", ""])[0] if g else "", k["tests"].get(t, ["", ""])[0] if k else ""]
                        for t in sorted(set((g or {}).get("tests", {})) | set((k or {}).get("tests", {})))}
        return out
    ids = sorted(set(g["tests"]) | set(k["tests"]))
    lost, gained, shared = [], [], []
    g_passed = k_passed = 0
    for t in ids:
        gs = g["tests"].get(t, ["missing", ""])
        ks = k["tests"].get(t, ["missing", "not in Marqius Kern's report"])
        if gs[0] == "passed":
            g_passed += 1
            if ks[0] == "passed":
                k_passed += 1
            else:
                lost.append({"id": t, "status": ks[0], "message": ks[1], "known": known_reason(known, key_, "kern", t)})
        elif ks[0] == "passed":
            gained.append({"id": t, "gotenberg": gs[0], "message": gs[1]})
        elif gs[0] == "failed" and ks[0] == "failed":
            shared.append({"id": t, "message": ks[1]})
    out["compare"] = {"tests": len(ids), "gotenberg_passed": g_passed, "kern_passed": k_passed,
                      "lost": lost, "gained": gained, "both_failed": shared}
    out["tests"] = {t: [g["tests"].get(t, ["missing"])[0], k["tests"].get(t, ["missing"])[0]] for t in ids}
    return out


# ---------------------------------------------------------------- the whole run

def build(artifacts, known=None, table=None):
    known = load_known() if known is None else known
    table = suites_table() if table is None else table
    jobs = load_jobs(artifacts)
    by = {}
    for j in jobs:
        by.setdefault((j.get("kind"), j.get("key")), []).append(j)
    suites = []
    for gk in ("gotenberg-8", "gotenberg-9"):
        if ("gotenberg", gk) in by:
            suites.append(score_gotenberg(gk, by[("gotenberg", gk)], known))
    order = list(table) + sorted(k for (kind, k) in by if kind == "client" and k not in table)
    for ck in order:
        if ("client", ck) in by:
            suites.append(score_client(ck, by[("client", ck)], known, table))
    kern = sorted({j.get("kern_version") or "" for j in jobs if j.get("program", "").startswith("kern")} - {""})
    runs = sorted({j.get("run_url") or "" for j in jobs} - {""})
    return {"schema": 1, "date": datetime.datetime.now(datetime.timezone.utc).strftime("%-d %B %Y"),
            "run_url": os.environ.get("RUN_URL") or (runs[0] if len(runs) == 1 else ""),
            "kern_version": kern[0] if len(kern) == 1 else ("several: " + ", ".join(kern) if kern else "unknown"),
            "suites": suites}


def suite(results, key_):
    return next((s for s in results["suites"] if s["key"] == key_), None)


def complete(results, table=None):
    """What a full run lacks: every Gotenberg suite lane and every client suite on both programs."""
    table = suites_table() if table is None else table
    lacks = []
    want = {"gotenberg-8": ("gotenberg", "kern"), "gotenberg-9": ("gotenberg", "kern", "kern-9")}
    for k, lanes in want.items():
        s = suite(results, k)
        for lane in lanes:
            if not s or lane not in s["lanes"]:
                lacks.append(f"{k} {lane}")
    for k in table:
        s = suite(results, k)
        for prog in ("gotenberg", "kern"):
            if not s or prog not in s["sides"]:
                lacks.append(f"{k} {prog}")
    return lacks


# ---------------------------------------------------------------- writing

def dash(x):
    return "–" if x is None else str(x)


def numbers(results):
    """The template's values for the suite rows."""
    v = {}
    for k, tag in (("gotenberg-8", "8"), ("gotenberg-9", "9")):
        s = suite(results, k)
        v[f"gotenberg_{tag}"] = (s or {}).get("suite") or ("8.40.0" if tag == "8" else "9.10.3")
        g = (s or {}).get("lanes", {}).get("gotenberg")
        lanes = (("kern", f"kern_{tag}"),) + ((("kern-9", "kern_9_only"),) if tag == "9" else ())
        tests = gp = None
        for lane, name in lanes:
            c = ((s or {}).get("lanes", {}).get(lane) or {}).get("compare")
            ok = c and c["shards"] == c["of_shards"]
            v[f"{name}_passed"] = c["kern_passed"] if ok else None
            v[f"{name}_failed"] = (len(c["lost"]) + c["lost_unnamed"]) if ok else None
            if ok:
                tests, gp = c["scenarios"], c["gotenberg_passed"]
        if tests is None and g and not g["missing"]:
            tests, gp = g["scenarios"], g["passed"]
        v[f"tests_{tag}"], v[f"gotenberg_{tag}_passed"] = tests, gp
    cl = [s for s in results["suites"] if s["kind"] == "client"]
    done = [s for s in cl if s["compare"]]
    # libraries and applications, not suites: one library run in two of its forms (the .NET client's
    # Gotenberg 8 and Gotenberg 9 forms) is one library, named alike up to the comma in suites.tsv
    def libraries(names):
        return len({n.split(",")[0].strip() for n in names})
    try:
        table = suites_table()
        v["clients_count"] = libraries(table[s["key"]]["name"] if s["key"] in table else s["key"] for s in cl) if cl \
            else libraries(r["name"] for r in table.values())
    except OSError:
        v["clients_count"] = len(cl)
    v["clients_tests"] = sum(s["compare"]["tests"] for s in done) if done else None
    v["clients_gotenberg_passed"] = sum(s["compare"]["gotenberg_passed"] for s in done) if done else None
    v["clients_kern_passed"] = sum(s["compare"]["kern_passed"] for s in done) if done else None
    v["clients_kern_failed"] = sum(len(s["compare"]["lost"]) for s in done) if done else None
    v["clients_compared"] = len(done)
    return v


def page_name(key_):
    return f"{key_}.md"


def mark(passed, of):
    if passed is None or of is None:
        return "–"
    return f"✓ {passed}" if passed == of else f"✗ {passed}"


def clients_table(results, folder):
    rows = ["| Client library or application | Language | Tests | Pass with Gotenberg | Of those, pass with Marqius Kern |",
            "|---|---|--:|--:|--:|"]
    for s in results["suites"]:
        if s["kind"] != "client":
            continue
        t, c = s["suite"], s["compare"]
        name = f"[{t.get('name', s['key'])}]({folder}/{page_name(s['key'])})"
        if t.get("ref"):
            name += f" {t['ref'].lstrip('vV')}"
        if c:
            rows.append(f"| {name} | {t.get('language', '')} | {c['tests']} | {c['gotenberg_passed']} | {mark(c['kern_passed'], c['gotenberg_passed'])} |")
        else:
            why = "; ".join(f"{LANES.get(p, p)}: did not run ({x['why']})" for p, x in s["sides"].items() if not x["ran"]) or "not compared"
            rows.append(f"| {name} | {t.get('language', '')} | – | – | {why} |")
    return "\n".join(rows)


def difference_groups(results):
    """[((suite order, suite title, kind or None, reason), {lane: [failures]})]: the suites in their
    order, then on purpose, different answers, not in this version, not recorded; a failure without a
    recorded reason is a group of its own, under the runner's words."""
    groups = {}
    for i, s in enumerate(results["suites"]):
        if s["kind"] == "gotenberg":
            title = f"Gotenberg {s['suite']}'s own tests"
            if "kern-9" in s["lanes"]:
                title = "\0" + title    # marked: its lanes are named
            lost = [(prog, e) for prog, lane in s["lanes"].items() for e in ((lane.get("compare") or {}).get("lost") or [])]
        else:
            title = s["suite"].get("name", s["key"])
            lost = [("kern", e) for e in ((s.get("compare") or {}).get("lost") or [])]
        for prog, e in lost:
            kn = e.get("known")
            k = (i, title, kn["kind"] if kn else None, kn["reason"] if kn else f"\0{e['id']}")
            groups.setdefault(k, {}).setdefault(prog, []).append(e)
    order = {"on purpose": 0, "differs": 1, "not yet": 2, None: 3}
    return sorted(groups.items(), key=lambda kv: (kv[0][0], order[kv[0][2]], -max(len(x) for x in kv[1].values()), kv[0][3]))


def differences(results):
    groups = difference_groups(results)
    if not groups:
        return "**What differs.** Every test that passes with Gotenberg passes with Marqius Kern too."
    out = ["**What differs, and why.** Each test that passes with Gotenberg and not with Marqius Kern, grouped by its reason:", ""]
    lines = []
    for (_, title, kind, reason), by_lane in groups:
        n = max(len(x) for x in by_lane.values())
        if not title.startswith("\0"):
            who = ""
        else:
            title = title[1:]
            names = {"kern": "answering both APIs", "kern-9": "answering Gotenberg 9's API only"}
            who = " (Marqius Kern " + "; ".join(f"{names.get(p, p)}: {len(by_lane[p])}" for p in ("kern", "kern-9") if p in by_lane) + ")"
        items = [e for x in by_lane.values() for e in x]
        if kind:
            why = f"{KINDS[kind].capitalize()}. {reason}"
        else:
            said = next((e.get("error") or e.get("message") for e in items if e.get("error") or e.get("message")), "")
            why = f"`{items[0]['id']}`: reason not recorded yet." + (f" The test runner says: “{short(said, 240)}”" if said else "")
        lines.append(f"- **{title}**, {n} {'test' if n == 1 else 'tests'}{who}. {why}")
    if len(lines) > 12:
        total = sum(max(len(x) for x in g.values()) for _, g in groups)
        out += ["<details>", f"<summary>{len(lines)} reasons, {total} tests</summary>", ""] + lines + ["", "</details>"]
    else:
        out += lines
    return "\n".join(out)


def check_block(results, folder):
    repo = os.environ.get("REPOSITORY", "")
    if os.environ.get("ATTESTED") != "true" or not repo:
        return ""
    return "\n".join(["**Check these results.** Each run's files are attested by the run that made them. With the GitHub CLI, signed in:", "",
                      "```bash", f"git clone https://github.com/{repo}.git", f"cd {repo.split('/')[-1]}",
                      f"gh attestation verify {folder}/results.json -R {repo}", "```", "",
                      "It shows the workflow, the commit and the run that made the file."])


def headline(v):
    parts = []
    if v["kern_8_passed"] is not None:
        parts.append(f"{v['kern_8_passed']} of the {v['gotenberg_8_passed']} scenarios of Gotenberg {v['gotenberg_8']}'s own tests "
                     "that pass with Gotenberg")
    if v["kern_9_passed"] is not None:
        parts.append(f"{v['kern_9_passed']} of the {v['gotenberg_9_passed']} scenarios of Gotenberg {v['gotenberg_9']}'s own tests "
                     "that pass with Gotenberg"
                     + (f" ({v['kern_9_only_passed']} when it answers Gotenberg 9's API only)" if v["kern_9_only_passed"] is not None else ""))
    if v["clients_kern_passed"] is not None:
        parts.append(f"{v['clients_kern_passed']} of the {v['clients_gotenberg_passed']} client library and application tests that pass with Gotenberg")
    if not parts:
        return "This run could not compare the two programs: see the run."
    return "It passes " + "; ".join(parts) + "."


def render(template, values):
    def sub(m):
        name = m.group(1)
        if name not in values:
            raise KeyError(f"the template names {{{{{name}}}}}, which the scorer does not fill")
        return dash(values[name])
    text = re.sub(r"\{\{([a-z0-9_]+)\}\}", sub, template)
    return text


def block(results, folder):
    v = numbers(results)
    v.update({"kern_version": results["kern_version"], "date": results["date"], "run_url": results["run_url"] or "#",
              "page_gotenberg_8": f"{folder}/{page_name('gotenberg-8')}", "page_gotenberg_9": f"{folder}/{page_name('gotenberg-9')}",
              "clients_table": clients_table(results, folder), "differences": differences(results),
              "check": check_block(results, folder), "headline": headline(v)})
    template = (ROOT / "templates" / "scoreboard.md").read_text(encoding="utf-8")
    body = render(template, v).strip()
    body = re.sub(r"\n{3,}", "\n\n", body)
    return f"{START}\n\n{body}\n\n{END}"


def lane_title(prog, lanes):
    """A lane's name on a suite's page: Marqius Kern's lanes are told apart where the suite has two."""
    if prog == "kern" and "kern-9" in lanes:
        return "Marqius Kern, both APIs"
    return LANES.get(prog, prog)


def gotenberg_page(s, results):
    ver = s["suite"]
    tag = f"v{ver}"
    lanes = s["lanes"]
    out = [f"# Gotenberg {ver}'s own integration tests: Gotenberg {ver} and Marqius Kern {results['kern_version']}", "",
           f"Run of {results['date']} on GitHub's Ubuntu 24.04 machines: {results['run_url'] or '(no run address)'}", "",
           f"The suite is Gotenberg's own ([test/integration at {tag}]({SUITE_REPO}/tree/{tag}/test/integration)), run unchanged. "
           "Each program is tagged on its machine under the name the suite starts, `gotenberg/<repository>:<version>`. "
           "A scenario that fails is run again by the suite itself, up to three times; it counts as passed if a run passes.", "",
           "## The programs", "", "| Program | Image tested | As the suite starts it | Variables added | Says it is (GET /version) |",
           "|---|---|---|---|---|"]
    for prog, lane in lanes.items():
        im = lane["image"]
        out.append(f"| {lane_title(prog, lanes)} | `{im['digest'] or im['given']}` | `{im['tested_as'] or '–'}` | {('`' + im['env'] + '`') if im['env'] else '–'} | {im['reports'] or '–'} |")
    out += ["", "## Results", "", "| Program | Scenarios | Passed | Failed | Passed on a retry | Undefined or pending | Machines without results |",
            "|---|--:|--:|--:|--:|--:|---|"]
    for prog, lane in lanes.items():
        miss = ", ".join(f"{m['shard']} ({m['why']})" for m in lane["missing"]) or "–"
        out.append(f"| {lane_title(prog, lanes)} | {lane['scenarios']} | {lane['passed']} | {len(lane['failed'])} | {len(lane['retried'])} | {lane['other']} | {miss} |")
    notes = sorted({n for lane in lanes.values() for n in lane["notes"]})
    if notes:
        out += ["", "Notes: " + "; ".join(notes) + "."]
    files = sorted({u for lane in lanes.values() for u in lane["by_file"]})
    if files:
        progs = list(lanes)
        out += ["", "## By feature file", "", "| Feature file | Scenarios | " + " | ".join(f"{lane_title(p, lanes)} passed" for p in progs) + " |",
                "|---|--:|" + "--:|" * len(progs)]
        for u in files:
            n = next((lanes[p]["by_file"][u]["scenarios"] for p in progs if u in lanes[p]["by_file"]), 0)
            cells = []
            for p in progs:
                bf = lanes[p]["by_file"].get(u)
                cells.append(str(bf["scenarios"] - bf["failed"]) if bf else "–")
            name = u.rsplit("/", 1)[-1]
            out.append(f"| [{name}]({SUITE_REPO}/blob/{tag}/test/integration/{u}) | {n} | " + " | ".join(cells) + " |")
    for prog, lane in lanes.items():
        c = lane.get("compare")
        if not c:
            continue
        who = lane_title(prog, lanes)
        out += ["", f"## Passed with Gotenberg, not with {who} ({len(c['lost']) + c['lost_unnamed']})", ""]
        if c["shards"] != c["of_shards"]:
            out += [f"Compared on {c['shards']} of {c['of_shards']} machines: the others have no results from one of the programs.", ""]
        if c["lost"]:
            out += ["| Scenario | What the suite says | Why |", "|---|---|---|"]
            for e in sorted(c["lost"], key=lambda x: (x["file"], x["line"])):
                kn = e.get("known")
                why = f"{KINDS[kn['kind']].capitalize()}: {kn['reason']}" if kn else "Not recorded yet."
                link = f"[{e['file'].rsplit('/', 1)[-1]}:{e['line']}]({SUITE_REPO}/blob/{tag}/test/integration/{e['file']}#L{e['line']})"
                out.append(f"| {link} {e['name']} | {cell(e.get('error') or e.get('step'))} | {cell(why)} |")
        elif not c["lost_unnamed"]:
            out.append("None.")
        if c["lost_unnamed"]:
            out += ["", f"{c['lost_unnamed']} more scenarios were undefined or pending with Marqius Kern only (Godog does not list them by name)."]
        if c["both_failed"]:
            out += ["", f"Failed with both programs, not counted ({len(c['both_failed'])}): "
                    + "; ".join(f"{e['id']}" for e in c["both_failed"]) + "."]
        if c["gained"]:
            out += ["", f"Passed with Marqius Kern, not with Gotenberg ({len(c['gained'])}): "
                    + "; ".join(f"{e['id']}" for e in c["gained"]) + "."]
    retried = [(p, e) for p, lane in lanes.items() for e in lane["retried"]]
    if retried:
        out += ["", "## Passed on the suite's own retry", ""]
        out += [f"- {lane_title(p, lanes)}: {e['id']}" for p, e in retried]
    out += ["", "## The machines", "", "| Program | Machine | Seconds |", "|---|---|--:|"]
    for prog, lane in lanes.items():
        for sh, sec in lane["seconds"].items():
            out.append(f"| {lane_title(prog, lanes)} | {sh} | {dash(sec)} |")
    return "\n".join(out) + "\n"


def cell(text):
    return (text or "").replace("|", "/").replace("\n", " ")


def client_page(s, results):
    t, c = s["suite"], s["compare"]
    out = [f"# {t.get('name', s['key'])}: its own tests against Gotenberg and Marqius Kern {results['kern_version']}", "",
           f"Run of {results['date']} on GitHub's Ubuntu 24.04 machines: {results['run_url'] or '(no run address)'}", ""]
    if t.get("repo"):
        out += [f"The suite: [{t['repo']} at {t['ref']}](https://github.com/{t['repo']}/tree/{t['commit']}) (commit `{t['commit'][:12]}`), "
                f"run as its own CI runs it: {t.get('runs') or 'see its recipe'}." + (f" Where this differs from its CI: {t['differs']}." if t.get("differs") else ""), ""]
    out += ["| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |",
            "|---|---|---|---|--:|--:|--:|--:|--:|"]
    for prog, x in s["sides"].items():
        im = x["image"]
        if not x["ran"]:
            out.append(f"| {LANES.get(prog, prog)} | `{im['digest'] or im['given']}` | {('`' + im['env'] + '`') if im['env'] else '–'} | did not run: {x['why']} | | | | | {dash(x['seconds'])} |")
            continue
        out.append(f"| {LANES.get(prog, prog)} | `{im['digest'] or im['given']}` | {('`' + im['env'] + '`') if im['env'] else '–'} | {', '.join(x['reports'])} "
                   f"| {x['tests']} | {x['passed']} | {x['failed']} | {x['skipped']} | {dash(x['seconds'])} |")
    if not c:
        out += ["", "Not compared: one of the programs has no results from its machine."]
        return "\n".join(out) + "\n"
    out += ["", f"Of the {c['gotenberg_passed']} tests that pass with Gotenberg, {c['kern_passed']} pass with Marqius Kern.", "",
            f"## Passed with Gotenberg, not with Marqius Kern ({len(c['lost'])})", ""]
    if c["lost"]:
        out += ["| Test | Marqius Kern | What the test runner says | Why |", "|---|---|---|---|"]
        for e in c["lost"]:
            kn = e.get("known")
            why = f"{KINDS[kn['kind']].capitalize()}: {kn['reason']}" if kn else "Not recorded yet."
            out.append(f"| `{cell(e['id'])}` | {e['status']} | {cell(short(e['message'], 300))} | {cell(why)} |")
    else:
        out.append("None.")
    if c["both_failed"]:
        out += ["", f"## Failed with both programs, not counted ({len(c['both_failed'])})", ""]
        out += [f"- `{cell(e['id'])}`: {cell(short(e['message'], 200))}" for e in c["both_failed"]]
    if c["gained"]:
        out += ["", f"## Passed with Marqius Kern, not with Gotenberg ({len(c['gained'])})", ""]
        out += [f"- `{cell(e['id'])}` (Gotenberg: {e['gotenberg']})" for e in c["gained"]]
    return "\n".join(out) + "\n"


def summary_text(results):
    folder = f"results/marqius-kern-{results['kern_version']}"
    return block(results, folder).replace(START, "").replace(END, "").strip() + "\n"


def newest_on_file():
    best = None
    for p in (ROOT / "results").glob("marqius-kern-*/results.json"):
        d = json.loads(p.read_text(encoding="utf-8"))
        run = re.search(r"/runs/(\d+)", d.get("run_url", ""))
        k = (vkey(d.get("kern_version")), int(run.group(1)) if run else 0)
        if best is None or k > best[0]:
            best = (k, d, p.parent)
    return (best[1], best[2]) if best else (None, None)


def history_row(results):
    v = numbers(results)
    cols = ["date", "marqius-kern", "gotenberg 8", "tests 8", "gotenberg 8 passed", "marqius-kern 8 passed",
            "gotenberg 9", "tests 9", "gotenberg 9 passed", "marqius-kern 9 passed", "marqius-kern 9-only passed",
            "client tests", "clients gotenberg passed", "clients marqius-kern passed", "run"]
    vals = [results["date"], results["kern_version"], v["gotenberg_8"], v["tests_8"], v["gotenberg_8_passed"], v["kern_8_passed"],
            v["gotenberg_9"], v["tests_9"], v["gotenberg_9_passed"], v["kern_9_passed"], v["kern_9_only_passed"],
            v["clients_tests"], v["clients_gotenberg_passed"], v["clients_kern_passed"], results["run_url"]]
    return "\t".join(cols), "\t".join(dash(x) for x in vals)


def file_run(results, message=None, subjects=None):
    """Files RESULTS under results/, rewrites the README's table, and lists what it wrote."""
    v = results["kern_version"]
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", v):
        raise SystemExit(f"cannot file: the Marqius Kern version is '{v}'")
    dest = ROOT / "results" / f"marqius-kern-{v}"
    dest.mkdir(parents=True, exist_ok=True)
    written = []
    data = json.loads(json.dumps(results, default=str))
    p = dest / "results.json"
    p.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    written.append(p)
    for s in results["suites"]:
        p = dest / page_name(s["key"])
        p.write_text(gotenberg_page(s, results) if s["kind"] == "gotenberg" else client_page(s, results), encoding="utf-8")
        written.append(p)
    hist = ROOT / "results" / "history.tsv"
    head, row = history_row(results)
    rows = hist.read_text(encoding="utf-8").splitlines() if hist.exists() else [head]
    rows.append(row)
    hist.write_text("\n".join(rows) + "\n", encoding="utf-8")
    written.append(hist)
    rewrite_readme()
    if message:
        Path(message).write_text(f"Results for Marqius Kern {v} [skip ci]\n\nFrom {results['run_url']}\n", encoding="utf-8")
    if subjects:
        Path(subjects).write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT).as_posix()}\n"
                                          for p in written), encoding="utf-8")
    return written


def rewrite_readme():
    data, folder = newest_on_file()
    if not data:
        return False
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    if START not in text or END not in text:
        raise SystemExit("README.md has no scoreboard markers")
    new = block(data, folder.relative_to(ROOT).as_posix())
    readme.write_text(text[: text.index(START)] + new + text[text.index(END) + len(END):], encoding="utf-8")
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("artifacts")
    ap.add_argument("--json", help="write the run's results here")
    ap.add_argument("--summary", help="append the scoreboard to this file (GitHub's step summary)")
    ap.add_argument("--file", action="store_true", help="file the run under results/ and rewrite the README's table")
    ap.add_argument("--message", help="with --file: write the commit message here")
    ap.add_argument("--subjects", help="with --file: write the SHA-256 of each file written, for the attestation")
    a = ap.parse_args()
    results = build(a.artifacts)
    if not results["suites"]:
        raise SystemExit(f"no job results under {a.artifacts}")
    if a.json:
        Path(a.json).write_text(json.dumps(json.loads(json.dumps(results, default=str)), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    text = summary_text(results)
    if a.summary:
        with open(a.summary, "a", encoding="utf-8") as f:
            f.write(text)
    if a.file:
        lacks = complete(results)
        if lacks:
            print("filed with parts that have no results from their machine: " + ", ".join(lacks), file=sys.stderr)
        for p in file_run(results, a.message, a.subjects):
            print(f"wrote {p.relative_to(ROOT)}")
    if not a.summary and not a.file:
        print(text)


if __name__ == "__main__":
    main()
