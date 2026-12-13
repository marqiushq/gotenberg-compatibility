# Gotenberg.Sharp.API.Client: its own tests against Gotenberg and Marqius Kern 0.12.20

Run of 13 December 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/49071538357

The suite: [ChangemakerStudios/GotenbergSharpApiClient at 4.0.0](https://github.com/ChangemakerStudios/GotenbergSharpApiClient/tree/928d97b87ac4b80301feaad7ad83067dcf7762ed) (commit `928d97b87ac4`), run as its own CI runs it: the NUnit tests in the category Integration (`dotnet test --filter TestCategory=Integration`); the suite starts the program itself with Testcontainers as `gotenberg/gotenberg:8.40.0`, with `--api-timeout=5m --api-enable-basic-auth`. Where this differs from its CI: one target framework (net10.0) of the three it builds; the tests are the same.

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:53073e798c8ef39ea2187e44cb67bab77894ea2509100b94c4fe3b461f7b2996` | – | sharp.trx | 65 | 43 | 0 | 22 | 18 |
| Marqius Kern | `marqius/kern@sha256:2aec4b451c8dfb17477e18b5cd8165308334d92c0afd879e6b2a515d874c328f` | – | sharp.trx | 65 | 43 | 0 | 22 | 6 |

Of the 43 tests that pass with Gotenberg, 43 pass with Marqius Kern.

## Passed with Gotenberg, not with Marqius Kern (0)

None.
