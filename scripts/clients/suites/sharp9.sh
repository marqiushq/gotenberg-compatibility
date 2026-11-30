# shellcheck shell=bash
# Gotenberg.Sharp.API.Client (.NET) 4.0.0 with Gotenberg 9's API: the same NUnit tests (category
# Integration) with GOTENBERG_VERSIONS=9.10.3, so that the client reads the server's version, finds 9,
# and sends every request as Gotenberg 9 has them (renamed fields, `stages`, the /forms/pdf/ routes).
# The suite starts gotenberg/gotenberg:9.10.3 itself (Testcontainers): on Gotenberg's machine Gotenberg
# 9.10.3 (suites.tsv names it as this suite's Gotenberg), on marqius-kern's machine marqius-kern with
# KERN_GOTENBERG_VERSION=9.10.3 baked in (suites.tsv's kern_env). (GOTENBERG_VERSIONS=9 would be a
# floating tag the suite always pulls from Docker Hub, replacing the image under test.)

setup_sharp9() { setup_sharp; }

run_sharp9() { run_sharp "$@"; }
