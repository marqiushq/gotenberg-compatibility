# Paperless-ngx: its own tests against Gotenberg and marqius-kern 0.12.18

Run of 30 November 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/46484186568

The suite: [paperless-ngx/paperless-ngx at v3.5.1](https://github.com/paperless-ngx/paperless-ngx/tree/35b0439195bbdb87a6d519152e6782abe0720c3b) (commit `35b0439195bb`), run as its own CI runs it: its live tests that need Gotenberg (`pytest -m gotenberg` with `PAPERLESS_CI_TEST=1`), with its CI's compose file (Gotenberg, Tika, GreenMail and nginx) and its own settings for Gotenberg. Where this differs from its CI: Python 3.13, one of the four its CI uses.

| Program | Image tested | Variables added | Runner's report | Tests | Passed | Failed | Skipped | Seconds |
|---|---|---|---|--:|--:|--:|--:|--:|
| Gotenberg | `gotenberg/gotenberg@sha256:53073e798c8ef39ea2187e44cb67bab77894ea2509100b94c4fe3b461f7b2996` | – | junit.xml | 8 | 8 | 0 | 0 | 58 |
| marqius-kern | `marqius/kern@sha256:1c5d58c46382bc635e72c9d911d4c0721a3e7ebbe213038eb246683cd516116d` | – | junit.xml | 8 | 6 | 2 | 0 | 55 |

Of the 8 tests that pass with Gotenberg, 6 pass with marqius-kern.

## Passed with Gotenberg, not with marqius-kern (2)

| Test | marqius-kern | What the test runner says | Why |
|---|---|---|---|
| `src.paperless.tests.parsers.test_mail_parser_live.TestParserLive::test_generate_pdf_from_mail` | failed | AssertionError: assert '            From Name <someone@example.de>                                   2022-10-15 09:23\n        Subject HTML M...e Text\n\n\n\n\n               This image should not be shown.\n\nand an embedded image.\n\nParagraph unchanged.\n\x0c' in '         From Name <someone@exa… | On purpose: Paperless-ngx prints an email to a PDF/A file and compares its text with a copy it keeps. That copy was made by Gotenberg, whose PDF/A step passes the pages through LibreOffice, which lays the text out again. marqius-kern keeps the pages as they were printed, so their text is laid out differently from the kept copy. |
| `src.paperless.tests.parsers.test_mail_parser_live.TestParserLive::test_generate_pdf_gotenberg_merging` | failed | AssertionError: assert 'first   PDF ...merged.\n\x0c' == 'first PDF to...merged.\n\x0c' / - first PDF to be merged. / + first   PDF   to   be   merged. / ?       ++    ++   ++  ++ / - second PDF to be merged. / + second PDF   to   be   merged. / ?            ++   ++  ++ / self = <paperless.tests.pa… | On purpose: Paperless-ngx asks for two PDFs merged into one PDF/A file and compares its text with a copy it keeps. Gotenberg makes the PDF/A file by passing the merged PDF through LibreOffice, which lays the words out again, and the kept copy records that layout (“first   PDF   to   be   merged.”). marqius-kern keeps the pages as they were sent, and their text reads “first PDF to be merged.”. |
