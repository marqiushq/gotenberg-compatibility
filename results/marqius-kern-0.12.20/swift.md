# gotenberg-kit: its own tests against Gotenberg and Marqius Kern 0.12.20

Run of 2 December 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/46939199196

The suite: [thoven87/gotenberg-kit at 0.6.3-beta.1](https://github.com/thoven87/gotenberg-kit/tree/5e9aa4d15d8988f8f10034ab9dfe237ba7ec5863) (commit `5e9aa4d15d89`), run as its own CI runs it: its whole suite (`swift test`) in the `swift:6.1` image, built with the address sanitiser, with the program as a service named gotenberg and basic auth set by variables. Where this differs from its CI: built without its CI's `-warnings-as-errors` and `-Werror`, a lint its own source fails at this commit; no test changes.

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:53073e798c8ef39ea2187e44cb67bab77894ea2509100b94c4fe3b461f7b2996` | – | xunit.xml | 47 | 42 | 5 | 0 | 34 |
| Marqius Kern | `marqius/kern@sha256:2aec4b451c8dfb17477e18b5cd8165308334d92c0afd879e6b2a515d874c328f` | – | xunit.xml | 47 | 45 | 2 | 0 | 24 |

Of the 42 tests that pass with Gotenberg, 42 pass with Marqius Kern.

## Passed with Gotenberg, not with Marqius Kern (0)

None.

## Failed with both programs, not counted (2)

- `GotenbergKitTests.ConvertWithLibreOfficeTests::convertAndMergeFromURLs()`: Caught error: apiError(statusCode: 400, message: "Unable to download file from \'https://data.ny.gov/api/views/j6d2-s8m2/rows.csv?accessType=DOWNLOAD\': got status: \'403 Forbidden\'")
- `GotenbergKitTests.ConvertWithLibreOfficeTests::convertDocumentFromURL()`: Caught error: apiError(statusCode: 400, message: "Unable to download file from \'https://data.ny.gov/api/views/j6d2-s8m2/rows.csv?accessType=DOWNLOAD\': got status: \'403 Forbidden\'")

## Passed with Marqius Kern, not with Gotenberg (3)

- `GotenbergKitTests.PDFEnginesTests::convertWithPDFEngines()` (Gotenberg: failed)
- `GotenbergKitTests.PDFEnginesTests::flattenPDFs()` (Gotenberg: failed)
- `GotenbergKitTests.PDFEnginesTests::mergePDFsFromPath()` (Gotenberg: failed)
