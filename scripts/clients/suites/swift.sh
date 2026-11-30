# shellcheck shell=bash
# gotenberg-kit (Swift) 0.6.3-beta.1: its whole suite (swift test, Swift Testing), as ci.yml runs it: in
# the swift:6.1 image, built with the address sanitiser, the program as a service named gotenberg with
# basic auth (GOTENBERG_API_BASIC_AUTH_USERNAME=gotenberg, ..._PASSWORD=password, API_ENABLE_BASIC_AUTH=true)
# and the image's own command, GOTENBERG_URL=http://gotenberg:3000. Its CI also builds with
# -warnings-as-errors and -Werror, a lint its own source fails at this commit (it uses its deprecated
# errorUrl); those two are left out, which changes no test. The Swift container runs as this machine's
# user, so that what it builds can be removed afterwards.

swift_run() {
    docker run --rm -u "$(id -u):$(id -g)" -e HOME=/tmp -v "$WORK/$SUITE/src:/src" -w /src "$@"
}

setup_swift() {
    fetch || return 1
    quiet "$WORK/$SUITE/pull.log" retry 3 docker pull swift:6.1 || return 1
    docker network inspect clients-net > /dev/null 2>&1 || docker network create clients-net > /dev/null || return 1
    versions docker run --rm swift:6.1 swift --version
    quiet "$WORK/$SUITE/build.log" swift_run swift:6.1 \
        swift build --build-tests --configuration debug -Xswiftc -enable-testing --sanitize address --disable-xctest
}

run_swift() {
    local s
    HEALTH=http://gotenberg:password@localhost:3000/health server gotenberg --network clients-net -p 3000:3000 \
        -e GOTENBERG_API_BASIC_AUTH_USERNAME=gotenberg -e GOTENBERG_API_BASIC_AUTH_PASSWORD=password \
        -e API_ENABLE_BASIC_AUTH=true || return 1
    rm -rf .results && mkdir -p .results
    timeout -s INT -k 60 20m docker run --rm -u "$(id -u):$(id -g)" -e HOME=/tmp --network clients-net \
        -e GOTENBERG_URL=http://gotenberg:3000 -e LOG_LEVEL=info -e SWIFT_DETERMINISTIC_HASHING=1 \
        -v "$PWD:/src" -w /src swift:6.1 \
        swift test --skip-build --configuration debug --disable-xctest --xunit-output /src/.results/xunit.xml
    s=$?
    cp .results/*.xml "$1/" 2> /dev/null
    server_stop gotenberg
    return $s
}
