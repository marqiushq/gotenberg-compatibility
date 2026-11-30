# shellcheck shell=bash
# gotenberg-client (Python) 1.2.0, the client Paperless-ngx uses: its whole suite (hatch test, pytest),
# as ci.yml runs it. pytest-docker starts tests/docker/docker-compose.ci-test.yml: the program as
# docker.io/gotenberg/gotenberg:8.36.0, with that file's command (--log-level=info --log-format=text
# and two --chromium-allow-list), beside nginx serving the test pages; on these machines that name is
# the program under test. Python 3.13, one of the five its CI uses; coverage left out. libmagic1 is
# installed, as GitHub's runners have it (without it, a fifth of the tests fail with either program).

setup_pyc() {
    apt_get libmagic1 || return 1
    py_toolchain 3.13 || return 1
    fetch || return 1
    versions hatch --version
    cd "$WORK/$SUITE/src" || return 1
    quiet "$WORK/$SUITE/pull.log" retry 3 docker pull docker.io/nginx:1-alpine || return 1
    quiet "$WORK/$SUITE/env.log" hatch env create hatch-test.py3.13
}

run_pyc() {
    timeout -s INT -k 60 40m hatch test --python 3.13 --junitxml="$1/junit.xml" -o junit_family=legacy
}
