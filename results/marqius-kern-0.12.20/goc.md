# gotenberg-go-client: its own tests against Gotenberg and Marqius Kern 0.12.20

Run of 20 December 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/50578277457

The suite: [voidrunner3074/gotenberg-go-client at v8.12.0](https://github.com/voidrunner3074/gotenberg-go-client/tree/350c3b2f49d920e91a90e0d0b1d4789700663def) (commit `350c3b2f49d9`), run as its own CI runs it: its whole suite (`go test -race`), with the program on port 3000 started as its test image starts it (`--api-enable-basic-auth --chromium-auto-start`). Where this differs from its CI: the tests run beside the program, not inside its container: its test image is built on Gotenberg's image, so it cannot hold another program.

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:53073e798c8ef39ea2187e44cb67bab77894ea2509100b94c4fe3b461f7b2996` | – | go-test.json | 45 | 45 | 0 | 0 | 13 |
| Marqius Kern | `marqius/kern@sha256:2aec4b451c8dfb17477e18b5cd8165308334d92c0afd879e6b2a515d874c328f` | – | go-test.json | 45 | 45 | 0 | 0 | 6 |

Of the 45 tests that pass with Gotenberg, 45 pass with Marqius Kern.

## Passed with Gotenberg, not with Marqius Kern (0)

None.
