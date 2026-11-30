# shellcheck shell=bash
# solidtime v0.23.0: the tests of its PDF reports (php artisan test, PHPUnit, the tests whose names say
# pdf), as phpunit.yml runs the whole suite: PostgreSQL 17 (one of the four its CI uses) and the program
# as services, .env.ci with GOTENBERG_URL=http://localhost:3000. solidtime pins PHP 8.3, so the tests run
# in the official PHP 8.3 image (with its CI's extensions, and psql, which the tests load the database's
# schema with) on the host's network. The front end is not built: these tests do not render it.
PHP83_EXTENSIONS="pdo_pgsql intl zip bcmath gd pcntl exif soap"

setup_solid() {
    fetch || return 1
    quiet "$WORK/$SUITE/pull.log" retry 3 docker pull postgres:17 || return 1
    php_image 8.3 "$PHP83_EXTENSIONS" || return 1
    local src="$WORK/$SUITE/src"
    versions php_run clients-php:8.3 "$src" -- php --version
    quiet "$WORK/$SUITE/composer.log" php_run clients-php:8.3 "$src" -- composer install -n --prefer-dist --no-progress || return 1
    quiet "$WORK/$SUITE/app.log" php_run clients-php:8.3 "$src" -- sh -c 'cp .env.ci .env && php artisan key:generate && php artisan passport:keys'
}

run_solid() {
    local s i=0
    server_stop pgsql_test
    docker run -d --name pgsql_test -p 5432:5432 -e PGPASSWORD=root -e POSTGRES_DB=laravel -e POSTGRES_USER=root \
        -e POSTGRES_PASSWORD=root postgres:17 > /dev/null || return 1
    until docker exec pgsql_test pg_isready -U root > /dev/null 2>&1; do
        i=$((i + 1))
        [ $i -gt 60 ] && { say "PostgreSQL did not start"; return 1; }
        sleep 1
    done
    server gotenberg -p 3000:3000 || return 1
    mkdir -p .results
    PHP_TIMEOUT=20m php_run clients-php:8.3 "$PWD" -- php artisan test --filter '/pdf/i' --log-junit /app/.results/junit.xml
    s=$?
    cp .results/junit.xml "$1/" 2> /dev/null
    server_stop gotenberg pgsql_test
    return $s
}
