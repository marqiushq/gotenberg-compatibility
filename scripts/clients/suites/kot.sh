# shellcheck shell=bash
# kotenberg (Kotlin) 1.3.5: its whole suite (./gradlew test, JUnit 5), as build.yml runs it (there inside
# ./gradlew clean build): Testcontainers starts gotenberg/gotenberg:8 with the image's own command; on
# these machines that name is the program under test. JDK 17, as its CI.

setup_kot() {
    jdk 17 || return 1
    fetch || return 1
    versions java -version
    cd "$WORK/$SUITE/src" || return 1
    quiet "$WORK/$SUITE/gradle.log" ./gradlew --no-daemon testClasses
}

run_kot() {
    local s
    jdk 17 || return 1
    timeout -s INT -k 60 20m ./gradlew --no-daemon test --continue
    s=$?
    cp build/test-results/test/*.xml "$1/" 2> /dev/null
    return $s
}
