#!/bin/bash
# Gotenberg's own integration tests, at one of its releases, against one image: Gotenberg itself, or
# marqius-kern. The suite's code is not changed. It starts the image gotenberg/<repository>:<version>
# that its flags name, so the image under test is tagged under that name on this machine only; nothing
# is pushed anywhere.
#
#   scripts/gotenberg-suite.sh SUITE PROGRAM IMAGE OUT [SHARD]
#
#   SUITE    the Gotenberg release whose own tests run: 8.40.0 or 9.10.3 (a tag of gotenberg/gotenberg)
#   PROGRAM  gotenberg   Gotenberg itself, as published
#            kern        marqius-kern; for a 9.x suite, reporting 9.10.3 (KERN_GOTENBERG_VERSION=9.10.3),
#                        so that a request that says nothing of its version is answered as Gotenberg 9
#                        answers it, while it still answers Gotenberg 8's API
#            kern-9      marqius-kern answering Gotenberg 9's API only (KERN_API=9), as Gotenberg 9 does
#   IMAGE    the image under test, by name, tag or digest: from its registry, or already on this machine
#            (a local build of marqius-kern, say)
#   OUT      the folder for the results (made if missing)
#   SHARD    K/N: the K-th of N groups of feature files (default 1/1, every file). Together the N
#            groups run every scenario once (scripts/shards.py says how they are made)
#
# Environment, all optional:
#   ONLY=setup|image|run|report   one step only (the workflows run each as a step of its own);
#                                 by default all four, in that order
#   TAGS            Godog's tag filter, as the suite's --tags flag takes it (default: every scenario)
#   IMAGE_ENV       "NAME=value ..." baked into a copy of IMAGE (default: as PROGRAM says above)
#   TOOLS_IMAGE     the suite's helper image for 8.x (default gotenberg/integration-tools:latest)
#   KERN_REPORTS    the Gotenberg 9 version marqius-kern reports for a 9.x suite (default 9.10.3)
#   KERN_VERSION    marqius-kern's own version, for the report (default: the image's label, if any)
#   CONCURRENCY     scenarios at once, for a 9.x suite (default 4)
#   GO_VERSION      the Go that builds the suite (default 1.27.3 for 8.x, 1.27.4 for 9.x)
#   WORK            where the suite and Go go (default ${RUNNER_TEMP:-$HOME}/gotenberg-compatibility/suite)
#
# What OUT holds afterwards: job.json (what ran, where, and how each step ended: scripts/score.py reads
# it), godog.log.gz (the suite's whole output, colours removed), summary.txt (Godog's totals for each
# run and retry), failed.txt (the scenarios that failed, with their step and error), tail.txt (the last
# lines), scenarios.tsv (every scenario this group runs), versions.txt, machine.txt, image-*.json.
set -u
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
# shellcheck source=common.sh
. "$HERE/common.sh"

[ $# -ge 4 ] || { sed -n '2,20p' "$0" >&2; exit 2; }
SUITE=${1#v} PROGRAM=$2 IMAGE=$3 OUT=$4 SHARD=${5:-1/1}
[[ $SUITE =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || die "SUITE '$SUITE': expected a Gotenberg version such as 8.40.0"
[[ $SHARD =~ ^[0-9]+/[0-9]+$ ]] || die "SHARD '$SHARD': expected K/N"
MAJOR=${SUITE%%.*}
REF=v$SUITE
case $PROGRAM in
gotenberg) REPO=gotenberg DEFAULT_ENV="" ;;
kern) REPO=marqius-kern DEFAULT_ENV="" ;;
kern-9) REPO=marqius-kern-9 DEFAULT_ENV="KERN_API=9" ;;
*) die "PROGRAM '$PROGRAM': expected gotenberg, kern or kern-9" ;;
esac
if [ "$MAJOR" -ge 9 ] && [ "$PROGRAM" != gotenberg ]; then
    DEFAULT_ENV="$DEFAULT_ENV KERN_GOTENBERG_VERSION=${KERN_REPORTS:-9.10.3}"
fi
[ "$PROGRAM" = kern-9 ] && [ "$MAJOR" -lt 9 ] && die "kern-9 answers Gotenberg 9's API only: run it with a 9.x suite"
ENV_VARS=${IMAGE_ENV-$DEFAULT_ENV}
ENV_VARS=$(echo "$ENV_VARS" | xargs)
[ "$PROGRAM" = gotenberg ] && [ -n "$ENV_VARS" ] && die "Gotenberg is tested as published: no IMAGE_ENV"
TESTED=gotenberg/$REPO:$SUITE
case $MAJOR in
8) GO=${GO_VERSION:-1.27.3} ;;
*) GO=${GO_VERSION:-1.27.4} ;;
esac
WORK=${WORK:-${RUNNER_TEMP:-$HOME}/gotenberg-compatibility/suite}
SRC=$WORK/gotenberg-$REF
BIN=$WORK/integration-$REF.test
export PATH="$WORK/go-$GO/bin:$PATH" GOPATH="$WORK/gopath" GOMODCACHE="$WORK/gopath/pkg/mod" GOCACHE="$WORK/gocache" GOFLAGS=-mod=mod
mkdir -p "$OUT" "$WORK"
OUT=$(cd "$OUT" && pwd)

