# shellcheck shell=bash
# gotenberg-spring (Java) v0.4.0: its whole suite (./gradlew test, JUnit 5; it has no CI workflow of its
# own): Testcontainers starts gotenberg/gotenberg:8 with the image's own command; on these machines that
# name is the program under test. JDK 25, as its build's toolchain asks.

setup_spring() {
    jdk 25 || return 1
    fetch || return 1
    versions java -version
    cd "$WORK/$SUITE/src" || return 1
    quiet "$WORK/$SUITE/gradle.log" ./gradlew --no-daemon testClasses
}

run_spring() {
    local s
    jdk 25 || return 1
    timeout -s INT -k 60 20m ./gradlew --no-daemon test --continue
    s=$?
    cp build/test-results/test/*.xml "$1/" 2> /dev/null
    return $s
}
