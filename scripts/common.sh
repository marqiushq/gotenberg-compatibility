# shellcheck shell=bash
# Helpers the scripts share: sourced by gotenberg-suite.sh and clients.sh, not run on its own.
# They run on any Linux machine with bash, Docker, git, curl and Python 3, as root or as a user who
# may use Docker and sudo (GitHub's runners are such users).

# (sudo -n: never waits for a password; where one is needed, the step that needs it fails at once)
SUDO=""
[ "$(id -u)" = 0 ] || SUDO="sudo -n"
export DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8 LC_ALL=C.UTF-8
HERE=${HERE:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)}
REPO_ROOT=$(cd "$HERE/.." && pwd)

say() { printf '%s\n' "$*" >&2; }
die() { say "error: $*"; exit 2; }

# retry TRIES COMMAND...: the command again, 10 s later, until it succeeds or the tries run out
retry() {
    local n=$1 i=1
    shift
    until "$@"; do
        [ "$i" -ge "$n" ] && return 1
        say "retrying ($i of $((n - 1))): $*"
        i=$((i + 1))
        sleep 10
    done
}

# quiet LOG COMMAND...: the command's output into LOG; its last lines when it fails
quiet() {
    local log=$1 s
    shift
    "$@" > "$log" 2>&1 && return 0
    s=$?
    tail -40 "$log" >&2
    return $s
}

# apt_get PACKAGE...: installed from the machine's own package sources, quietly; nothing is
# upgraded that is installed already
apt_get() {
    local log=${WORK:-/tmp}/apt.log
    if [ ! -f "${WORK:-/tmp}/.apt-updated" ]; then
        retry 3 $SUDO apt-get update -qq > "${WORK:-/tmp}/apt-update.log" 2>&1 || { tail -20 "${WORK:-/tmp}/apt-update.log" >&2; return 1; }
        touch "${WORK:-/tmp}/.apt-updated"
    fi
    retry 2 $SUDO apt-get install -y -qq --no-install-recommends "$@" > "$log" 2>&1 || { tail -20 "$log" >&2; return 1; }
}

# need COMMAND PACKAGE: the command, installed with apt when the machine lacks it
need() { command -v "$1" > /dev/null 2>&1 || apt_get "$2"; }

# arch: the machine's architecture as Go, Docker and most downloads name it
arch() {
    case $(uname -m) in
    x86_64 | amd64) echo amd64 ;;
    aarch64 | arm64) echo arm64 ;;
    *) uname -m ;;
    esac
}

# record OUT STEP STATUS: a step's exit status, for the job's report (OUT/steps.tsv)
record() { printf '%s\t%s\n' "$2" "$3" >> "$1/steps.tsv"; }

# image_ready IMAGE: the image on this machine, pulled unless it is here already (PULL=always pulls)
image_ready() {
    if [ "${PULL:-missing}" != always ] && docker image inspect "$1" > /dev/null 2>&1; then
        return 0
    fi
    retry 3 docker pull -q "$1" > /dev/null
}

# check_env "K=V ...": refuses anything but plain NAME=value words (they go into a Dockerfile)
check_env() {
    local kv
    for kv in $1; do
        [[ $kv =~ ^[A-Z_][A-Z0-9_]*=[A-Za-z0-9._,:/-]+$ ]] || die "not a NAME=value word: '$kv'"
    done
}

# image_as IMAGE TAG ["K=V ..."]: IMAGE on this machine under the name TAG; with variables, a copy of
# IMAGE with them baked in (a two-line Dockerfile: FROM IMAGE, ENV K=V ...)
image_as() {
    local image=$1 tag=$2 env=${3:-} d s
    if [ -z "$env" ]; then
        docker tag "$image" "$tag"
        return
    fi
    check_env "$env"
    d=$(mktemp -d)
    printf 'FROM %s\nENV %s\n' "$image" "$env" > "$d/Dockerfile"
    docker build -q -t "$tag" "$d" > /dev/null
    s=$?
    rm -rf "$d"
    return $s
}

# image_json IMAGE FILE: what Docker says of the image (its id, digests, labels), as JSON
image_json() { docker image inspect "$1" > "$2" 2> /dev/null || echo '[]' > "$2"; }

# probe IMAGE: starts the image as it starts by default, and prints what GET /version answers
probe() {
    local id port i v=""
    id=$(docker run -d --rm -p 127.0.0.1::3000 "$1" 2> /dev/null) || return 1
    port=$(docker port "$id" 3000/tcp 2> /dev/null | head -1 | sed 's/.*://')
    for i in $(seq 1 90); do
        curl -fsS -o /dev/null --max-time 2 "http://127.0.0.1:$port/health" 2> /dev/null && break
        sleep 1
    done
    v=$(curl -fsS --max-time 5 "http://127.0.0.1:$port/version" 2> /dev/null | head -c 100)
    docker rm -f "$id" > /dev/null 2>&1
    printf '%s' "$v"
}

# machine OUT: what the machine is, for the report
machine() {
    {
        echo "system: $(. /etc/os-release 2> /dev/null && echo "$PRETTY_NAME")"
        echo "cpus: $(nproc 2> /dev/null)"
        echo "memory: $(awk '/MemTotal/ { printf "%.1f GB", $2 / 1048576 }' /proc/meminfo 2> /dev/null)"
        echo "docker: $(docker version --format '{{.Server.Version}}' 2> /dev/null)"
        echo "disk free: $(df -h "${WORK:-/tmp}" 2> /dev/null | awk 'NR == 2 { print $4 }')"
    } > "$1/machine.txt"
}
