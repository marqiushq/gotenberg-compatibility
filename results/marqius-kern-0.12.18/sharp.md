# Gotenberg.Sharp.API.Client: its own tests against Gotenberg and marqius-kern 0.12.18

Run of 30 November 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/46484186568

The suite: [ChangemakerStudios/GotenbergSharpApiClient at 4.0.0](https://github.com/ChangemakerStudios/GotenbergSharpApiClient/tree/928d97b87ac4b80301feaad7ad83067dcf7762ed) (commit `928d97b87ac4`), run as its own CI runs it: the NUnit tests in the category Integration (`dotnet test --filter TestCategory=Integration`); the suite starts the program itself with Testcontainers as `gotenberg/gotenberg:8.40.0`, with `--api-timeout=5m --api-enable-basic-auth`. Where this differs from its CI: one target framework (net10.0) of the three it builds; the tests are the same.

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:53073e798c8ef39ea2187e44cb67bab77894ea2509100b94c4fe3b461f7b2996` | – | sharp.trx | 65 | 43 | 0 | 22 | 15 |
| marqius-kern | `marqius/kern@sha256:1c5d58c46382bc635e72c9d911d4c0721a3e7ebbe213038eb246683cd516116d` | – | sharp.trx | 65 | 43 | 0 | 22 | 7 |

Of the 43 tests that pass with Gotenberg, 43 pass with marqius-kern.

## Passed with Gotenberg, not with marqius-kern (0)

None.
