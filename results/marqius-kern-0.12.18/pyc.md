# gotenberg-client: its own tests against Gotenberg and marqius-kern 0.12.18

Run of 30 November 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/46484186568

The suite: [stumpylog/gotenberg-client at 1.2.0](https://github.com/stumpylog/gotenberg-client/tree/5a9cfff79e9a4bab80a0f6b5f23f468414e52cf0) (commit `5a9cfff79e9a`), run as its own CI runs it: its whole suite (`hatch test`); pytest-docker starts its compose file, which names `docker.io/gotenberg/gotenberg:8.36.0` with two `--chromium-allow-list` settings. Where this differs from its CI: Python 3.13, one of the five its CI uses; no coverage.

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:53073e798c8ef39ea2187e44cb67bab77894ea2509100b94c4fe3b461f7b2996` | – | junit.xml | 481 | 481 | 0 | 0 | 18 |
| marqius-kern | `marqius/kern@sha256:1c5d58c46382bc635e72c9d911d4c0721a3e7ebbe213038eb246683cd516116d` | – | junit.xml | 481 | 481 | 0 | 0 | 10 |

Of the 481 tests that pass with Gotenberg, 481 pass with marqius-kern.

## Passed with Gotenberg, not with marqius-kern (0)

None.
