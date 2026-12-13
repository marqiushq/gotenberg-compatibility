# gotenberg_pdf: its own tests against Gotenberg and Marqius Kern 0.12.20

Run of 13 December 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/49071538357

The suite: [phayes/gotenberg_pdf at v0.6.0](https://github.com/phayes/gotenberg_pdf/tree/71cafdc93a34d805d4365aa276dabcf8d801b1f1) (commit `71cafdc93a34`), run as its own CI runs it: its tests with every feature, and its doc tests (`cargo test --all-features`), with the program on port 3000. Where this differs from its CI: the widest of its CI's four `cargo test` runs; `--no-fail-fast`, without which cargo stops before the doc tests once a test fails.

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:53073e798c8ef39ea2187e44cb67bab77894ea2509100b94c4fe3b461f7b2996` | – | cargo-test.txt | 225 | 225 | 0 | 0 | 42 |
| Marqius Kern | `marqius/kern@sha256:2aec4b451c8dfb17477e18b5cd8165308334d92c0afd879e6b2a515d874c328f` | – | cargo-test.txt | 225 | 225 | 0 | 0 | 7 |

Of the 225 tests that pass with Gotenberg, 225 pass with Marqius Kern.

## Passed with Gotenberg, not with Marqius Kern (0)

None.
