# Gotenberg 8.40.0's own integration tests: Gotenberg 8.40.0 and Marqius Kern 0.12.20

Run of 2 December 2026 on GitHub's Ubuntu 24.04 machines: https://github.com/marqiushq/gotenberg-compatibility/actions/runs/46939199196

The suite is Gotenberg's own ([test/integration at v8.40.0](https://github.com/gotenberg/gotenberg/tree/v8.40.0/test/integration)), run unchanged. Each program is tagged on its machine under the name the suite starts, `gotenberg/<repository>:<version>`. A scenario that fails is run again by the suite itself, up to three times; it counts as passed if a run passes.

## The programs

| Program | Image tested | As the suite starts it | Variables added | Says it is (GET /version) |
|---|---|---|---|---|
| Gotenberg | `gotenberg/gotenberg@sha256:53073e798c8ef39ea2187e44cb67bab77894ea2509100b94c4fe3b461f7b2996` | `gotenberg/gotenberg:8.40.0` | – | 8.40.0 |
| Marqius Kern | `marqius/kern@sha256:2aec4b451c8dfb17477e18b5cd8165308334d92c0afd879e6b2a515d874c328f` | `gotenberg/marqius-kern:8.40.0` | – | 8.40.0 |

## Results

| Program | Scenarios | Passed | Failed | Passed on a retry | Undefined or pending | Machines without results |
|---|--:|--:|--:|--:|--:|---|
| Gotenberg | 552 | 552 | 0 | 0 | 0 | – |
| Marqius Kern | 552 | 551 | 1 | 1 | 0 | – |

## By feature file

| Feature file | Scenarios | Gotenberg passed | Marqius Kern passed |
|---|--:|--:|--:|
| [chromium_concurrent.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/chromium_concurrent.feature) | 2 | 2 | 2 |
| [chromium_convert_html.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/chromium_convert_html.feature) | 70 | 70 | 69 |
| [chromium_convert_markdown.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/chromium_convert_markdown.feature) | 43 | 43 | 43 |
| [chromium_convert_url.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/chromium_convert_url.feature) | 67 | 67 | 67 |
| [chromium_image_deduplication.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/chromium_image_deduplication.feature) | 2 | 2 | 2 |
| [chromium_screenshot_html.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/chromium_screenshot_html.feature) | 18 | 18 | 18 |
| [chromium_screenshot_markdown.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/chromium_screenshot_markdown.feature) | 7 | 7 | 7 |
| [chromium_screenshot_url.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/chromium_screenshot_url.feature) | 15 | 15 | 15 |
| [debug.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/debug.feature) | 7 | 7 | 7 |
| [health.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/health.feature) | 11 | 11 | 11 |
| [libreoffice_convert.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/libreoffice_convert.feature) | 51 | 51 | 51 |
| [output_filename.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/output_filename.feature) | 4 | 4 | 4 |
| [pdfengines_bookmarks.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/pdfengines_bookmarks.feature) | 20 | 20 | 20 |
| [pdfengines_convert.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/pdfengines_convert.feature) | 14 | 14 | 14 |
| [pdfengines_embed.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/pdfengines_embed.feature) | 6 | 6 | 6 |
| [pdfengines_encrypt.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/pdfengines_encrypt.feature) | 20 | 20 | 20 |
| [pdfengines_flatten.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/pdfengines_flatten.feature) | 12 | 12 | 12 |
| [pdfengines_merge.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/pdfengines_merge.feature) | 34 | 34 | 34 |
| [pdfengines_metadata.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/pdfengines_metadata.feature) | 22 | 22 | 22 |
| [pdfengines_optimize.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/pdfengines_optimize.feature) | 6 | 6 | 6 |
| [pdfengines_rotate.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/pdfengines_rotate.feature) | 16 | 16 | 16 |
| [pdfengines_split.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/pdfengines_split.feature) | 34 | 34 | 34 |
| [pdfengines_stamp.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/pdfengines_stamp.feature) | 21 | 21 | 21 |
| [pdfengines_watermark.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/pdfengines_watermark.feature) | 21 | 21 | 21 |
| [prometheus_metrics.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/prometheus_metrics.feature) | 8 | 8 | 8 |
| [root.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/root.feature) | 9 | 9 | 9 |
| [version.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/version.feature) | 4 | 4 | 4 |
| [webhook.feature](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/webhook.feature) | 8 | 8 | 8 |

## Passed with Gotenberg, not with Marqius Kern (1)

| Scenario | What the suite says | Why |
|---|---|---|
| [chromium_convert_html.feature:1341](https://github.com/gotenberg/gotenberg/blob/v8.40.0/test/integration/features/chromium_convert_html.feature#L1341) POST /forms/chromium/convert/html (Optimize Images) | expected foo.pdf (62333 bytes) to be larger than 300 KB | On purpose: Marqius Kern stores each picture with its own compression. The scenario first checks that the PDF made without optimizeImages is larger than 300 KB; Marqius Kern's is already smaller than that, so the scenario stops at that first check. |

## Passed on the suite's own retry

- Marqius Kern: pdfengines_bookmarks.feature: POST /forms/pdfengines/bookmarks/write (Webhook)

## The machines

| Program | Machine | Seconds |
|---|---|--:|
| Gotenberg | 1/4 | 87 |
| Gotenberg | 2/4 | 118 |
| Gotenberg | 3/4 | 112 |
| Gotenberg | 4/4 | 95 |
| Marqius Kern | 1/4 | 65 |
| Marqius Kern | 2/4 | 43 |
| Marqius Kern | 3/4 | 82 |
| Marqius Kern | 4/4 | 72 |
