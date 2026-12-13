# spatie/laravel-pdf: its own tests against Gotenberg and Marqius Kern 0.12.20

Run of 13 December 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/49071538357

The suite: [spatie/laravel-pdf at 2.14.0](https://github.com/spatie/laravel-pdf/tree/9581e64f96092cc3a0857b76d9ee180d6abdce78) (commit `9581e64f9609`), run as its own CI runs it: its Gotenberg driver's tests (`tests/Integration/GotenbergIntegrationTest.php`, Pest), with the program as a service on port 3000 and `GOTENBERG_URL` set. Where this differs from its CI: Laravel 12 with Testbench 10, on PHP 8.4 in the official PHP image; the other drivers' tests are not run.

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:53073e798c8ef39ea2187e44cb67bab77894ea2509100b94c4fe3b461f7b2996` | – | junit.xml | 14 | 14 | 0 | 0 | 4 |
| Marqius Kern | `marqius/kern@sha256:2aec4b451c8dfb17477e18b5cd8165308334d92c0afd879e6b2a515d874c328f` | – | junit.xml | 14 | 14 | 0 | 0 | 1 |

Of the 14 tests that pass with Gotenberg, 14 pass with Marqius Kern.

## Passed with Gotenberg, not with Marqius Kern (0)

None.
