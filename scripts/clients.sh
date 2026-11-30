#!/bin/bash
# A client library's or application's own test suite, run as its own CI runs it, against one program:
# Gotenberg or marqius-kern. Both programs get the same suite, commands and settings; only the image
# differs. The program is started as the suite's CI starts it (its image name, command, variables and
# health check).
#
#   scripts/clients.sh SUITE PROGRAM IMAGE OUT
#
#   SUITE    a suite of suites.tsv: sharp sharp9 lpdf paper pyc goc kot spring rust swift solid ishelf hay
#   PROGRAM  gotenberg | kern
#   IMAGE    the program's image, by name, tag or digest, from its registry or already on this machine.
#            For Gotenberg, "-" means the release suites.tsv names for the suite (gotenberg/gotenberg:X)
#   OUT      the folder for the results (made if missing)
#
# Environment, all optional:
#   ONLY=common|setup|image|run|report   one step only (the workflows run each as a step of its own);
#                                        by default all five, in that order
#   WORK          where the suite, its toolchain and its dependencies go
#                 (default ${RUNNER_TEMP:-$HOME}/gotenberg-compatibility/clients)
#   TOOLS         where toolchains go (default $WORK/tools): nothing is installed system-wide but the
#                 machine's own packages, with apt
#   CAPTURE=0     no capture of the program's port (by default tcpdump records it, when it can run)
#   KERN_VERSION  marqius-kern's own version, for the report
#
# What OUT holds afterwards: job.json (scripts/score.py reads it); the runner's own report (JUnit XML,
# TRX, `go test -json` or `cargo test` output); runner-tail.txt and runner.log.gz; versions.txt;
# machine.txt; containers.tgz (every container's output); answers.txt and exchanges.jsonl.gz (what the
# program was asked and answered, read back from the capture by clients/exchanges.py).
set -u
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
# shellcheck source=common.sh
. "$HERE/common.sh"

[ $# -ge 4 ] || { sed -n '2,16p' "$0" >&2; exit 2; }
SUITE=$1 PROGRAM=$2 IMAGE=$3 OUT=$4
TABLE=$REPO_ROOT/suites.tsv
# pin COLUMN: a field of the suite's line in suites.tsv (2 name, 4 repository, 5 ref, 6 commit,
# 8 gotenberg, 9 kern_env, 10 starts)
pin() { awk -F'\t' -v s="$SUITE" -v c="$1" '$1 == s { print $c }' "$TABLE"; }
[ -n "$(pin 1)" ] || die "SUITE '$SUITE' is not in suites.tsv"
case $PROGRAM in gotenberg | kern) ;; *) die "PROGRAM '$PROGRAM': expected gotenberg or kern" ;; esac
BAR=$(pin 8)
if [ "$PROGRAM" = gotenberg ]; then
    [ "$IMAGE" = - ] && IMAGE=gotenberg/gotenberg:$BAR
    case $IMAGE in *:"$BAR" | *@sha256:*) ;; *) say "note: $SUITE is compared against Gotenberg $BAR; testing $IMAGE" ;; esac
    ENV_VARS=""
else
    [ "$IMAGE" = - ] && die "give marqius-kern's image"
    ENV_VARS=$(pin 9)
    [ "$ENV_VARS" = - ] && ENV_VARS=""
fi
WORK=${WORK:-${RUNNER_TEMP:-$HOME}/gotenberg-compatibility/clients}
TOOLS=${TOOLS:-$WORK/tools}
IMG=program-under-test:latest   # the program, under one name on every machine
mkdir -p "$OUT" "$WORK" "$TOOLS/bin"
OUT=$(cd "$OUT" && pwd)
export PATH="$TOOLS/bin:$PATH"

# ---- helpers the recipes share

