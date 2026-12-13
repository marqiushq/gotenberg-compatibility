# InvoiceShelf: its own tests against Gotenberg and Marqius Kern 0.12.20

Run of 13 December 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/49071538357

The suite: [InvoiceShelf/InvoiceShelf at 3.0.0-alpha.17](https://github.com/InvoiceShelf/InvoiceShelf/tree/2d1df06cc61508a8eb73037f3045507ce413739c) (commit `2d1df06cc615`), run as its own CI runs it: its PDF conformance suite (`pest --configuration=phpunit.conformance.xml`): the invoices it renders through the program are judged by Mustang CLI 2.25.0 (Factur-X/ZUGFeRD) and veraPDF 1.30.2 (PDF/A-3b). Where this differs from its CI: PHP 8.4, as its CI uses, in the official PHP image with Java 21 for the two checkers.

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:53073e798c8ef39ea2187e44cb67bab77894ea2509100b94c4fe3b461f7b2996` | – | junit.xml | 3 | 3 | 0 | 0 | 18 |
| Marqius Kern | `marqius/kern@sha256:2aec4b451c8dfb17477e18b5cd8165308334d92c0afd879e6b2a515d874c328f` | – | junit.xml | 3 | 3 | 0 | 0 | 12 |

Of the 3 tests that pass with Gotenberg, 3 pass with Marqius Kern.

## Passed with Gotenberg, not with Marqius Kern (0)

None.
