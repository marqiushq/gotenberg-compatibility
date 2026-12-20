# Gotenberg.Sharp.API.Client, Gotenberg 9's API: its own tests against Gotenberg and Marqius Kern 0.12.20

Run of 20 December 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/50578277457

The suite: [ChangemakerStudios/GotenbergSharpApiClient at 4.0.0](https://github.com/ChangemakerStudios/GotenbergSharpApiClient/tree/928d97b87ac4b80301feaad7ad83067dcf7762ed) (commit `928d97b87ac4`), run as its own CI runs it: the same tests with `GOTENBERG_VERSIONS=9.10.3`: the client reads the server's version and sends every request as Gotenberg 9 has them; the suite starts `gotenberg/gotenberg:9.10.3` itself, which on marqius-kern's machine is marqius-kern reporting 9.10.3. Where this differs from its CI: one target framework (net10.0) of the three it builds; the tests are the same.

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:a7726e0f52a4344656031393f0f61fdf35cd28aaf697c7ac3aea9519d72d726e` | – | sharp9.trx | 65 | 59 | 0 | 6 | 17 |
| Marqius Kern | `marqius/kern@sha256:2aec4b451c8dfb17477e18b5cd8165308334d92c0afd879e6b2a515d874c328f` | `KERN_GOTENBERG_VERSION=9.10.3` | sharp9.trx | 65 | 59 | 0 | 6 | 5 |

Of the 59 tests that pass with Gotenberg, 59 pass with Marqius Kern.

## Passed with Gotenberg, not with Marqius Kern (0)

None.
