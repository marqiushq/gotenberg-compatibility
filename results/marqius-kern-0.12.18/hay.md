# Haystack's Gotenberg converter: its own tests against Gotenberg and marqius-kern 0.12.18

Run of 30 November 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/46484186568

The suite: [deepset-ai/haystack-core-integrations at main](https://github.com/deepset-ai/haystack-core-integrations/tree/8f3edb3f44da7f7334dc50afd75d8c9f809e0086) (commit `8f3edb3f44da`), run as its own CI runs it: its integration tests (`hatch run test:integration`), with the program from the integration's own compose file. Where this differs from its CI: every test run once, without its CI's three reruns and `-x` (which stops at the first failure).

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:53073e798c8ef39ea2187e44cb67bab77894ea2509100b94c4fe3b461f7b2996` | – | junit.xml | 4 | 4 | 0 | 0 | 8 |
| marqius-kern | `marqius/kern@sha256:1c5d58c46382bc635e72c9d911d4c0721a3e7ebbe213038eb246683cd516116d` | – | junit.xml | 4 | 4 | 0 | 0 | 5 |

Of the 4 tests that pass with Gotenberg, 4 pass with marqius-kern.

## Passed with Gotenberg, not with marqius-kern (0)

None.
