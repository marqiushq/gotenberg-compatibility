# Gotenberg's security advisories, checked against Marqius Kern

Marqius Kern answers Gotenberg's HTTP API, so the security advisories Gotenberg publishes are a list of the ways a server like it can be attacked. On 1 December 2026 we checked the 49 advisories Gotenberg had published against Marqius Kern's source and tests. Seven applied, and all seven are fixed in Marqius Kern 0.12.20, released the same day. Gotenberg published a 50th advisory that evening; it was checked on 2 December and is in the table too.

This folder holds the evidence:

- **[The verdict on each of the 50 advisories](#all-50-advisories)**, below, and as data in [advisories.tsv](advisories.tsv).
- **[The tests](check/)** of the seven fixes, and of two cases that were defended before them without a test: a script anyone can run against Marqius Kern's images.
- **[What the tests found](results/)** in the images of Marqius Kern 0.12.19 and 0.12.20, as published on Docker Hub.

## The count

| Marqius Kern 0.12.20 | Advisories |
|---|--:|
| Fixed in 0.12.20 | 7 |
| Defended, and a test shows it | 18 |
| Defended, with no test of its own | 4 |
| Cannot apply: the program the advisory is about is not in Marqius Kern | 21 |
| **All** | **50** |

47 of the 50 advisories concern Gotenberg 8. Three concern Gotenberg 9 alone ([GHSA-46q8-5hgc-jxxj](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-46q8-5hgc-jxxj), [GHSA-wgff-j5rr-qrxv](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-wgff-j5rr-qrxv) and [GHSA-mpvc-5c48-6c4r](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-mpvc-5c48-6c4r)). Marqius Kern answers both Gotenberg 8's API and Gotenberg 9's, so all 50 were checked.

The 21 that cannot apply are about programs Gotenberg runs and Marqius Kern does not: ExifTool, QPDF, LibreOffice, Chromium (its DevTools, and the requests a page's scripts make in a browser); two are about the way Gotenberg's Go server shares one request's state between its parts. Neither image holds any of those programs ([results/contents.txt](results/contents.txt)), and Marqius Kern's server shares no request that way.

## Before and after

The nine tests in [check/advisories.py](check/advisories.py), run inside the images of Marqius Kern 0.12.19 and 0.12.20 from Docker Hub, by their digests ([results/digests.txt](results/digests.txt)), on 2 December 2026, on an Ubuntu 26.04 machine with 4 CPUs and 8 GB of memory. The whole output: [0.12.19](results/marqius-kern-0.12.19.txt), [0.12.20](results/marqius-kern-0.12.20.txt).

| Fix | Advisories | What the test does | Marqius Kern 0.12.19 | Marqius Kern 0.12.20 |
|---|---|---|---|---|
| 1 | GHSA-frhv-f8pq-h8g2, GHSA-86m8-88fq-xfxp | With `API_DOWNLOAD_FROM_DENY_PRIVATE_IPS` on, downloadFrom asks for 16 addresses that are not on the internet (documentation, Teredo, NAT64's local prefix, segment routing, site-local, 127.0.0.1 in octal and as a number), and a webhook for one | Tried 192.0.2.1 until the request's time limit: 400 after 30 s | Each refused at once: 403 |
| 2 | GHSA-5q7p-7jgv-ww56, GHSA-5353-8cwj-gfcj | Deny lists naming 169.254.x and 127.x, addresses written `HTTP://…`, `a@…` or in octal; an allow list naming trusted.example.com, the address `trusted.example.com@127.0.0.1` | Asked for `HTTP://169.254.169.254/latest/meta-data/` although the deny list names it (no answer here: 400 after 15 s) | Each refused at once: 403; nothing fetched |
| 3 | GHSA-46q8-5hgc-jxxj | A form of 20,000 files all named `a.pdf`, with a 20 s time limit, on Gotenberg 8's merge route and on Gotenberg 9's | Gotenberg 8's route: 400 in 1.0 s. Gotenberg 9's: no answer within 120 s | 400 in 0.8 s and in 0.7 s |
| 4 | GHSA-46q8-5hgc-jxxj | Split a 2-page PDF with the page range `1-z` written 40,000 times | 200: a PDF of 80,000 pages | 400 at once; `1,1,z` still gives 3 pages |
| 5 | GHSA-wgff-j5rr-qrxv | extract-attachments on a 10 KB PDF whose attachment unpacks to 600 MiB (packed with Flate, then RunLength) | 200: the 600 MiB sent back; the server held 1,680 MiB at its peak | 400, in the words of Gotenberg 9's PDF library; peak 564 MiB, or 116 MiB with `--pdf-max-stream-bytes=32MiB` |
| 6 | GHSA-6vqw-2jgm-4x88 (memory) | downloadFrom of three 120 MiB files; a 0.3 MB ZIP unpacking to 300 MiB, under `archives` | The server held 567 MiB for the downloads | 22 MiB and 21 MiB at the peak: each file is written to disk as it arrives |
| 7 | GHSA-g85v-3gpx-4gw5 | Three webhook requests whose cookies and headers are invalid and carry secrets, on both APIs | The secrets in 3 log lines | In no log line; the 400 sent to the request's error or events address still names them |
| | (defended) | A downloadFrom redirect into 127.0.0.2 and into fec0::1, with private addresses refused | 403 | 403 |
| | (defended) | `FILE:///etc/passwd` in capitals: on the URL route, in a page, in downloadFrom | 400 on the URL route; not drawn; not fetched | The same |

The seven fixes close the seven advisories marked *Fixed in 0.12.20*. The sixth also bounds the memory that GHSA-6vqw-2jgm-4x88 is about, whose fan-out was already defended. Peak memory is the server process's own peak (VmHWM), read from `/proc` when each test ends.

## Run it yourself

With Docker, and 4 GB of memory for it (0.12.19 holds up to 1.7 GB in test 5):

```bash
git clone https://github.com/marqiushq/gotenberg-compatibility.git
cd gotenberg-compatibility/advisories/check
docker build --build-arg IMAGE=marqius/kern:0.12.20 -t kern-advisories:0.12.20 .
docker run --rm kern-advisories:0.12.20
```

It takes under 20 seconds on 0.12.20, and about 3 minutes on 0.12.19, which waits out test 3. Give `IMAGE` another tag, such as `marqius/kern:0.12.19`, or a digest from [results/digests.txt](results/digests.txt) for the very image checked here. The [Dockerfile](check/Dockerfile) adds Python 3 and poppler to the image and runs the tests as the image's own user.

The tests are copied from Marqius Kern's own test suite (`tests/kern.py` of Marqius Kern 0.12.20) with their conditions unchanged. Here each one also prints what every request got, and memory is read from `/proc`. That suite is in Marqius Kern's source, which is not public.

## All 50 advisories

As of 2 December 2026. Grouped by verdict, newest first; the rating is Gotenberg's.

**Tested by:** *unit* means Marqius Kern's unit tests; *security suite* means Marqius Kern's own security tests (the nine in [check/](check/) are among them); *Gotenberg 8 suite* and *Gotenberg 9 suite* mean the scenarios of Gotenberg 8.40.0's and 9.10.3's own tests, run against Marqius Kern 0.12.20 in this repository ([8.40.0](../results/marqius-kern-0.12.20/gotenberg-8.md), [9.10.3](../results/marqius-kern-0.12.20/gotenberg-9.md)). "Added in 0.12.20" marks a test that release brought.

| Advisory | Rating | Published | What Gotenberg reported | Marqius Kern 0.12.20 | Why | Tested by |
| --- | --- | --- | --- | --- | --- | --- |
| [GHSA-46q8-5hgc-jxxj](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-46q8-5hgc-jxxj) | high | 2026-11-22 | CPU and memory work outlives the request's time limit | Fixed in 0.12.20 | Many files of one name took time growing with the square of their number, before the time limit applied; repeated page ranges could ask for gigabytes. Both are now bounded. | unit; security suite |
| [GHSA-wgff-j5rr-qrxv](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-wgff-j5rr-qrxv) | medium | 2026-11-22 | Extracted attachments decompressed without a size limit | Fixed in 0.12.20 | Some filters had no limit, and `--pdf-max-stream-bytes` had no effect. One budget now covers all of a stream's filters, and 16 times it a request. | unit; security suite |
| [GHSA-frhv-f8pq-h8g2](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-frhv-f8pq-h8g2) | high | 2026-11-11 | IPv6 benchmarking range treated as public | Fixed in 0.12.20 | With a private-address switch on, special ranges such as 2001:2::/48 and Teredo were allowed. Every range Gotenberg 8.40.0 refuses is now refused. | unit; security suite |
| [GHSA-5353-8cwj-gfcj](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-5353-8cwj-gfcj) | high | 2026-11-11 | Allow-list prefix match skips the private-address check | Fixed in 0.12.20 | A user name before `@` could satisfy an allow prefix. Lists now match the normalised address, without the user name. | unit; security suite |
| [GHSA-g85v-3gpx-4gw5](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-g85v-3gpx-4gw5) | low | 2026-11-10 | Cookie and field values written to error logs | Fixed in 0.12.20 | A failed webhook request logged the values it carried. Log lines no longer quote a field's value. | unit; security suite |
| [GHSA-86m8-88fq-xfxp](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-86m8-88fq-xfxp) | high | 2026-05-29 | 6to4, NAT64 and site-local addresses pass the address filter | Fixed in 0.12.20 | 6to4, NAT64 and IPv4-mapped forms were already judged by the address inside; 64:ff9b:1::/48 was missing and is now refused. | unit; security suite |
| [GHSA-5q7p-7jgv-ww56](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-5q7p-7jgv-ww56) | critical | 2026-04-30 | Capitals in the scheme bypass webhook and downloadFrom deny-lists | Fixed in 0.12.20 | The private-address check was already safe, but an operator's own patterns saw the address as typed. They now see it normalised. | unit; security suite |
| [GHSA-mpvc-5c48-6c4r](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-mpvc-5c48-6c4r) | low | 2026-11-22 | Attachment file names can climb out of folders | Defended and tested | Names are made portable, as Gotenberg 9 makes them. | unit (added in 0.12.20) |
| [GHSA-vx35-gjgc-xcch](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-vx35-gjgc-xcch) | medium | 2026-11-22 | Windows drive names in ZIP entry names | Defended and tested | ZIP entry names are made portable. | unit; security suite |
| [GHSA-2m5g-g83x-jqp7](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-2m5g-g83x-jqp7) | high | 2026-11-22 | Unbounded template execution on Markdown routes | Defended and tested | The page is read as Markdown and never run as a template. | unit; security suite |
| [GHSA-6vqw-2jgm-4x88](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-6vqw-2jgm-4x88) | high | 2026-11-11 | Unbounded downloadFrom fan-out exhausts memory | Defended and tested | Downloads run in batches with a time limit per try; since 0.12.20 each is written to disk as it arrives. | security suite (added in 0.12.20) |
| [GHSA-h9q7-3g27-7rch](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-h9q7-3g27-7rch) | high | 2026-11-11 | Uploaded files stay on disk after requests | Defended and tested | Uploads go to a private request folder, removed when the request ends. | security suite |
| [GHSA-r6fp-5m9v-39f6](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-r6fp-5m9v-39f6) | high | 2026-11-11 | Name cleaning missed one of four file-name inputs | Defended and tested | Every name, the output name included, is cut at `/` and `\`. | Gotenberg 8 suite |
| [GHSA-r5q4-fv96-gxg7](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-r5q4-fv96-gxg7) | medium | 2026-10-15 | Body limit applied only after parsing | Defended and tested | A body over the limit is refused before it is read; chunked bodies are counted as they arrive. | unit; Gotenberg 9 suite |
| [GHSA-74q8-m7f5-9mjr](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-74q8-m7f5-9mjr) | medium | 2026-10-15 | Cookies shared across conversions | Defended and tested | Each request has its own cookies unless the operator asks for a shared context. | security suite; Gotenberg 8 and 9 suites |
| [GHSA-vp73-vjw8-8f32](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-vp73-vjw8-8f32) | high | 2026-05-29 | Race condition in downloadFrom crashes the server | Defended and tested | Each download returns its own result; nothing is shared between them. | security suite |
| [GHSA-hwc4-gmrw-5222](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-hwc4-gmrw-5222) | high | 2026-05-29 | Backslashes in upload names climb out of ZIP folders | Defended and tested | Only the last part after `/` or `\` is kept. | security suite; Gotenberg 8 and 9 suites |
| [GHSA-2pmr-289p-44r3](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-2pmr-289p-44r3) | medium | 2026-04-30 | DNS rebinding bypasses the address check | Defended and tested | Addresses are checked when dialled, and only checked addresses are dialled. | unit (added in 0.12.20) |
| [GHSA-3cv5-q585-h563](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-3cv5-q585-h563) | medium | 2026-04-30 | Stamp and watermark expressions read server files | Defended and tested | A PDF or image stamp must be an uploaded file; the expression is never a path. | security suite; Gotenberg 8 suite |
| [GHSA-g924-cjx7-2rjw](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-g924-cjx7-2rjw) | medium | 2026-04-30 | URL routes read other requests' files through `file://` | Defended and tested | `file:` addresses are refused on the URL routes, and each request's folder is private. | security suite; Gotenberg 8 and 9 suites |
| [GHSA-4vmc-gm8v-m35h](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-4vmc-gm8v-m35h) | critical | 2026-04-30 | IPv4-mapped addresses bypass the downloadFrom and webhook filters | Defended and tested | With the private-address switch on, refusal goes by the resolved address, IPv4-mapped forms included. | unit; security suite; Gotenberg 9 suite |
| [GHSA-chwh-f6gm-r836](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-chwh-f6gm-r836) | high | 2026-04-30 | Redirects bypass the URL route's deny-list | Defended and tested | Every redirect is judged again before it is followed, on downloadFrom too. | security suite; Gotenberg 8 and 9 suites |
| [GHSA-5vh4-rgv7-p9g4](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-5vh4-rgv7-p9g4) | high | 2026-04-30 | Webhook addresses not filtered | Defended and tested | Webhook addresses pass the allow and deny lists and the private-address switch. | security suite; Gotenberg 9 suite |
| [GHSA-jjwv-57xh-xr6r](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-jjwv-57xh-xr6r) | high | 2026-03-28 | `FILE:` in capitals bypasses the deny-list | Defended and tested | Addresses are read in lower case before `file:` is refused. | security suite (added in 0.12.20) |
| [GHSA-rh2x-ccvw-q7r3](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-rh2x-ccvw-q7r3) | high | 2024-07-17 | Default deny-list too permissive | Defended and tested | No frames are drawn, and local files are read only from the request's own folder. | security suite; Gotenberg 8 and 9 suites |
| [GHSA-cfqv-cv4g-hw85](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-cfqv-cv4g-hw85) | critical | 2026-11-11 | Chromium accepts compromised eMudhra intermediates | Defended, no dedicated test | No Chromium. The program trusts only its built-in store, which holds none of the roots named (emSign ECC Root CA - G3, emSign Root TLS CA - G3, AAA Certificate Services). | none |
| [GHSA-j8fr-73jx-33w9](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-j8fr-73jx-33w9) | high | 2026-11-11 | Images trust compromised eMudhra roots | Defended, no dedicated test | As above; the image's system certificates serve only curl, kept for health checks. | none |
| [GHSA-fqg9-x2xw-5crx](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-fqg9-x2xw-5crx) | high | 2026-11-11 | IPv6 zone identifiers reopen blocked ranges | Defended, no dedicated test | Not reachable: the address parser refuses zone identifiers, and the check compares bare addresses. | none |
| [GHSA-fmwg-qcqh-m992](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-fmwg-qcqh-m992) | high | 2026-04-06 | Slow patterns in extraHttpHeaders scopes | Defended, no dedicated test | Rust's pattern engine runs in linear time; headers and scopes are capped, and a conversion stops at its deadline. | security suite checks scopes work; none for slow patterns |
| [GHSA-3v3v-7mvv-p8cw](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-3v3v-7mvv-p8cw) | critical | 2026-12-01 | Signed documents make LibreOffice send requests past its filters | Cannot apply | No LibreOffice. Signature files are not read, and nothing fetches certificate addresses. | none (code read on 2 December) |
| [GHSA-f47w-2mr6-4rwm](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-f47w-2mr6-4rwm) | low | 2026-11-22 | LibreOffice HTTPS requests ignore path rules | Cannot apply | No LibreOffice; page resources are judged on their full address. | Gotenberg 9 suite |
| [GHSA-w3mr-8whx-jc49](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-w3mr-8whx-jc49) | high | 2026-11-22 | Web Workers read files when file access is on | Cannot apply | Page scripts fetch nothing, and the file-access switch has no effect. | security suite |
| [GHSA-7wvh-7j69-w56q](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-7wvh-7j69-w56q) | medium | 2026-11-22 | Chromium DevTools reachable from conversion content | Cannot apply | No browser and no DevTools port; each conversion is its own process. | none |
| [GHSA-2hmf-8jxv-q3p7](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-2hmf-8jxv-q3p7) | medium | 2026-11-22 | Answer sent to the wrong request after a timeout | Cannot apply | Each answer is written by the thread that owns its connection. | none |
| [GHSA-gpf4-wmvf-cgjw](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-gpf4-wmvf-cgjw) | critical | 2026-11-11 | ExifTool option alias runs commands | Cannot apply | No ExifTool: the engine writes PDF metadata itself, escaped, and keeps Gotenberg's input rules. | security suite; Gotenberg 8 suite |
| [GHSA-r77c-ghhj-665p](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-r77c-ghhj-665p) | high | 2026-11-11 | QPDF argument files read server files through passwords | Cannot apply | No QPDF: encryption is built in, and `@/etc/passwd` is just a password. | security suite |
| [GHSA-pr34-75c7-f9h3](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-pr34-75c7-f9h3) | medium | 2026-11-11 | Host-resolver rules switch off the WebSocket address check | Cannot apply | Page scripts open no sockets. | security suite; Gotenberg 8 and 9 suites |
| [GHSA-8g49-v2h4-f554](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-8g49-v2h4-f554) | high | 2026-11-11 | WebSocket deny-list judged on the proxy address only | Cannot apply | Page scripts open no sockets; page resources are judged on their full address. | security suite; Gotenberg 8 and 9 suites |
| [GHSA-r8qw-3cgc-wqc9](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-r8qw-3cgc-wqc9) | high | 2026-11-11 | Default deny-list lets scripts run in a DevTools context | Cannot apply | No DevTools; the URL route takes http and https only. | security suite |
| [GHSA-xpq6-ff62-h26h](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-xpq6-ff62-h26h) | medium | 2026-11-11 | WebSocket handshake bypasses the address filter | Cannot apply | Page scripts open no sockets. | security suite; Gotenberg 8 and 9 suites |
| [GHSA-wwc9-3q69-2vrm](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-wwc9-3q69-2vrm) | high | 2026-11-11 | LibreOffice data mappings leak files and send requests | Cannot apply | No LibreOffice; the spreadsheet reader has no data provider. | none |
| [GHSA-73vq-mh8c-27wg](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-73vq-mh8c-27wg) | medium | 2026-10-15 | WebSocket connections bypass the allow-list | Cannot apply | Page scripts open no sockets. | security suite; Gotenberg 8 and 9 suites |
| [GHSA-2mrg-35hw-x3x9](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-2mrg-35hw-x3x9) | high | 2026-06-17 | LibreOffice documents make the server send requests | Cannot apply | No LibreOffice; Office readers fetch nothing, and linked pictures are not drawn. | security suite; Gotenberg 8 and 9 suites |
| [GHSA-62p3-hvxx-fxg4](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-62p3-hvxx-fxg4) | high | 2026-05-01 | ExifTool group prefixes rename and move files | Cannot apply | No ExifTool; dangerous tag names are refused with any prefix. | security suite; Gotenberg 8 suite |
| [GHSA-rm4c-xj6x-49mw](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-rm4c-xj6x-49mw) | high | 2026-04-30 | LibreOffice fetches external references | Cannot apply | No LibreOffice; Office readers fetch nothing. | security suite; Gotenberg 8 and 9 suites |
| [GHSA-r33j-c622-r6qp](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-r33j-c622-r6qp) | high | 2026-04-30 | Webhook work reuses a recycled request context | Cannot apply | No pooled context: each webhook conversion has its own request. | security suite; Gotenberg 8 and 9 suites |
| [GHSA-7v3r-m9c8-r855](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-7v3r-m9c8-r855) | high | 2026-04-30 | ExifTool group prefixes bypass the tag blocklist | Cannot apply | No ExifTool; prefixes are stripped before the check. | security suite; Gotenberg 8 suite |
| [GHSA-q7r4-hc83-hf2q](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-q7r4-hc83-hf2q) | critical | 2026-04-30 | Line breaks in metadata values inject ExifTool arguments | Cannot apply | No ExifTool; line breaks in metadata are refused. | security suite; Gotenberg 8 suite |
| [GHSA-rqgh-gxv4-6657](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-rqgh-gxv4-6657) | critical | 2026-04-30 | Metadata keys inject ExifTool commands | Cannot apply | No ExifTool; keys must match a strict pattern. | none |
| [GHSA-qmwh-9m9c-h36m](https://github.com/gotenberg/gotenberg/security/advisories/GHSA-qmwh-9m9c-h36m) | high | 2026-04-06 | ExifTool file-write blocklist incomplete | Cannot apply | No ExifTool; dangerous tags, HardLink and SymLink included, are refused in any letter case. | none |
