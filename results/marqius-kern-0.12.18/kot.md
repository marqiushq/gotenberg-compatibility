# kotenberg: its own tests against Gotenberg and marqius-kern 0.12.18

Run of 30 November 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/46484186568

The suite: [marrek13/kotenberg at 1.3.5](https://github.com/marrek13/kotenberg/tree/8e3dd282b8b142479218ba4dedeca42cb237bdac) (commit `8e3dd282b8b1`), run as its own CI runs it: its whole suite (`./gradlew test`); Testcontainers starts `gotenberg/gotenberg:8` with the image's own command.

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:53073e798c8ef39ea2187e44cb67bab77894ea2509100b94c4fe3b461f7b2996` | – | TEST-dev.marrek13.KotenbergTest.xml, TEST-dev.marrek13.config.PagePropertiesTest.xml, TEST-dev.marrek13.dsl.KotenbergDslTest.xml, TEST-dev.marrek13.validator.FileValidatorTest.xml, TEST-dev.marrek13.validator.UrlValidatorTest.xml | 56 | 56 | 0 | 0 | 17 |
| marqius-kern | `marqius/kern@sha256:1c5d58c46382bc635e72c9d911d4c0721a3e7ebbe213038eb246683cd516116d` | – | TEST-dev.marrek13.KotenbergTest.xml, TEST-dev.marrek13.config.PagePropertiesTest.xml, TEST-dev.marrek13.dsl.KotenbergDslTest.xml, TEST-dev.marrek13.validator.FileValidatorTest.xml, TEST-dev.marrek13.validator.UrlValidatorTest.xml | 56 | 56 | 0 | 0 | 12 |

Of the 56 tests that pass with Gotenberg, 56 pass with marqius-kern.

## Passed with Gotenberg, not with marqius-kern (0)

None.
