# shellcheck shell=bash
# InvoiceShelf 3.0.0-alpha.17: its PDF conformance suite (vendor/bin/pest --configuration=
# phpunit.conformance.xml), as pdf-conformance.yaml runs it: the program as a service on port 3000 with
# the image's own command; the invoices it renders are judged by Mustang CLI 2.25.0 (Factur-X/ZUGFeRD)
# and veraPDF 1.30.2 (PDF/A-3b). PHP 8.4, as its CI uses, in the official PHP image, which here also
# holds a Java 21 runtime for the two checkers (its CI: JDK 21).
ISHELF_EXTENSIONS="intl zip gd bcmath exif pcntl pdo_mysql pdo_pgsql soap imagick"

setup_ishelf() {
    local t="$WORK/$SUITE/tools" src="$WORK/$SUITE/src"
    php_image 8.4 "$ISHELF_EXTENSIONS" java || return 1
    fetch || return 1
    quiet "$WORK/$SUITE/composer.log" php_run clients-php:8.4-java "$src" -- composer install --no-interaction --prefer-dist --no-progress || return 1
    mkdir -p "$t"
    retry 3 curl -fsSL -o "$t/Mustang-CLI.jar" https://github.com/ZUGFeRD/mustangproject/releases/download/core-2.25.0/Mustang-CLI-2.25.0.jar || return 1
    retry 3 curl -fsSL -o "$t/verapdf.zip" https://software.verapdf.org/rel/1.30/verapdf-greenfield-1.30.2-installer.zip || return 1
    rm -rf "$t/installer" && unzip -q -o "$t/verapdf.zip" -d "$t/installer" || return 1
    cat > "$t/auto-install.xml" <<XML
<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<AutomatedInstallation langpack="eng">
    <com.izforge.izpack.panels.htmlhello.HTMLHelloPanel id="welcome"/>
    <com.izforge.izpack.panels.target.TargetPanel id="install_dir"><installpath>/tools/verapdf</installpath></com.izforge.izpack.panels.target.TargetPanel>
    <com.izforge.izpack.panels.packs.PacksPanel id="sdk_pack_select">
        <pack index="0" name="veraPDF GUI" selected="true"/>
        <pack index="1" name="veraPDF Mac and *nix Scripts" selected="true"/>
        <pack index="2" name="veraPDF Validation model" selected="false"/>
        <pack index="3" name="veraPDF Documentation" selected="false"/>
        <pack index="4" name="veraPDF Sample Plugins" selected="false"/>
    </com.izforge.izpack.panels.packs.PacksPanel>
    <com.izforge.izpack.panels.install.InstallPanel id="install"/>
    <com.izforge.izpack.panels.finish.SimpleFinishPanel id="finish"/>
</AutomatedInstallation>
XML
    quiet "$WORK/$SUITE/verapdf.log" php_run clients-php:8.4-java "$src" -v "$t:/tools" -- \
        java -jar /tools/installer/verapdf-greenfield-1.30.2/verapdf-izpack-installer-1.30.2.jar /tools/auto-install.xml || return 1
    versions php_run clients-php:8.4-java "$src" -- php --version
    versions php_run clients-php:8.4-java "$src" -- java -version
    versions php_run clients-php:8.4-java "$src" -v "$t:/tools" -- /tools/verapdf/verapdf --version
}

run_ishelf() {
    local s t="$WORK/$SUITE/tools"
    server gotenberg -p 3000:3000 || return 1
    mkdir -p .results/artifacts
    PHP_TIMEOUT=20m php_run clients-php:8.4-java "$PWD" -v "$t:/tools" \
        -e CONFORMANCE_GOTENBERG_HOST=http://localhost:3000 -e CONFORMANCE_MUSTANG_JAR=/tools/Mustang-CLI.jar \
        -e CONFORMANCE_VERAPDF_BIN=/tools/verapdf/verapdf -e CONFORMANCE_ARTIFACT_DIR=/app/.results/artifacts -- \
        vendor/bin/pest --configuration=phpunit.conformance.xml --log-junit /app/.results/junit.xml
    s=$?
    cp .results/junit.xml "$1/" 2> /dev/null
    mkdir -p "$1/artifacts" && cp -R .results/artifacts/. "$1/artifacts/" 2> /dev/null
    server_stop gotenberg
    return $s
}