# fetch [FOLDER]: the suite's repository at its pinned commit, in $WORK/$SUITE/src (only FOLDER of it,
# for a large repository of which one part is tested)
fetch() {
    local repo commit d
    repo=$(pin 4) commit=$(pin 6) d="$WORK/$SUITE/src"
    rm -rf "$d" && mkdir -p "$d" || return 1
    git -C "$d" init -q && git -C "$d" remote add origin "https://github.com/$repo.git" || return 1
    if [ -n "${1:-}" ]; then
        git -C "$d" sparse-checkout set --no-cone "/$1/" || return 1
        retry 3 git -C "$d" fetch -q --depth 1 --filter=blob:none origin "$commit" || return 1
    else
        retry 3 git -C "$d" fetch -q --depth 1 origin "$commit" || return 1
    fi
    git -C "$d" -c advice.detachedHead=false checkout -q FETCH_HEAD || return 1
    echo "suite: $repo $(pin 5) ($commit)" >> "$OUT/versions.txt"
}
# versions COMMAND...: the first line it prints, into versions.txt
versions() { "$@" 2>&1 | head -1 >> "$OUT/versions.txt"; }
# wait_for URL [SECONDS]: until the address answers 2xx
wait_for() {
    local i=0 n=${2:-90}
    while [ $i -lt "$n" ]; do
        curl -fsS -o /dev/null --max-time 5 "$1" 2> /dev/null && return 0
        sleep 1
        i=$((i + 1))
    done
    say "no answer from $1 after $n s"
    return 1
}
# server NAME [docker run options...] [-- command...]: the program, started as the suite's CI starts
# it (no command: the image's own), then its /health on the host's port 3000 (HEALTH: another address)
server() {
    local name=$1 opts=() cmd=()
    shift
    while [ $# -gt 0 ] && [ "$1" != "--" ]; do opts+=("$1"); shift; done
    [ "${1:-}" = "--" ] && shift
    cmd=("$@")
    docker rm -f "$name" > /dev/null 2>&1
    docker run -d --name "$name" "${opts[@]}" "$IMG" "${cmd[@]}" > /dev/null || return 1
    wait_for "${HEALTH:-http://localhost:3000/health}" 90 || { docker logs "$name" 2>&1 | tail -30; return 1; }
}
server_stop() { docker rm -f "$@" > /dev/null 2>&1; return 0; }

# php_image VERSION EXTENSIONS [java]: the official php:VERSION-cli image with those extensions,
# Composer, git, unzip, poppler-utils and psql, as clients-php:VERSION; with java, a copy that also
# holds Eclipse Temurin's Java 21 runtime, as clients-php:VERSION-java. The same PHP on any machine.
php_image() {
    local v=$1 ext=$2 d="$WORK/php-$1"
    mkdir -p "$d"
    if ! docker image inspect "clients-php:$v" > /dev/null 2>&1; then
        cat > "$d/Dockerfile" <<DOCKERFILE
FROM php:$v-cli
ADD https://github.com/mlocati/docker-php-extension-installer/releases/latest/download/install-php-extensions /usr/local/bin/
RUN chmod 755 /usr/local/bin/install-php-extensions \\
 && install-php-extensions $ext @composer \\
 && apt-get update && apt-get install -y --no-install-recommends git unzip poppler-utils postgresql-client \\
 && rm -rf /var/lib/apt/lists/*
DOCKERFILE
        quiet "$d/build.log" docker build -t "clients-php:$v" "$d" || return 1
    fi
    if [ "${3:-}" = java ] && ! docker image inspect "clients-php:$v-java" > /dev/null 2>&1; then
        cat > "$d/Dockerfile.java" <<DOCKERFILE
FROM eclipse-temurin:21-jre AS jre
FROM clients-php:$v
COPY --from=jre /opt/java/openjdk /opt/java/openjdk
RUN apt-get update && apt-get install -y --no-install-recommends fontconfig fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
ENV JAVA_HOME=/opt/java/openjdk PATH=/opt/java/openjdk/bin:\$PATH
DOCKERFILE
        quiet "$d/build-java.log" docker build -t "clients-php:$v-java" -f "$d/Dockerfile.java" "$d" || return 1
    fi
}
# php_run IMAGE DIR [docker run options...] -- COMMAND...: COMMAND in that PHP image, in DIR (as /app),
# on the host's network, as this machine's user; PHP_TIMEOUT stops it after that long
php_run() {
    local image=$1 dir=$2 opts=() cmd
    shift 2
    while [ $# -gt 0 ] && [ "$1" != "--" ]; do opts+=("$1"); shift; done
    [ "${1:-}" = "--" ] && shift
    cmd=(docker run --rm --network host -u "$(id -u):$(id -g)" -e HOME=/tmp -e COMPOSER_HOME=/tmp/composer
        "${opts[@]}" -v "$dir:/app" -w /app "$image" "$@")
    if [ -n "${PHP_TIMEOUT:-}" ]; then
        timeout -s INT -k 60 "$PHP_TIMEOUT" "${cmd[@]}"
    else
        "${cmd[@]}"
    fi
}

uv_toolchain() {
    command -v uv > /dev/null && return 0
    retry 3 curl -fsSL https://astral.sh/uv/install.sh -o "$WORK/uv-install.sh" || return 1
    quiet "$WORK/uv-install.log" env UV_INSTALL_DIR="$TOOLS/bin" UV_NO_MODIFY_PATH=1 sh "$WORK/uv-install.sh"
}
# py_toolchain VERSION: uv, the Python it manages as pythonX.Y in $TOOLS/bin, and Hatch
py_toolchain() {
    uv_toolchain || return 1
    command -v "python$1" > /dev/null || quiet "$WORK/uv-python.log" env UV_PYTHON_BIN_DIR="$TOOLS/bin" uv python install "$1" || return 1
    command -v hatch > /dev/null || quiet "$WORK/hatch.log" env UV_TOOL_BIN_DIR="$TOOLS/bin" UV_TOOL_DIR="$TOOLS/uv-tools" \
        uv tool install --python "$1" hatch || return 1
}
# jdk VERSION: JAVA_HOME set to that JDK: one the machine has (GitHub's runners carry Temurin's),
# else Ubuntu's package, else Eclipse Temurin's build in $TOOLS
jdk() {
    local v=$1 h var="JAVA_HOME_${1}_X64"
    h=${!var:-}
    [ -n "$h" ] && [ -x "$h/bin/javac" ] || h=$(ls -d /usr/lib/jvm/temurin-"$v"-jdk-* /usr/lib/jvm/java-"$v"-openjdk-* "$TOOLS/jdk-$v" 2> /dev/null | head -1)
    if [ -z "$h" ] || [ ! -x "$h/bin/javac" ]; then
        apt_get "openjdk-$v-jdk-headless" > /dev/null 2>&1 || {
            local a
            a=$(arch)
            [ "$a" = amd64 ] && a=x64
            [ "$a" = arm64 ] && a=aarch64
            mkdir -p "$TOOLS/jdk-$v" && retry 3 curl -fsSL -o "$WORK/jdk-$v.tar.gz" \
                "https://api.adoptium.net/v3/binary/latest/$v/ga/linux/$a/jdk/hotspot/normal/eclipse" &&
                tar -xzf "$WORK/jdk-$v.tar.gz" -C "$TOOLS/jdk-$v" --strip-components=1 && rm -f "$WORK/jdk-$v.tar.gz"
        } || return 1
        h=$(ls -d /usr/lib/jvm/java-"$v"-openjdk-* "$TOOLS/jdk-$v" 2> /dev/null | head -1)
    fi
    [ -x "$h/bin/javac" ] || { say "no JDK $v"; return 1; }
    export JAVA_HOME=$h PATH="$h/bin:$PATH"
}
dotnet_toolchain() {
    export PATH="$TOOLS/dotnet:$PATH" DOTNET_ROOT="$TOOLS/dotnet" DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 DOTNET_SKIP_FIRST_TIME_EXPERIENCE=1
    [ -x "$TOOLS/dotnet/dotnet" ] && return 0
    apt_get libicu-dev ca-certificates || return 1
    retry 3 curl -fsSL https://dot.net/v1/dotnet-install.sh -o "$WORK/dotnet-install.sh" || return 1
    quiet "$WORK/dotnet-install.log" bash "$WORK/dotnet-install.sh" --channel 10.0 --install-dir "$TOOLS/dotnet"
}
# go_toolchain VERSION: that Go in $TOOLS, checked against its published SHA-256
go_toolchain() {
    local v=$1 tgz sum
    export PATH="$TOOLS/go-$v/bin:$PATH" GOPATH="$WORK/gopath"
    "$TOOLS/go-$v/bin/go" version 2> /dev/null | grep -q "go$v " && return 0
    tgz="go$v.linux-$(arch).tar.gz"
    retry 3 curl -fsSL -o "$WORK/$tgz" "https://dl.google.com/go/$tgz" || return 1
    sum=$(curl -fsSL "https://dl.google.com/go/$tgz.sha256") || return 1
    echo "$sum  $WORK/$tgz" | sha256sum -c --quiet - || { say "Go $v: its SHA-256 does not match"; return 1; }
    rm -rf "$TOOLS/go-$v" && mkdir -p "$TOOLS/go-$v" && tar -xzf "$WORK/$tgz" -C "$TOOLS/go-$v" --strip-components=1 && rm -f "$WORK/$tgz"
}
rust_toolchain() {
    export PATH="$HOME/.cargo/bin:$PATH"
    command -v cargo > /dev/null && return 0
    retry 3 curl -fsSL https://sh.rustup.rs -o "$WORK/rustup.sh" || return 1
    quiet "$WORK/rustup.log" sh "$WORK/rustup.sh" -y --profile minimal --no-modify-path
}

# capture DIR: in the background until DIR/.stop, the output of every container that starts
capture() {
    local d=$1 id n
    mkdir -p "$d"
    while [ ! -f "$d/.stop" ]; do
        for id in $(docker ps -q 2> /dev/null); do
            [ -e "$d/.$id" ] && continue
            : > "$d/.$id"
            n=$(docker inspect -f '{{.Name}}' "$id" 2> /dev/null | tr -d /)
            docker logs -f -t "$id" > "$d/${n:-x}.$id.log" 2>&1 &
        done
        sleep 1
    done
}

for recipe in "$HERE"/clients/suites/*.sh; do
    # shellcheck source=/dev/null
    . "$recipe"
done

# ---- the steps

step_common() {
    need git git && need curl curl && need jq jq && need unzip unzip && need xz xz-utils && need python3 python3 || return 1
    [ "${CAPTURE:-1}" = 0 ] || need tcpdump tcpdump || say "no tcpdump: the program's port is not captured"
    docker info > /dev/null 2>&1 || { say "Docker does not answer here"; return 1; }
    if ! docker compose version > /dev/null 2>&1; then
        mkdir -p "$HOME/.docker/cli-plugins" &&
            retry 3 curl -fsSL -o "$HOME/.docker/cli-plugins/docker-compose" \
                "https://github.com/docker/compose/releases/download/v2.40.3/docker-compose-linux-$(uname -m)" &&
            chmod 755 "$HOME/.docker/cli-plugins/docker-compose" || return 1
    fi
    machine "$OUT"
    { docker --version; docker compose version; } >> "$OUT/machine.txt"
}

step_setup() {
    mkdir -p "$WORK/$SUITE"
    rm -f "$WORK/$SUITE/ready"
    "setup_$SUITE" || { say "$SUITE: its setup failed"; return 1; }
    touch "$WORK/$SUITE/ready"
}

step_image() {
    local n
    image_ready "$IMAGE" || { say "cannot get the image $IMAGE"; return 1; }
    image_json "$IMAGE" "$OUT/image-given.json"
    image_as "$IMAGE" "$IMG" "$ENV_VARS" || { say "cannot make $IMG from $IMAGE"; return 1; }
    image_json "$IMG" "$OUT/image-tested.json"
    for n in $(pin 10); do
        [ "$n" = - ] && continue
        docker tag "$IMG" "$n" || return 1
        echo "$SUITE starts it as $n" >> "$OUT/versions.txt"
    done
    probe "$IMG" > "$OUT/reports.txt"
    say "$IMG (from $IMAGE${ENV_VARS:+, with $ENV_VARS}) answers GET /version with: $(cat "$OUT/reports.txt")"
}

step_run() {
    local logs cap tcpd="" rc t0 before
    [ -f "$WORK/$SUITE/ready" ] || { say "$SUITE: its setup did not finish"; return 1; }
    logs="$WORK/$SUITE/containers"
    rm -rf "$logs"
    before=$(docker ps -aq | sort)
    capture "$logs" &
    cap=$!
    if [ "${CAPTURE:-1}" != 0 ] && command -v tcpdump > /dev/null; then
        # what the program is asked and answers, on its port (every interface: a container's own, the
        # host's loopback); exchanges.py reads it back
        $SUDO tcpdump -Z root -i any -y LINUX_SLL -s 0 -B 65536 -U -w "$WORK/$SUITE/http.pcap" 'tcp port 3000' > "$WORK/$SUITE/tcpdump.log" 2>&1 &
        tcpd=$!
        sleep 1
    fi
    t0=$(date +%s)
    (cd "$WORK/$SUITE/src" && "run_$SUITE" "$OUT") > "$WORK/$SUITE/runner.log" 2>&1
    rc=$?
    echo "$rc $(($(date +%s) - t0))" > "$OUT/exit.txt"
    touch "$logs/.stop"
    wait "$cap" 2> /dev/null
    if [ -n "$tcpd" ]; then
        # tcpdump runs as root: stopped through sudo, given 10 s to write the end of its file
        $SUDO pkill -INT -f -- "-w $WORK/$SUITE/http.pcap" 2> /dev/null || $SUDO kill -INT "$tcpd" 2> /dev/null
        for _ in 1 2 3 4 5 6 7 8 9 10; do ps -p "$tcpd" > /dev/null 2>&1 || break; sleep 1; done
        ps -p "$tcpd" > /dev/null 2>&1 && $SUDO kill -KILL "$tcpd" 2> /dev/null
        wait "$tcpd" 2> /dev/null
        $SUDO chmod a+r "$WORK/$SUITE/http.pcap" 2> /dev/null
    fi
    if [ -s "$WORK/$SUITE/http.pcap" ]; then
        python3 "$HERE/clients/exchanges.py" "$WORK/$SUITE/http.pcap" > "$WORK/$SUITE/exchanges.jsonl" 2> "$OUT/exchanges.err"
        python3 "$HERE/clients/exchanges.py" "$WORK/$SUITE/http.pcap" --summary > "$OUT/answers.txt" 2>> "$OUT/exchanges.err"
        gzip -c "$WORK/$SUITE/exchanges.jsonl" > "$OUT/exchanges.jsonl.gz"
        $SUDO rm -f "$WORK/$SUITE/http.pcap"
    fi
    sleep 2
    pkill -f 'docker logs -f -t' 2> /dev/null
    # the containers this run started, and no others
    comm -13 <(echo "$before") <(docker ps -aq | sort) | xargs -r docker rm -f > /dev/null 2>&1
    tail -n 150 "$WORK/$SUITE/runner.log" > "$OUT/runner-tail.txt"
    gzip -c "$WORK/$SUITE/runner.log" > "$OUT/runner.log.gz"
    (cd "$logs" && find . -name '*.log' -size +0 ! -name 'testcontainers-ryuk*' | sed 's|^\./||' | tar -czf "$OUT/containers.tgz" -T - 2> /dev/null)
    say "$SUITE against $PROGRAM: the runner's status $rc after $(($(date +%s) - t0)) s"
    # the suite's own verdict is in its report; the job goes on to report it whatever it was
    return 0
}

step_report() {
    python3 "$HERE/jobinfo.py" "$OUT" kind=client "key=$SUITE" "suite=$SUITE" "program=$PROGRAM" \
        "image=$IMAGE" "tested_as=$IMG" "env=$ENV_VARS" "kern_version=${KERN_VERSION:-}"
}

run_step() {
    local name=$1 s
    "step_$name"
    s=$?
    [ "$name" = report ] || record "$OUT" "$name" "$s"
    return $s
}

case ${ONLY:-all} in
common | setup | image | run | report) run_step "$ONLY" ;;
all)
    run_step common && run_step setup && run_step image && run_step run
    s=$?
    run_step report
    exit $s
    ;;
*) die "ONLY='$ONLY': expected common, setup, image, run or report" ;;
esac
