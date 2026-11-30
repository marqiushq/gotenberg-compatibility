# shellcheck shell=bash
# Paperless-ngx v3.5.1: its live tests that need Gotenberg (pytest -m gotenberg with PAPERLESS_CI_TEST=1:
# those of test_tika_liva.py and test_mail_parser_live.py), as ci-backend.yml runs them, with its own CI
# compose file (docker/compose/docker-compose.ci-test.yml: Gotenberg, Tika, GreenMail and nginx). The
# one change is the Gotenberg service's image: the program under test, started with Paperless-ngx's own
# settings (--chromium-disable-javascript=true --chromium-allow-list=^file:///tmp/.* --log-level=warn
# --log-format=text) on the host's network. Python 3.13, one of the four its CI uses. (Its other live
# tests need only nginx or GreenMail.)

setup_paper() {
    apt_get unpaper tesseract-ocr ghostscript poppler-utils qpdf libmagic1 || return 1
    uv_toolchain || return 1
    fetch || return 1
    versions uv --version
    cd "$WORK/$SUITE/src" || return 1
    quiet "$WORK/$SUITE/uv.log" uv sync --python 3.13 --group testing --frozen || return 1
    quiet "$WORK/$SUITE/pull.log" docker compose --file docker/compose/docker-compose.ci-test.yml pull --quiet tika greenmail nginx
}

run_paper() {
    local o=$1 s ci=docker/compose/docker-compose.ci-test.yml over="$WORK/$SUITE/program.yml"
    printf 'services:\n  gotenberg:\n    image: %s\n    pull_policy: never\n' "$IMG" > "$over"
    docker compose --file "$ci" --file "$over" up --detach || return 1
    wait_for http://localhost:3000/health 120 && wait_for http://localhost:9998/tika 180 \
        && wait_for http://localhost:8080/assets/logo_full_white.svg 60 || {
        docker compose --file "$ci" --file "$over" logs --no-color 2>&1 | tail -40
        docker compose --file "$ci" --file "$over" down > /dev/null 2>&1
        return 1
    }
    PAPERLESS_CI_TEST=1 timeout -s INT -k 60 20m uv run --python 3.13 --dev --frozen pytest -m gotenberg --junitxml="$o/junit.xml" -o junit_family=legacy
    s=$?
    docker compose --file "$ci" --file "$over" down > /dev/null 2>&1
    return $s
}
