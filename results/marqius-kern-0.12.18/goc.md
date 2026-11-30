# gotenberg-go-client: its own tests against Gotenberg and marqius-kern 0.12.18

Run of 30 November 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/46484186568

The suite: [voidrunner3074/gotenberg-go-client at v8.12.0](https://github.com/voidrunner3074/gotenberg-go-client/tree/350c3b2f49d920e91a90e0d0b1d4789700663def) (commit `350c3b2f49d9`), run as its own CI runs it: its whole suite (`go test -race`), with the program on port 3000 started as its test image starts it (`--api-enable-basic-auth --chromium-auto-start`). Where this differs from its CI: the tests run beside the program, not inside its container: its test image is built on Gotenberg's image, so it cannot hold another program.

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:53073e798c8ef39ea2187e44cb67bab77894ea2509100b94c4fe3b461f7b2996` | – | go-test.json | 45 | 45 | 0 | 0 | 12 |
| marqius-kern | `marqius/kern@sha256:1c5d58c46382bc635e72c9d911d4c0721a3e7ebbe213038eb246683cd516116d` | – | go-test.json | 45 | 45 | 0 | 0 | 7 |

Of the 45 tests that pass with Gotenberg, 45 pass with marqius-kern.

## Passed with Gotenberg, not with marqius-kern (0)

None.
