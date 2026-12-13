# solidtime: its own tests against Gotenberg and Marqius Kern 0.12.20

Run of 13 December 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/49071538357

The suite: [solidtime-io/solidtime at v0.23.0](https://github.com/solidtime-io/solidtime/tree/d0f5e7452f1aeb9ff842395b654e4588af29eac6) (commit `d0f5e7452f1a`), run as its own CI runs it: the tests of its PDF reports (`php artisan test --filter /pdf/i`), beside PostgreSQL 17, with `GOTENBERG_URL` pointing at the program. Where this differs from its CI: PHP 8.3, as it pins, in the official PHP image with psql; the front end is not built.

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:53073e798c8ef39ea2187e44cb67bab77894ea2509100b94c4fe3b461f7b2996` | – | junit.xml | 15 | 15 | 0 | 0 | 10 |
| Marqius Kern | `marqius/kern@sha256:2aec4b451c8dfb17477e18b5cd8165308334d92c0afd879e6b2a515d874c328f` | – | junit.xml | 15 | 15 | 0 | 0 | 13 |

Of the 15 tests that pass with Gotenberg, 15 pass with Marqius Kern.

## Passed with Gotenberg, not with Marqius Kern (0)

None.
