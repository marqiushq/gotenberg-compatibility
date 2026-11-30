# shellcheck shell=bash
# gotenberg-go-client (Go) v8.12.0: its whole suite (go test -v -race -cover ./...), as `make tests` runs
# it, against the program started as its test image starts it: gotenberg --api-enable-basic-auth
# --chromium-auto-start --log-level error, basic auth foo:bar, on port 3000. That test image is built on
# Gotenberg's own (FROM gotenberg/gotenberg, then apt-get), so it cannot hold another program: here the
# tests run beside the program, not inside its container. Go 1.24.2, as its Makefile.

setup_goc() {
    apt_get gcc libc6-dev || return 1
    go_toolchain 1.24.2 || return 1
    export CGO_ENABLED=1
    fetch || return 1
    versions go version
    cd "$WORK/$SUITE/src" || return 1
    quiet "$WORK/$SUITE/build.log" go test -race -count=1 -run '^$' ./...
}

run_goc() {
    local s
    go_toolchain 1.24.2 || return 1
    export CGO_ENABLED=1
    HEALTH=http://foo:bar@localhost:3000/health server gotenberg -p 3000:3000 \
        -e GOTENBERG_API_BASIC_AUTH_USERNAME=foo -e GOTENBERG_API_BASIC_AUTH_PASSWORD=bar \
        -- gotenberg --api-enable-basic-auth --chromium-auto-start --log-level error || return 1
    timeout -s INT -k 60 20m go test -v -race -cover -covermode=atomic -json ./... > "$1/go-test.json"
    s=$?
    server_stop gotenberg
    return $s
}
