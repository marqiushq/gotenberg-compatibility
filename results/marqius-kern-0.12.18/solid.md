# solidtime: its own tests against Gotenberg and marqius-kern 0.12.18

Run of 30 November 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/46484186568

The suite: [solidtime-io/solidtime at v0.23.0](https://github.com/solidtime-io/solidtime/tree/d0f5e7452f1aeb9ff842395b654e4588af29eac6) (commit `d0f5e7452f1a`), run as its own CI runs it: the tests of its PDF reports (`php artisan test --filter /pdf/i`), beside PostgreSQL 17, with `GOTENBERG_URL` pointing at the program. Where this differs from its CI: PHP 8.3, as it pins, in the official PHP image with psql; the front end is not built.

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:53073e798c8ef39ea2187e44cb67bab77894ea2509100b94c4fe3b461f7b2996` | – | junit.xml | 15 | 15 | 0 | 0 | 10 |
| marqius-kern | `marqius/kern@sha256:1c5d58c46382bc635e72c9d911d4c0721a3e7ebbe213038eb246683cd516116d` | – | junit.xml | 15 | 15 | 0 | 0 | 12 |

Of the 15 tests that pass with Gotenberg, 15 pass with marqius-kern.

## Passed with Gotenberg, not with marqius-kern (0)

None.
