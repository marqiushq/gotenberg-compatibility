# gotenberg-spring: its own tests against Gotenberg and marqius-kern 0.12.18

Run of 30 November 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/46484186568

The suite: [ooraini/gotenberg-spring at v0.4.0](https://github.com/ooraini/gotenberg-spring/tree/d924b7f25ab0b27a60eac45ca25a110775d5459f) (commit `d924b7f25ab0`), run as its own CI runs it: its whole suite (`./gradlew test`); Testcontainers starts `gotenberg/gotenberg:8` with the image's own command. Where this differs from its CI: it has no CI of its own; JDK 25, as its build asks.

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:53073e798c8ef39ea2187e44cb67bab77894ea2509100b94c4fe3b461f7b2996` | – | TEST-dev.gotenberg.ChromiumConvertHtmlTest.xml, TEST-dev.gotenberg.ChromiumConvertUrlTest.xml, TEST-dev.gotenberg.LibreOfficeConvertTest.xml, TEST-dev.gotenberg.ScreenshotTest.xml | 9 | 9 | 0 | 0 | 13 |
| marqius-kern | `marqius/kern@sha256:1c5d58c46382bc635e72c9d911d4c0721a3e7ebbe213038eb246683cd516116d` | – | TEST-dev.gotenberg.ChromiumConvertHtmlTest.xml, TEST-dev.gotenberg.ChromiumConvertUrlTest.xml, TEST-dev.gotenberg.LibreOfficeConvertTest.xml, TEST-dev.gotenberg.ScreenshotTest.xml | 9 | 9 | 0 | 0 | 11 |

Of the 9 tests that pass with Gotenberg, 9 pass with marqius-kern.

## Passed with Gotenberg, not with marqius-kern (0)

None.
