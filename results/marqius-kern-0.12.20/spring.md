# gotenberg-spring: its own tests against Gotenberg and Marqius Kern 0.12.20

Run of 13 December 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/49071538357

The suite: [ooraini/gotenberg-spring at v0.4.0](https://github.com/ooraini/gotenberg-spring/tree/d924b7f25ab0b27a60eac45ca25a110775d5459f) (commit `d924b7f25ab0`), run as its own CI runs it: its whole suite (`./gradlew test`); Testcontainers starts `gotenberg/gotenberg:8` with the image's own command. Where this differs from its CI: it has no CI of its own; JDK 25, as its build asks.

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:53073e798c8ef39ea2187e44cb67bab77894ea2509100b94c4fe3b461f7b2996` | – | TEST-dev.gotenberg.ChromiumConvertHtmlTest.xml, TEST-dev.gotenberg.ChromiumConvertUrlTest.xml, TEST-dev.gotenberg.LibreOfficeConvertTest.xml, TEST-dev.gotenberg.ScreenshotTest.xml | 9 | 9 | 0 | 0 | 19 |
| Marqius Kern | `marqius/kern@sha256:2aec4b451c8dfb17477e18b5cd8165308334d92c0afd879e6b2a515d874c328f` | – | TEST-dev.gotenberg.ChromiumConvertHtmlTest.xml, TEST-dev.gotenberg.ChromiumConvertUrlTest.xml, TEST-dev.gotenberg.LibreOfficeConvertTest.xml, TEST-dev.gotenberg.ScreenshotTest.xml | 9 | 9 | 0 | 0 | 13 |

Of the 9 tests that pass with Gotenberg, 9 pass with Marqius Kern.

## Passed with Gotenberg, not with Marqius Kern (0)

None.
