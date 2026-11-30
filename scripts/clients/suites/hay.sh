# shellcheck shell=bash
# Haystack's Gotenberg converter (haystack-core-integrations, integrations/gotenberg): its integration
# tests (hatch run test:integration: pytest -m integration), as gotenberg.yml runs them, with the
# program from the integration's own docker-compose.yml (port 3000, its curl health check); the one
# change is the image. Its CI's script adds coverage, three reruns 30 s apart and -x (stop at the first
# failure); the plain script used here runs every test once. Python 3.11, as its CI's integration job.

hay_env() { HATCH_PYTHON=$(command -v python3.11); export HATCH_PYTHON; }

setup_hay() {
    py_toolchain 3.11 || return 1
    fetch integrations/gotenberg || return 1
    hay_env
    versions "$HATCH_PYTHON" --version
    cd "$WORK/$SUITE/src/integrations/gotenberg" || return 1
    quiet "$WORK/$SUITE/env.log" hatch env create test
}

run_hay() {
    local o=$1 s c over="$WORK/$SUITE/program.yml"
    hay_env
    cd integrations/gotenberg || return 1
    printf 'services:\n  gotenberg:\n    image: %s\n    pull_policy: never\n' "$IMG" > "$over"
    c="docker compose --file docker-compose.yml --file $over"
    $c up --detach --wait || { $c logs --no-color 2>&1 | tail -30; $c down > /dev/null 2>&1; return 1; }
    timeout -s INT -k 60 20m hatch run test:integration tests --junitxml="$o/junit.xml" -o junit_family=legacy
    s=$?
    $c down > /dev/null 2>&1
    return $s
}
