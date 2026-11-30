#!/usr/bin/env python3
"""Writes a job's job.json: what it tested, on what, and how each step ended. scripts/score.py reads it.
Standard library only.

    python3 scripts/jobinfo.py OUT key=value...

The keys given (kind, key, suite, program, shard, image, tested_as, env, kern_version, tags) are kept as
they are. Read from OUT: steps.tsv (each step's exit status), exit.txt (the test runner's status and
seconds), versions.txt, machine.txt, reports.txt (what the image answered to GET /version) and
image-given.json / image-tested.json (what Docker says of the image). From the environment: RUN_URL and
the GitHub job's name, when the job runs on GitHub. On GitHub, STEPS ("setup=success image=failure ...")
adds the outcome of steps that ended before the script could record them.
"""
import json
import os
import sys
from pathlib import Path


def read(p):
    try:
        return Path(p).read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def inspect(p):
    try:
        data = json.loads(read(p) or "[]")
    except ValueError:
        return {}
    if not data:
        return {}
    d = data[0]
    labels = (d.get("Config") or {}).get("Labels") or {}
    return {"id": d.get("Id", ""), "repo_digests": d.get("RepoDigests") or [], "created": d.get("Created", ""),
            "architecture": d.get("Architecture", ""), "version_label": labels.get("org.opencontainers.image.version", "")}


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    job = {}
    for arg in sys.argv[2:]:
        k, _, v = arg.partition("=")
        job[k] = v
    steps = {}
    for line in read(out / "steps.tsv").splitlines():
        parts = line.split("\t")
        if len(parts) == 2:
            steps[parts[0]] = parts[1]
    for word in os.environ.get("STEPS", "").split():
        k, _, v = word.partition("=")
        if k and k not in steps and v and v != "success":
            steps[k] = v
    ex = read(out / "exit.txt").split()
    given, tested = inspect(out / "image-given.json"), inspect(out / "image-tested.json")
    digest = next((d for d in given.get("repo_digests", []) if job.get("image", "").split("@")[0].split(":")[0] in d),
                  (given.get("repo_digests") or [""])[0])
    image = {"given": job.pop("image", ""), "digest": digest, "id": given.get("id", ""), "tested_as": job.pop("tested_as", ""),
             "tested_id": tested.get("id", ""), "env": job.pop("env", ""), "reports": read(out / "reports.txt"),
             "version_label": given.get("version_label", ""), "created": given.get("created", ""),
             "architecture": given.get("architecture", "")}
    if job.get("program", "").startswith("kern") and not job.get("kern_version"):
        last = image["given"].split("@")[0].rsplit("/", 1)[-1]
        job["kern_version"] = image["version_label"] or (last.rsplit(":", 1)[-1] if ":" in last else "")
    job.update({"image": image, "steps": steps, "exit": int(ex[0]) if ex else None, "seconds": int(ex[1]) if len(ex) > 1 else None,
                "versions": read(out / "versions.txt"), "machine": read(out / "machine.txt"),
                "run_url": os.environ.get("RUN_URL", ""), "github_job": os.environ.get("JOB_TITLE", "")})
    (out / "job.json").write_text(json.dumps(job, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    bad = [f"{k} {v}" for k, v in steps.items() if v not in ("0", "success")]
    print(f"{out / 'job.json'}: {job.get('key')} {job.get('program')} {job.get('shard', '')}"
          + (f"; steps that did not succeed: {', '.join(bad)}" if bad else ""), file=sys.stderr)


if __name__ == "__main__":
    main()
