# shellcheck shell=bash
# gotenberg_pdf (Rust) v0.6.0: its tests with every feature and its doc tests (cargo test --all-features,
# the widest of rust.yml's four cargo test runs), against the program started as rust.yml starts it:
# docker run -p 3000:3000 gotenberg/gotenberg:8, the image's own command. --no-fail-fast: cargo would
# otherwise stop after the first test program that fails, before the doc tests.

setup_rust() {
    apt_get gcc libc6-dev pkg-config libssl-dev || return 1
    rust_toolchain || return 1
    fetch || return 1
    versions cargo --version
    cd "$WORK/$SUITE/src" || return 1
    quiet "$WORK/$SUITE/build.log" cargo test --all-features --no-run
}

run_rust() {
    local s
    rust_toolchain || return 1
    server gotenberg -p 3000:3000 || return 1
    timeout -s INT -k 60 20m cargo test --all-features --no-fail-fast 2>&1 | tee "$1/cargo-test.txt"
    s=${PIPESTATUS[0]}
    server_stop gotenberg
    return $s
}
