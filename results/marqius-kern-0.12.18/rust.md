# gotenberg_pdf: its own tests against Gotenberg and marqius-kern 0.12.18

Run of 30 November 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/46484186568

The suite: [phayes/gotenberg_pdf at v0.6.0](https://github.com/phayes/gotenberg_pdf/tree/71cafdc93a34d805d4365aa276dabcf8d801b1f1) (commit `71cafdc93a34`), run as its own CI runs it: its tests with every feature, and its doc tests (`cargo test --all-features`), with the program on port 3000. Where this differs from its CI: the widest of its CI's four `cargo test` runs; `--no-fail-fast`, without which cargo stops before the doc tests once a test fails.

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:53073e798c8ef39ea2187e44cb67bab77894ea2509100b94c4fe3b461f7b2996` | – | cargo-test.txt | 225 | 225 | 0 | 0 | 37 |
| marqius-kern | `marqius/kern@sha256:1c5d58c46382bc635e72c9d911d4c0721a3e7ebbe213038eb246683cd516116d` | – | cargo-test.txt | 225 | 225 | 0 | 0 | 9 |

Of the 225 tests that pass with Gotenberg, 225 pass with marqius-kern.

## Passed with Gotenberg, not with marqius-kern (0)

None.
