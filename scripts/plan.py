#!/usr/bin/env python3
"""Decides what a run tests, and pins every image by its digest, so that every machine of the run tests
the same bytes. Writes GitHub's step outputs (key=value lines). Standard library only.

    python3 scripts/plan.py images  >> "$GITHUB_OUTPUT"
    python3 scripts/plan.py clients >> "$GITHUB_OUTPUT"

Read from the environment (the workflow's inputs; each may be empty):
    EVENT                    the event that started the run (schedule: plan only, and start the run by hand)
    INPUT_KERN               marqius-kern's version (0.12.19), another tag, a full image reference, or empty
                             for the latest version on the registry
    INPUT_KERN_IMAGE         an image already pinned by digest (from the run that called this one)
    INPUT_GOTENBERG8, INPUT_GOTENBERG8_IMAGE, INPUT_GOTENBERG9, INPUT_GOTENBERG9_IMAGE, INPUT_TOOLS_IMAGE
                             the same for Gotenberg 8, Gotenberg 9 and the 8.x suite's helper image
    INPUT_SUITES             client suites to run, separated by spaces (clients only; empty: all)
    KERN_REPOSITORY          marqius-kern's repository on Docker Hub (default marqius/kern)
    PART                     gotenberg-8, gotenberg-9, clients or all: which images to pin (default all)

The images are pinned through Docker Hub's registry API (a HEAD request for each tag's digest, which
Docker Hub does not count as a pull); nothing is downloaded.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = "https://registry-1.docker.io"
TOKEN = "https://auth.docker.io/token?service=registry.docker.io&scope=repository:{repo}:pull"
ACCEPT = ", ".join(["application/vnd.oci.image.index.v1+json", "application/vnd.docker.distribution.manifest.list.v2+json",
                    "application/vnd.oci.image.manifest.v1+json", "application/vnd.docker.distribution.manifest.v2+json"])
VERSION = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")
TAG = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9._-]{0,127}$")
PINNED = re.compile(r"^[a-z0-9]+(?:[._/-][a-z0-9]+)*@sha256:[0-9a-f]{64}$")
REF = re.compile(r"^[a-z0-9]+(?:[._/:-][a-z0-9]+)*(?::[A-Za-z0-9_][A-Za-z0-9._-]{0,127})?(?:@sha256:[0-9a-f]{64})?$")


class Registry:
    """Docker Hub's registry, anonymously: a token per repository, a HEAD per digest."""

    def __init__(self):
        self.tokens = {}

    def _open(self, req):
        last = None
        for _ in range(4):
            try:
                return urllib.request.urlopen(req, timeout=30)
            except urllib.error.HTTPError as e:
                if e.code in (401, 403, 404):
                    raise
                last = e
            except OSError as e:
                last = e
        raise SystemExit(f"cannot reach {req.full_url}: {last}")

    def token(self, repo):
        if repo not in self.tokens:
            with self._open(urllib.request.Request(TOKEN.format(repo=repo), headers={"User-Agent": "gotenberg-compatibility"})) as r:
                self.tokens[repo] = json.load(r)["token"]
        return self.tokens[repo]

    def digest(self, repo, ref):
        req = urllib.request.Request(f"{REGISTRY}/v2/{repo}/manifests/{ref}", method="HEAD",
                                     headers={"Accept": ACCEPT, "Authorization": f"Bearer {self.token(repo)}",
                                              "User-Agent": "gotenberg-compatibility"})
        try:
            with self._open(req) as r:
                d = r.headers.get("Docker-Content-Digest", "")
        except urllib.error.HTTPError as e:
            raise SystemExit(f"{repo}:{ref}: the registry answers {e.code}" + (" (no such tag)" if e.code == 404 else ""))
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", d):
            raise SystemExit(f"{repo}:{ref}: the registry gave no digest")
        return d

    def tags(self, repo):
        out, url = [], f"{REGISTRY}/v2/{repo}/tags/list?n=1000"
        while url:
            req = urllib.request.Request(url, headers={"Authorization": f"Bearer {self.token(repo)}", "User-Agent": "gotenberg-compatibility"})
            with self._open(req) as r:
                out += json.load(r).get("tags") or []
                link = r.headers.get("Link", "")
            m = re.search(r"<([^>]+)>;\s*rel=\"next\"", link)
            url = (REGISTRY + m.group(1)) if m and m.group(1).startswith("/") else (m.group(1) if m else "")
        return out