step_setup() {
    need git git && need curl curl && need python3 python3 || return 1
    docker info > /dev/null 2>&1 || { say "Docker does not answer here"; return 1; }
    machine "$OUT"
    if ! "$WORK/go-$GO/bin/go" version 2> /dev/null | grep -q "go$GO "; then
        local tgz="go$GO.linux-$(arch).tar.gz" sum
        say "Go $GO"
        retry 3 curl -fsSL -o "$WORK/$tgz" "https://dl.google.com/go/$tgz" || return 1
        sum=$(curl -fsSL "https://dl.google.com/go/$tgz.sha256") || return 1
        echo "$sum  $WORK/$tgz" | sha256sum -c --quiet - || { say "Go $GO: its SHA-256 does not match"; return 1; }
        rm -rf "$WORK/go-$GO" && mkdir -p "$WORK/go-$GO" && tar -xzf "$WORK/$tgz" -C "$WORK/go-$GO" --strip-components=1 && rm -f "$WORK/$tgz" || return 1
    fi
    go version > "$OUT/versions.txt"
    if [ ! -d "$SRC/.git" ]; then
        say "Gotenberg's suite at $REF"
        retry 3 git clone -q --depth 1 --branch "$REF" https://github.com/gotenberg/gotenberg.git "$SRC" || return 1
    fi
    echo "suite: gotenberg/gotenberg $REF ($(git -C "$SRC" rev-parse HEAD))" >> "$OUT/versions.txt"
    # every feature file back, then this group's only
    git -C "$SRC" checkout -q -- test/integration/features || return 1
    python3 "$HERE/shards.py" "$SRC/test/integration/features" "$SHARD" --tags "${TAGS:-}" \
        --scenarios "$OUT/scenarios.tsv" --apply > "$OUT/feature-files.txt" || return 1
    say "$(wc -l < "$OUT/feature-files.txt" | tr -d ' ') feature files in group $SHARD"
    if [ ! -x "$BIN" ]; then
        say "the suite's test program"
        (cd "$SRC" && retry 3 go mod download) || return 1
        (cd "$SRC" && go test -tags=integration -c -o "$BIN" ./test/integration) || return 1
    fi
}

step_image() {
    image_ready "$IMAGE" || { say "cannot get the image $IMAGE"; return 1; }
    image_json "$IMAGE" "$OUT/image-given.json"
    image_as "$IMAGE" "$TESTED" "$ENV_VARS" || { say "cannot make $TESTED from $IMAGE"; return 1; }
    image_json "$TESTED" "$OUT/image-tested.json"
    if [ "$MAJOR" = 8 ]; then
        # the suite's own helper image, which checks the PDFs (Gotenberg's suite 8.x pulls it by this name)
        local tools=${TOOLS_IMAGE:-gotenberg/integration-tools:latest}
        image_ready "$tools" || { say "cannot get $tools"; return 1; }
        [ "$tools" = gotenberg/integration-tools:latest ] || docker tag "$tools" gotenberg/integration-tools:latest || return 1
        echo "tools: $tools" >> "$OUT/versions.txt"
    fi
    probe "$TESTED" > "$OUT/reports.txt"
    say "$TESTED (from $IMAGE${ENV_VARS:+, with $ENV_VARS}) answers GET /version with: $(cat "$OUT/reports.txt")"
}

step_run() {
    [ -x "$BIN" ] || { say "the suite's setup did not finish"; return 1; }
    local args=(--gotenberg-docker-repository="$REPO" --gotenberg-version="$SUITE") s t0
    [ -n "${TAGS:-}" ] && args+=(--tags="$TAGS")
    [ "$MAJOR" -ge 9 ] && args+=(--concurrency="${CONCURRENCY:-4}")
    t0=$(date +%s)
    say "Gotenberg $SUITE's suite against $TESTED: ${args[*]}"
    (cd "$SRC/test/integration" && timeout -s INT -k 60 45m "$BIN" -test.timeout 44m -test.v "${args[@]}") > "$WORK/godog.raw" 2>&1
    s=$?
    echo "$s $(($(date +%s) - t0))" > "$OUT/exit.txt"
    sed 's/\x1b\[[0-9;]*[A-Za-z]//g' "$WORK/godog.raw" > "$WORK/godog.log"
    gzip -c "$WORK/godog.log" > "$OUT/godog.log.gz"
    grep -E '^([0-9]+ scenarios? |[0-9]+ steps? |No scenarios|--- [0-9]+ scenario)' "$WORK/godog.log" > "$OUT/summary.txt"
    awk '/^--- Failed steps:/ { on = 1 } on { print } /^[0-9]+ scenarios? / { on = 0 }' "$WORK/godog.log" > "$OUT/failed.txt"
    tail -80 "$WORK/godog.log" > "$OUT/tail.txt"
    cat "$OUT/summary.txt" >&2
    # the suite's own verdict is in its output; the job goes on to report it whatever it was
    return 0
}

step_report() {
    python3 "$HERE/jobinfo.py" "$OUT" kind=gotenberg "key=gotenberg-$MAJOR" "suite=$SUITE" "program=$PROGRAM" \
        "shard=$SHARD" "image=$IMAGE" "tested_as=$TESTED" "env=$ENV_VARS" "kern_version=${KERN_VERSION:-}" "tags=${TAGS:-}"
}

run_step() {
    local name=$1 s
    "step_$name"
    s=$?
    [ "$name" = report ] || record "$OUT" "$name" "$s"
    return $s
}

case ${ONLY:-all} in
setup | image | run | report) run_step "$ONLY" ;;
all)
    run_step setup && run_step image && run_step run
    s=$?
    run_step report
    exit $s
    ;;
*) die "ONLY='$ONLY': expected setup, image, run or report" ;;
esac
