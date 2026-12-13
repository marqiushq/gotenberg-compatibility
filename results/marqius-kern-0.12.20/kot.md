# kotenberg: its own tests against Gotenberg and Marqius Kern 0.12.20

Run of 13 December 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/49071538357

The suite: [marrek13/kotenberg at 1.3.5](https://github.com/marrek13/kotenberg/tree/8e3dd282b8b142479218ba4dedeca42cb237bdac) (commit `8e3dd282b8b1`), run as its own CI runs it: its whole suite (`./gradlew test`); Testcontainers starts `gotenberg/gotenberg:8` with the image's own command.

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:53073e798c8ef39ea2187e44cb67bab77894ea2509100b94c4fe3b461f7b2996` | – | TEST-dev.marrek13.KotenbergTest.xml, TEST-dev.marrek13.config.PagePropertiesTest.xml, TEST-dev.marrek13.dsl.KotenbergDslTest.xml, TEST-dev.marrek13.validator.FileValidatorTest.xml, TEST-dev.marrek13.validator.UrlValidatorTest.xml | 56 | 56 | 0 | 0 | 16 |
| Marqius Kern | `marqius/kern@sha256:2aec4b451c8dfb17477e18b5cd8165308334d92c0afd879e6b2a515d874c328f` | – | TEST-dev.marrek13.KotenbergTest.xml, TEST-dev.marrek13.config.PagePropertiesTest.xml, TEST-dev.marrek13.dsl.KotenbergDslTest.xml, TEST-dev.marrek13.validator.FileValidatorTest.xml, TEST-dev.marrek13.validator.UrlValidatorTest.xml | 56 | 56 | 0 | 0 | 12 |

Of the 56 tests that pass with Gotenberg, 56 pass with Marqius Kern.

## Passed with Gotenberg, not with Marqius Kern (0)

None.
