#!/usr/bin/env python3
"""Gotenberg's own integration suite, split so that several machines can run it at once, each
scenario on exactly one machine. Standard library only.

    python3 scripts/shards.py FEATURES K/N [--tags EXPR] [--scenarios FILE] [--apply]

FEATURES is the suite's folder of feature files (test/integration/features). The files are split
into N groups by weight, the scenarios each holds as Godog runs them (a Scenario Outline once for
each example row): the heaviest file first, each to the lightest group, ties to the lower group.
Every machine computes the same groups from the same files. The command prints the files of group K.

    --tags EXPR      count only the scenarios Godog's tag filter selects (the suite's --tags flag)
    --scenarios FILE write the scenarios group K runs: file, line, example row, name, tags (TSV)
    --apply          remove the other groups' files from FEATURES, so that the suite, run as usual,
                     runs group K only. Nothing else in the suite changes.

Splitting by file, not by tag, is what keeps each scenario on one machine: some scenarios carry the
tags of two feature files.
"""
import argparse
import re
import sys
from pathlib import Path

KEYWORD = re.compile(r"^(Feature|Rule|Background|Scenario Outline|Scenario Template|Scenario|Example|Examples|Scenarios):\s*(.*)$")


def parse(text, uri):
    """The scenarios of one feature file as Godog runs them: a list of dicts with file, line (the
    Scenario's line, as Godog prints it), row (an example row's line, or 0), name (an outline's
    placeholders filled from its row) and tags (the feature's, the rule's, the scenario's and the
    examples' tags, without '@')."""
    out = []
    feature_tags, rule_tags, pending = [], [], []
    current = None          # the scenario being read
    examples = None         # the examples block being read: {"tags", "header"}
    doc = None              # the delimiter of the doc string being read
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if doc is not None:
            if line.startswith(doc):
                doc = None
            continue
        if line.startswith('"""') or line.startswith("```"):
            doc = line[:3]
            continue
        if not line or line.startswith("#"):
            continue
        if line.startswith("@"):
            for tok in line.split():
                if tok.startswith("#"):
                    break
                if tok.startswith("@"):
                    pending.append(tok[1:])
            continue
        m = KEYWORD.match(line)
        if m:
            kind, name = m.group(1), m.group(2).strip()
            if kind == "Feature":
                feature_tags, pending, current, examples = pending, [], None, None
            elif kind == "Rule":
                rule_tags, pending, current, examples = pending, [], None, None
            elif kind == "Background":
                pending, current, examples = [], None, None
            elif kind in ("Scenario", "Example"):
                current = {"line": n, "name": name, "tags": feature_tags + rule_tags + pending, "outline": False}
                pending, examples = [], None
                out.append({"file": uri, "line": n, "row": 0, "name": name, "tags": current["tags"]})
            elif kind in ("Scenario Outline", "Scenario Template"):
                current = {"line": n, "name": name, "tags": feature_tags + rule_tags + pending, "outline": True}
                pending, examples = [], None
            elif kind in ("Examples", "Scenarios"):
                examples = {"tags": pending, "header": None} if current and current["outline"] else None
                pending = []
            continue
        if examples is not None and line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if examples["header"] is None:
                examples["header"] = cells
                continue
            name = current["name"]
            for h, v in zip(examples["header"], cells):
                name = name.replace(f"<{h}>", v)
            out.append({"file": uri, "line": current["line"], "row": n, "name": name,
                        "tags": current["tags"] + examples["tags"]})
    return out


def matches(expr, tags):
    """Godog's tag filter: ',' is or, '&&' is and, '~' is not; '@' is optional."""
    if not expr or not expr.strip():
        return True
    have = set(tags)
    ok = True
    for group in expr.split("&&"):
        any_ok = False
        for tag in group.split(","):
            tag = tag.strip().replace("@", "")
            if not tag:
                continue
            any_ok = tag in have or any_ok
            if tag.startswith("~"):
                any_ok = tag[1:] not in have or any_ok
        ok = ok and any_ok
    return ok


def load(features, tags=""):
    """{uri: [scenario, ...]} for every feature file under FEATURES, with the tag filter applied;
    uri as Godog prints it (features/<path>)."""
    root = Path(features)
    files = {}
    for p in sorted(root.rglob("*.feature")):
        uri = "features/" + p.relative_to(root).as_posix()
        files[uri] = [s for s in parse(p.read_text(encoding="utf-8"), uri) if matches(tags, s["tags"])]
    return files


def split(weights, n):
    """Groups of files, by weight: [[uri, ...], ...] (n groups). Heaviest first, to the lightest group."""
    groups = [[] for _ in range(n)]
    load_ = [0] * n
    for uri in sorted(weights, key=lambda u: (-weights[u], u)):
        i = min(range(n), key=lambda k: (load_[k], k))
        groups[i].append(uri)
        load_[i] += weights[uri]
    return [sorted(g) for g in groups]


def shard_of(text):
    m = re.fullmatch(r"(\d+)/(\d+)", text or "")
    if not m or not 1 <= int(m.group(1)) <= int(m.group(2)) <= 64:
        raise SystemExit(f"shard '{text}': expected K/N, 1 <= K <= N <= 64")
    return int(m.group(1)), int(m.group(2))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("features")
    ap.add_argument("shard", help="K/N")
    ap.add_argument("--tags", default="")
    ap.add_argument("--scenarios")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    k, n = shard_of(a.shard)
    files = load(a.features, a.tags)
    if not files:
        raise SystemExit(f"no feature files under {a.features}")
    mine = split({u: len(s) for u, s in files.items()}, n)[k - 1]
    if a.scenarios:
        with open(a.scenarios, "w", encoding="utf-8") as f:
            f.write("file\tline\trow\tname\ttags\n")
            for uri in mine:
                for s in files[uri]:
                    name = s["name"].replace("\t", " ")
                    f.write(f"{uri}\t{s['line']}\t{s['row'] or ''}\t{name}\t{' '.join(s['tags'])}\n")
    if a.apply:
        root = Path(a.features)
        for uri in files:
            if uri not in mine:
                (root / uri[len("features/"):]).unlink()
    for uri in mine:
        print(uri)
    total = sum(len(s) for s in files.values())
    print(f"group {k} of {n}: {len(mine)} of {len(files)} feature files, "
          f"{sum(len(files[u]) for u in mine)} of {total} scenarios", file=sys.stderr)


if __name__ == "__main__":
    main()
