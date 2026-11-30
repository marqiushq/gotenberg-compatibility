# shellcheck shell=bash
# spatie/laravel-pdf (PHP) 2.14.0: its Gotenberg driver's integration tests (Pest), as run-tests.yml runs
# them: the program as a service on port 3000 with the image's own command, GOTENBERG_URL set. The
# matrix entry used: Laravel 12 with Testbench 10, prefer-stable. PHP 8.4 in the official PHP image, so
# that the PHP is the same on any machine. The rest of the suite tests the other drivers (Chrome,
# DOMPDF, WeasyPrint, Cloudflare) and is not run.
PHP84_EXTENSIONS="intl zip gd bcmath exif pcntl pdo_mysql pdo_pgsql soap imagick sockets"

setup_lpdf() {
    php_image 8.4 "$PHP84_EXTENSIONS" || return 1
    fetch || return 1
    local src="$WORK/$SUITE/src"
    versions php_run clients-php:8.4 "$src" -- php --version
    versions php_run clients-php:8.4 "$src" -- composer --version
    quiet "$WORK/$SUITE/composer.log" php_run clients-php:8.4 "$src" -- \
        composer require "laravel/framework:12.*" "orchestra/testbench:10.*" --no-interaction --no-update || return 1
    quiet "$WORK/$SUITE/composer.log" php_run clients-php:8.4 "$src" -- composer update --prefer-stable --prefer-dist --no-interaction
}

run_lpdf() {
    local s
    server gotenberg -p 3000:3000 || return 1
    mkdir -p .results
    PHP_TIMEOUT=15m php_run clients-php:8.4 "$PWD" -e GOTENBERG_URL=http://localhost:3000 -- \
        vendor/bin/pest tests/Integration/GotenbergIntegrationTest.php --log-junit /app/.results/junit.xml
    s=$?
    cp .results/junit.xml "$1/" 2> /dev/null
    server_stop gotenberg
    return $s
}