def vkey(v):
    m = VERSION.match(v)
    return tuple(int(x) for x in m.groups()) if m else None


def latest(tags, digest_of):
    """The version the tag 'latest' points at: the highest X.Y.Z tag with latest's digest (the highest
    X.Y.Z when 'latest' is missing). DIGEST_OF(tag) gives a tag's digest."""
    versions = sorted((t for t in tags if vkey(t) and not t.startswith("v")), key=vkey, reverse=True)
    if not versions:
        raise SystemExit("the repository has no X.Y.Z tag")
    if "latest" not in tags:
        return versions[0]
    want = digest_of("latest")
    for v in versions[:10]:
        if digest_of(v) == want:
            return v
    print(f"warning: 'latest' matches none of the ten highest versions; testing {versions[0]}", file=sys.stderr)
    return versions[0]


def split_ref(ref):
    """(repository as the registry names it, tag or None, digest or None) of an image reference."""
    digest = None
    if "@" in ref:
        ref, digest = ref.split("@", 1)
    tag = None
    last = ref.rsplit("/", 1)[-1]
    if ":" in last:
        ref, tag = ref.rsplit(":", 1)
    for prefix in ("docker.io/", "index.docker.io/", "registry-1.docker.io/"):
        if ref.startswith(prefix):
            ref = ref[len(prefix):]
    if "/" not in ref:
        ref = "library/" + ref
    return ref, tag, digest


def pin_kern(given, pinned, repo, reg):
    """(version, image pinned by digest) for Marqius Kern."""
    given = (given or "").strip()
    pinned = (pinned or "").strip()
    if pinned:
        if not PINNED.match(pinned):
            raise SystemExit(f"kern image '{pinned}' is not pinned by a digest")
        return (given or "unknown").lstrip("v"), pinned
    if not given or given == "latest":
        v = latest(reg.tags(repo), lambda t: reg.digest(repo, t))
        return v, f"{repo}@{reg.digest(repo, v)}"
    if "/" in given or "@" in given:
        if not REF.match(given):
            raise SystemExit(f"kern '{given}' is not an image reference")
        r, tag, digest = split_ref(given)
        if r.startswith("library/") or "." in r.split("/")[0]:
            raise SystemExit(f"kern '{given}': only an image on Docker Hub can be pinned here")
        digest = digest or reg.digest(r, tag or "latest")
        return (tag or "unknown").lstrip("v"), f"{r}@{digest}"
    if not TAG.match(given):
        raise SystemExit(f"kern '{given}' is neither a version nor a tag")
    tag = given[1:] if VERSION.match(given) and given.startswith("v") else given
    return tag, f"{repo}@{reg.digest(repo, tag)}"


def pin_gotenberg(given, pinned, major, reg):
    """(version, image pinned by digest) for Gotenberg MAJOR.x."""
    given = (given or "").strip().lstrip("v")
    m = VERSION.match(given)
    if not m or int(m.group(1)) != major:
        raise SystemExit(f"Gotenberg {major}: '{given}' is not a {major}.x.y version")
    pinned = (pinned or "").strip()
    if pinned:
        if not PINNED.match(pinned) or not pinned.startswith("gotenberg/gotenberg@"):
            raise SystemExit(f"Gotenberg image '{pinned}' is not gotenberg/gotenberg pinned by a digest")
        return given, pinned
    return given, f"gotenberg/gotenberg@{reg.digest('gotenberg/gotenberg', given)}"


