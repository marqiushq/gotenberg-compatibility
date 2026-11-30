# Gotenberg.Sharp.API.Client, Gotenberg 9's API: its own tests against Gotenberg and marqius-kern 0.12.18

Run of 30 November 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/46484186568

The suite: [ChangemakerStudios/GotenbergSharpApiClient at 4.0.0](https://github.com/ChangemakerStudios/GotenbergSharpApiClient/tree/928d97b87ac4b80301feaad7ad83067dcf7762ed) (commit `928d97b87ac4`), run as its own CI runs it: the same tests with `GOTENBERG_VERSIONS=9.10.3`: the client reads the server's version and sends every request as Gotenberg 9 has them; the suite starts `gotenberg/gotenberg:9.10.3` itself, which on marqius-kern's machine is marqius-kern reporting 9.10.3. Where this differs from its CI: one target framework (net10.0) of the three it builds; the tests are the same.

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:a7726e0f52a4344656031393f0f61fdf35cd28aaf697c7ac3aea9519d72d726e` | – | sharp9.trx | 65 | 59 | 0 | 6 | 18 |
| marqius-kern | `marqius/kern@sha256:1c5d58c46382bc635e72c9d911d4c0721a3e7ebbe213038eb246683cd516116d` | `KERN_GOTENBERG_VERSION=9.10.3` | sharp9.trx | 65 | 59 | 0 | 6 | 6 |

Of the 59 tests that pass with Gotenberg, 59 pass with marqius-kern.

## Passed with Gotenberg, not with marqius-kern (0)

None.
