# Paperless-ngx: its own tests against Gotenberg and Marqius Kern 0.12.20

Run of 2 December 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/46954480958

The suite: [paperless-ngx/paperless-ngx at v3.5.1](https://github.com/paperless-ngx/paperless-ngx/tree/35b0439195bbdb87a6d519152e6782abe0720c3b) (commit `35b0439195bb`), run as its own CI runs it: its live tests that need Gotenberg (`pytest -m gotenberg` with `PAPERLESS_CI_TEST=1`), with its CI's compose file (Gotenberg, Tika, GreenMail and nginx) and its own settings for Gotenberg. Where this differs from its CI: Python 3.13, one of the four its CI uses.

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:53073e798c8ef39ea2187e44cb67bab77894ea2509100b94c4fe3b461f7b2996` | – | did not run: no results | | | | | – |
| Marqius Kern | `marqius/kern@sha256:2aec4b451c8dfb17477e18b5cd8165308334d92c0afd879e6b2a515d874c328f` | – | did not run: no results | | | | | – |

Not compared: one of the programs has no results from its machine.
