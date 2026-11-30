# shellcheck shell=bash
# Gotenberg.Sharp.API.Client (.NET) 4.0.0: its integration tests, the NUnit tests in the category
# Integration, each against a real server. With GOTENBERG_VERSIONS=8.40.0 the suite starts
# gotenberg/gotenberg:8.40.0 itself (Testcontainers), with its own command (gotenberg --api-timeout=5m
# --api-enable-basic-auth) and basic-auth variables, and waits for /health; on marqius-kern's machine
# that name is marqius-kern's image. Tests for Gotenberg 9 only are reported as skipped by the suite
# itself. One target framework (net10.0) of the three the project builds; the tests are the same.

setup_sharp() {
    dotnet_toolchain || return 1
    fetch || return 1
    versions dotnet --version
    cd "$WORK/$SUITE/src" || return 1
    quiet "$WORK/$SUITE/build.log" dotnet build test/GotenbergSharpClient.Tests/GotenbergSharpClient.Tests.csproj -f net10.0 -c Release
}

run_sharp() {
    dotnet_toolchain || return 1
    GOTENBERG_VERSIONS=$(pin 8) timeout -s INT -k 60 25m dotnet test test/GotenbergSharpClient.Tests/GotenbergSharpClient.Tests.csproj \
        -f net10.0 -c Release --no-build --filter "TestCategory=Integration" \
        --logger "trx;LogFileName=$SUITE.trx" --logger "console;verbosity=normal" --results-directory "$1"
}
