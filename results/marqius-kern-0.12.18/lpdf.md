# spatie/laravel-pdf: its own tests against Gotenberg and marqius-kern 0.12.18

Run of 30 November 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/46484186568

The suite: [spatie/laravel-pdf at 2.14.0](https://github.com/spatie/laravel-pdf/tree/9581e64f96092cc3a0857b76d9ee180d6abdce78) (commit `9581e64f9609`), run as its own CI runs it: its Gotenberg driver's tests (`tests/Integration/GotenbergIntegrationTest.php`, Pest), with the program as a service on port 3000 and `GOTENBERG_URL` set. Where this differs from its CI: Laravel 12 with Testbench 10, on PHP 8.4 in the official PHP image; the other drivers' tests are not run.

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:53073e798c8ef39ea2187e44cb67bab77894ea2509100b94c4fe3b461f7b2996` | – | junit.xml | 14 | 14 | 0 | 0 | 4 |
| marqius-kern | `marqius/kern@sha256:1c5d58c46382bc635e72c9d911d4c0721a3e7ebbe213038eb246683cd516116d` | – | junit.xml | 14 | 14 | 0 | 0 | 1 |

Of the 14 tests that pass with Gotenberg, 14 pass with marqius-kern.

## Passed with Gotenberg, not with marqius-kern (0)

None.