def pin_tools(pinned, reg):
    pinned = (pinned or "").strip()
    if pinned:
        if not PINNED.match(pinned) or not pinned.startswith("gotenberg/integration-tools@"):
            raise SystemExit(f"tools image '{pinned}' is not gotenberg/integration-tools pinned by a digest")
        return pinned
    return f"gotenberg/integration-tools@{reg.digest('gotenberg/integration-tools', 'latest')}"


def suites(path=None):
    rows = []
    for line in Path(path or ROOT / "suites.tsv").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            c = line.split("\t")
            rows.append({"suite": c[0], "name": c[1], "ref": c[4], "gotenberg": c[7]})
    return rows


def clients_matrix(rows, wanted, kern_version, kern_image, gotenberg_images):
    """The matrix of client suite x program: [{suite, program, image, title}, ...]."""
    known = [r["suite"] for r in rows]
    for w in wanted:
        if w not in known:
            raise SystemExit(f"unknown suite '{w}': {' '.join(known)}")
    out = []
    for r in rows:
        if wanted and r["suite"] not in wanted:
            continue
        out.append({"suite": r["suite"], "program": "gotenberg", "image": gotenberg_images[r["gotenberg"]],
                    "title": f"{r['name']} {r['ref'].lstrip('vV')} · Gotenberg {r['gotenberg']}"})
        out.append({"suite": r["suite"], "program": "kern", "image": kern_image,
                    "title": f"{r['name']} {r['ref'].lstrip('vV')} · Marqius Kern {kern_version}"})
    return out


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("images", "clients"):
        raise SystemExit(__doc__)
    env = os.environ
    part = env.get("PART") or "all"
    reg = Registry()
    repo = (env.get("KERN_REPOSITORY") or "marqius/kern").strip()
    if not re.fullmatch(r"[a-z0-9]+(?:[._-][a-z0-9]+)*/[a-z0-9]+(?:[._-][a-z0-9]+)*", repo):
        raise SystemExit(f"KERN_REPOSITORY '{repo}' is not a Docker Hub repository")
    out = {"run": "false" if env.get("EVENT") == "schedule" else "true"}
    out["kern"], out["kern_image"] = pin_kern(env.get("INPUT_KERN"), env.get("INPUT_KERN_IMAGE"), repo, reg)
    if part in ("all", "gotenberg-8"):
        out["gotenberg8"], out["gotenberg8_image"] = pin_gotenberg(env.get("INPUT_GOTENBERG8") or "8.40.0", env.get("INPUT_GOTENBERG8_IMAGE"), 8, reg)
        out["tools_image"] = pin_tools(env.get("INPUT_TOOLS_IMAGE"), reg)
    if part in ("all", "gotenberg-9"):
        out["gotenberg9"], out["gotenberg9_image"] = pin_gotenberg(env.get("INPUT_GOTENBERG9") or "9.10.3", env.get("INPUT_GOTENBERG9_IMAGE"), 9, reg)
    if sys.argv[1] == "clients":
        rows = suites()
        bars = {}
        for b in sorted({r["gotenberg"] for r in rows}):
            bars[b] = pin_gotenberg(b, "", int(b.split(".")[0]), reg)[1]
        matrix = clients_matrix(rows, (env.get("INPUT_SUITES") or "").split(), out["kern"], out["kern_image"], bars)
        out["matrix"] = json.dumps(matrix, separators=(",", ":"))
        out["gotenberg_images"] = json.dumps(bars, separators=(",", ":"))
    for k, v in out.items():
        print(f"{k}={v}")
    shown = {k: v for k, v in out.items() if k != "matrix"}
    print("plan: " + ", ".join(f"{k} {v}" for k, v in shown.items()), file=sys.stderr)


if __name__ == "__main__":
    main()
