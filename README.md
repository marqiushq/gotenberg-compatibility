# Gotenberg compatibility: does Marqius Kern pass Gotenberg's own tests?

**Marqius Kern is a Gotenberg-compatible PDF server.** It answers Gotenberg's HTTP API on one server, both Gotenberg 8's (8.40.0) and Gotenberg 9's (9.10.3); the table below shows how much of each. Its image starts the way Gotenberg's does: the command `gotenberg` with Gotenberg's flags and environment variables, port 3000, `GET /health`, curl inside, user 1001.

**This repository checks that with other people's tests.** It runs Gotenberg's own integration tests, and the test suites of 12 client libraries and applications that call Gotenberg (the .NET client's in both its Gotenberg 8 and Gotenberg 9 forms), unchanged, against two programs: Gotenberg itself and Marqius Kern. A test counts against Marqius Kern only when it passes with Gotenberg. Every run happens on GitHub's machines, in public, and every results file is signed by the run that made it, so nobody can quietly change a number.

> Marqius Kern is a product of Simple AI LLC, which publishes these tests. The harness is open source (MIT). We publish the misses along with the matches. If anything here looks unfair to either program, open an issue.

## The results

<!-- scoreboard:start -->

**Marqius Kern 0.12.20**, tested on 6 December 2026 on GitHub's own Ubuntu 24.04 machines ([the run and its logs](https://github.com/marqiushq/gotenberg-compatibility/actions/runs/47607944178)). It passes 551 of the 552 scenarios of Gotenberg 8.40.0's own tests that pass with Gotenberg; 495 of the 540 scenarios of Gotenberg 9.10.3's own tests that pass with Gotenberg (502 when it answers Gotenberg 9's API only); 996 of the 998 client library and application tests that pass with Gotenberg.

| Test suite, run unchanged against both programs | Tests | Pass with Gotenberg | Of those, pass with Marqius Kern | Do not |
|---|--:|--:|--:|--:|
| [Gotenberg 8.40.0's own integration tests](results/marqius-kern-0.12.20/gotenberg-8.md) | 552 | 552 | 551 | 1 |
| [Gotenberg 9.10.3's own integration tests](results/marqius-kern-0.12.20/gotenberg-9.md), Marqius Kern answering both APIs | 540 | 540 | 495 | 45 |
| The same tests, Marqius Kern answering Gotenberg 9's API only (`KERN_API=9`) | 540 | 540 | 502 | 38 |
| The 12 client libraries' and applications' own tests below | 1028 | 998 | 996 | 2 |

| Client library or application | Language | Tests | Pass with Gotenberg | Of those, pass with Marqius Kern |
|---|---|--:|--:|--:|
| [Gotenberg.Sharp.API.Client](results/marqius-kern-0.12.20/sharp.md) 4.0.0 | .NET | 65 | 43 | ✓ 43 |
| [Gotenberg.Sharp.API.Client, Gotenberg 9's API](results/marqius-kern-0.12.20/sharp9.md) 4.0.0 | .NET | 65 | 59 | ✓ 59 |
| [spatie/laravel-pdf](results/marqius-kern-0.12.20/lpdf.md) 2.14.0 | PHP | 14 | 14 | ✓ 14 |
| [Paperless-ngx](results/marqius-kern-0.12.20/paper.md) 3.5.1 | Python | 8 | 8 | ✗ 6 |
| [gotenberg-client](results/marqius-kern-0.12.20/pyc.md) 1.2.0 | Python | 481 | 481 | ✓ 481 |
| [gotenberg-go-client](results/marqius-kern-0.12.20/goc.md) 8.12.0 | Go | 45 | 45 | ✓ 45 |
| [kotenberg](results/marqius-kern-0.12.20/kot.md) 1.3.5 | Kotlin | 56 | 56 | ✓ 56 |
| [gotenberg-spring](results/marqius-kern-0.12.20/spring.md) 0.4.0 | Java | – | – | Gotenberg: did not run (its setup 1) |
| [gotenberg_pdf](results/marqius-kern-0.12.20/rust.md) 0.6.0 | Rust | 225 | 225 | ✓ 225 |
| [gotenberg-kit](results/marqius-kern-0.12.20/swift.md) 0.6.3-beta.1 | Swift | 47 | 45 | ✓ 45 |
| [solidtime](results/marqius-kern-0.12.20/solid.md) 0.23.0 | PHP | 15 | 15 | ✓ 15 |
| [InvoiceShelf](results/marqius-kern-0.12.20/ishelf.md) 3.0.0-alpha.17 | PHP | 3 | 3 | ✓ 3 |
| [Haystack's Gotenberg converter](results/marqius-kern-0.12.20/hay.md) main | Python | 4 | 4 | ✓ 4 |

✓ every test that passes with Gotenberg passes with Marqius Kern too; ✗ some do not. The figures are what each test runner reported. A test that fails with Gotenberg as well is shown on the suite's page and not held against either program.

**What differs, and why.** Each test that passes with Gotenberg and not with Marqius Kern, grouped by its reason:

<details>
<summary>27 reasons, 49 tests</summary>

- **Gotenberg 8.40.0's own tests**, 1 test. On purpose. Marqius Kern stores each picture with its own compression. The scenario first checks that the PDF made without optimizeImages is larger than 300 KB; Marqius Kern's is already smaller than that, so the scenario stops at that first check.
- **Gotenberg 9.10.3's own tests**, 7 tests (Marqius Kern answering both APIs: 7). On purpose. When Marqius Kern answers both APIs, a request that carries a field Gotenberg 8 has is answered as Gotenberg 8 answers it, so that code written for Gotenberg 8 keeps working. The scenario sends such a field and expects Gotenberg 9's refusal. With KERN_API=9 (Gotenberg 9's API only) it passes.
- **Gotenberg 9.10.3's own tests**, 1 test (Marqius Kern answering both APIs: 1; answering Gotenberg 9's API only: 1). On purpose. Marqius Kern stores each picture with its own compression. The scenario first checks that the PDF made without optimizeImages is larger than 300 KB; Marqius Kern's is already smaller than that, so the scenario stops at that first check.
- **Gotenberg 9.10.3's own tests**, 1 test (Marqius Kern answering both APIs: 1). On purpose. When Marqius Kern answers both APIs, Gotenberg 8's /forms/pdfengines/ routes keep working. The scenario expects them to be gone, as they are in Gotenberg 9. With KERN_API=9 it passes.
- **Gotenberg 9.10.3's own tests**, 2 tests (Marqius Kern answering both APIs: 2; answering Gotenberg 9's API only: 2). A different answer. In Marqius Kern the Chromium allow and deny lists do not cover the files sent with the request, so the refusal the scenario expects for one of them is not logged.
- **Gotenberg 9.10.3's own tests**, 2 tests (Marqius Kern answering both APIs: 2; answering Gotenberg 9's API only: 2). A different answer. The scenario reads the page's text and expects the watermark's words in it; in Marqius Kern's PDF the watermark is not read back as page text.
- **Gotenberg 9.10.3's own tests**, 2 tests (Marqius Kern answering both APIs: 2; answering Gotenberg 9's API only: 2). A different answer. The scenario sets a memory limit and expects the conversion to be refused once it is crossed. Marqius Kern runs neither Chromium nor LibreOffice, so there is no such process to limit, and it converts the document.
- **Gotenberg 9.10.3's own tests**, 1 test (Marqius Kern answering both APIs: 1; answering Gotenberg 9's API only: 1). A different answer. A header template's style sheet that the filters refuse should fail the print; Marqius Kern leaves that style sheet out and prints the page.
- **Gotenberg 9.10.3's own tests**, 1 test (Marqius Kern answering Gotenberg 9's API only: 1). A different answer. Answering Gotenberg 9's API only, Marqius Kern answers a /forms/pdfengines/ path that Gotenberg 8 never had (the scenario's /forms/pdfengines/foo) with its own 404 message, not with Gotenberg 9's message that those routes were replaced.
- **Gotenberg 9.10.3's own tests**, 1 test (Marqius Kern answering both APIs: 1; answering Gotenberg 9's API only: 1). A different answer. For a cookie that Chromium refuses, Marqius Kern's 400 puts Gotenberg 9's message inside a longer one of its own; the scenario expects Gotenberg 9's message alone.
- **Gotenberg 9.10.3's own tests**, 1 test (Marqius Kern answering both APIs: 1; answering Gotenberg 9's API only: 1). A different answer. Marqius Kern does not send back the request's Gotenberg-Trace header on GET /version.
- **Gotenberg 9.10.3's own tests**, 1 test (Marqius Kern answering both APIs: 1; answering Gotenberg 9's API only: 1). A different answer. Marqius Kern does not send back the request's Gotenberg-Trace header on its root page (GET /).
- **Gotenberg 9.10.3's own tests**, 1 test (Marqius Kern answering both APIs: 1; answering Gotenberg 9's API only: 1). A different answer. Marqius Kern refuses a POST to /health (405) as Gotenberg does, but does not send back the request's Gotenberg-Trace header with that answer.
- **Gotenberg 9.10.3's own tests**, 1 test (Marqius Kern answering both APIs: 1; answering Gotenberg 9's API only: 1). A different answer. Marqius Kern's 404 answer does not carry the Gotenberg-Version header.
- **Gotenberg 9.10.3's own tests**, 1 test (Marqius Kern answering both APIs: 1; answering Gotenberg 9's API only: 1). A different answer. The scenario looks for Chromium's DevTools messages in the log. Marqius Kern does not run Chromium, so there are none.
- **Gotenberg 9.10.3's own tests**, 1 test (Marqius Kern answering both APIs: 1; answering Gotenberg 9's API only: 1). A different answer. The scenario looks for Chromium's start-up flags in the log. Marqius Kern does not run Chromium, so there are none.
- **Gotenberg 9.10.3's own tests**, 1 test (Marqius Kern answering both APIs: 1; answering Gotenberg 9's API only: 1). A different answer. The scenario optimizes an encrypted PDF and expects it back optimized. Marqius Kern refuses it (400), because optimizing would write the file without its encryption, and says to add a decrypt stage before the optimize, or an encrypt stage to keep one.
- **Gotenberg 9.10.3's own tests**, 8 tests (Marqius Kern answering both APIs: 8; answering Gotenberg 9's API only: 8). Not in this version. The scenario sends an HTML file to the LibreOffice route; this version of Marqius Kern converts HTML on the Chromium routes only.
- **Gotenberg 9.10.3's own tests**, 5 tests (Marqius Kern answering both APIs: 5; answering Gotenberg 9's API only: 5). Not in this version. The scenario watches the requests a page's own scripts make (fetch, XMLHttpRequest, beacons, EventSource, WebSockets, Web Workers) and the lines Gotenberg's filters log for them. This version of Marqius Kern does not make all of these requests, so a request or a log line the scenario expects is missing.
- **Gotenberg 9.10.3's own tests**, 3 tests (Marqius Kern answering both APIs: 3; answering Gotenberg 9's API only: 3). Not in this version. The /debug route, as this release of Gotenberg answers it, is not in this version of Marqius Kern.
- **Gotenberg 9.10.3's own tests**, 1 test (Marqius Kern answering both APIs: 1; answering Gotenberg 9's API only: 1). Not in this version. Marqius Kern does not run macros in Office documents, and does not start with the setting that turns them on.
- **Gotenberg 9.10.3's own tests**, 1 test (Marqius Kern answering both APIs: 1; answering Gotenberg 9's API only: 1). Not in this version. The scenario starts the server with a proxy server setting for Chromium's requests; this version of Marqius Kern does not start with that setting.
- **Gotenberg 9.10.3's own tests**, 1 test (Marqius Kern answering both APIs: 1; answering Gotenberg 9's API only: 1). Not in this version. locale is not applied to Office documents by this version of Marqius Kern, which answers 501.
- **Gotenberg 9.10.3's own tests**, 1 test (Marqius Kern answering both APIs: 1; answering Gotenberg 9's API only: 1). Not in this version. paperSize, paperWidth and paperHeight are not applied to Office documents by this version of Marqius Kern, which answers 501.
- **Gotenberg 9.10.3's own tests**, 1 test (Marqius Kern answering both APIs: 1; answering Gotenberg 9's API only: 1). Not in this version. showTrackedChanges is not applied by this version of Marqius Kern, which answers 501.
- **Paperless-ngx**, 1 test. On purpose. Paperless-ngx asks for two PDFs merged into one PDF/A file and compares its text with a copy it keeps. Gotenberg makes the PDF/A file by passing the merged PDF through LibreOffice, which lays the words out again, and the kept copy records that layout (“first   PDF   to   be   merged.”). Marqius Kern keeps the pages as they were sent, and their text reads “first PDF to be merged.”.
- **Paperless-ngx**, 1 test. On purpose. Paperless-ngx prints an email to a PDF/A file and compares its text with a copy it keeps. That copy was made by Gotenberg, whose PDF/A step passes the pages through LibreOffice, which lays the text out again. Marqius Kern keeps the pages as they were printed, so their text is laid out differently from the kept copy.

</details>

**Check these results.** Each run's files are attested by the run that made them. With the GitHub CLI, signed in:

```bash
git clone https://github.com/marqiushq/gotenberg-compatibility.git
cd gotenberg-compatibility
gh attestation verify results/marqius-kern-0.12.20/results.json -R marqiushq/gotenberg-compatibility
```

It shows the workflow, the commit and the run that made the file.

<!-- scoreboard:end -->

## What does this repository prove?

That code written for Gotenberg keeps working when it talks to Marqius Kern instead, as far as the tests of the people who wrote that code can tell:

- **Gotenberg's own tests.** Gotenberg's integration suite, at the release tested, checks Gotenberg's routes, form fields, headers and status codes, scenario by scenario. It runs here unchanged against both programs: Gotenberg 8.40.0's suite, and Gotenberg 9.10.3's.
- **Your client library's tests.** Many applications call Gotenberg through a client library: Gotenberg.Sharp.API.Client in .NET, gotenberg-client in Python, gotenberg-go-client in Go, kotenberg in Kotlin, laravel-pdf in PHP and others. Their own test suites, and those of applications such as Paperless-ngx, solidtime and InvoiceShelf, run here unchanged against both programs.

What it does not prove: that every page you print looks the same. These are the tests their authors wrote, and they check what those authors thought to check.

## What is Marqius Kern?

A PDF server that answers Gotenberg's API, built on marqius, our own document engine. It converts HTML, Markdown, URLs, Office documents and PDFs through the same routes Gotenberg has (`/forms/chromium/...`, `/forms/libreoffice/convert`, `/forms/pdfengines/...` and Gotenberg 9's `/forms/pdf/...`), with the same form fields; the results above show where its answers differ. Its image is on Docker Hub as `marqius/kern` (https://hub.docker.com/r/marqius/kern); more on https://marqius.com/gotenberg/.

## Which Gotenberg API does Marqius Kern answer: 8 or 9?

Both, on one server, so that code written for either can call it unchanged; the results above show how much of each it answers.

- **By default** `GET /version` answers `8.40.0`, and a request that says nothing of its version is answered as Gotenberg 8 answers it. A request that uses Gotenberg 9's routes or fields is answered as Gotenberg 9 answers it.
- **`KERN_GOTENBERG_VERSION=9.10.3`** makes it report 9.10.3, so that a request that says nothing of its version is answered as Gotenberg 9 answers it. Gotenberg 8's API still works.
- **`KERN_API=9`** makes it answer Gotenberg 9's API only, as Gotenberg 9 does: Gotenberg 8's routes answer 404.

Gotenberg 9.10.3's suite runs here against both of the last two settings.

## Which apps break on Gotenberg 9?

The [breakage tracker](breakage-tracker/) answers that app by app. Each self-hosted app's own Gotenberg request is sent to Gotenberg 8, Gotenberg 9 and Marqius Kern, and every answer is kept. The facts are in [`breakage-tracker/data.json`](breakage-tracker/data.json), and the page is [marqius.com/gotenberg/gotenberg-9-status](https://marqius.com/gotenberg/gotenberg-9-status/).

## Will my Gotenberg client library still work?

If it is in the table above, its own tests answer that: the last column says how many of the tests that pass with Gotenberg pass with Marqius Kern too, and each suite's page lists every one that does not, with the reason. The suites, and the commit each is pinned to, are in [`suites.tsv`](suites.tsv).

Some widely used clients (gotenberg-php, the Symfony bundle, chromiumly) test only against mocks, not a real server, so their tests cannot tell one server from another and are not here. If your library or application has tests that call a real Gotenberg and it is not here, open an issue with a link to it.

## Why does Marqius Kern not pass every test?

Each test that passes with Gotenberg and not with Marqius Kern is listed under the table, grouped by its reason, and on its suite's page with what the test runner said. The reasons are of three kinds:

- **On purpose.** Marqius Kern differs by design. For example, it keeps each picture with its own compression, so one of Gotenberg's scenarios, which expects a PDF larger than 300 KB before it is optimised, fails. And when it answers both APIs, it keeps answering a field that Gotenberg 8 has, where Gotenberg 9 refuses it.
- **A different answer.** Marqius Kern answers, but not as Gotenberg does.
- **Not in this version.** A route or option this version of Marqius Kern does not have yet; it answers 501 Not Implemented with the reason.

The reasons are kept in [`known-differences.tsv`](known-differences.tsv). A reason shows only while the failure it explains is there; a failure no line explains is shown as "reason not recorded yet", with the runner's own words.

## How are the tests run?

- **Other people's tests, unchanged.** Gotenberg's suite is fetched from Gotenberg's repository at the release's tag. Each client suite is fetched at a pinned commit and run as its own CI runs it, with the runtime its CI uses or the nearest that still installs. Where a run differs from its CI, its page says how; never so that a test passes.
- **Two programs, nothing else under test.** Gotenberg from its own image, and Marqius Kern from its own. The other services a suite needs (a database, a mail server, a web server for its test pages, its own helper images) are started as its CI starts them, the same for both programs.
- **The same bytes on every machine.** Before a run starts, each image is pinned by its digest, and every machine of the run tests those exact bytes. Each results page names the digests.
- **One program per machine.** Each job runs on a fresh GitHub machine (Ubuntu 24.04, x86-64) with one program. Gotenberg's suite is split into four groups of feature files per program, each on a machine of its own, and every scenario runs exactly once.
- **Under the name the suite expects.** Gotenberg's suite starts the image `gotenberg/<repository>:<version>` that its flags name, and client suites start names such as `gotenberg/gotenberg:8`. On each machine the image under test is tagged under those names, so no test is changed.
- **Gotenberg 9's suite twice.** Once with Marqius Kern answering both APIs and reporting 9.10.3, once answering Gotenberg 9's API only. Each is a copy of Marqius Kern's image built in the job from a two-line Dockerfile that sets the variable.
- **What counts.** A test counts against Marqius Kern only when it passes with Gotenberg in the same run. Gotenberg's suite runs a failed scenario again, up to three times, and counts it as passed if a run passes; both programs are counted that way. A test that fails with both is shown on its suite's page and not held against either.

## How do I run the tests myself?

On any Linux machine with bash, Docker, git, curl and Python 3. Each command runs one suite against one program and writes its results into the folder it is given:

```bash
git clone https://github.com/marqiushq/gotenberg-compatibility.git
cd gotenberg-compatibility

# Gotenberg 8.40.0's own tests, against marqius-kern and against Gotenberg
scripts/gotenberg-suite.sh 8.40.0 kern marqius/kern:latest out/gotenberg-8-kern
scripts/gotenberg-suite.sh 8.40.0 gotenberg gotenberg/gotenberg:8.40.0 out/gotenberg-8-gotenberg

# Gotenberg 9.10.3's own tests: marqius-kern answering both APIs, then Gotenberg 9's API only
scripts/gotenberg-suite.sh 9.10.3 kern marqius/kern:latest out/gotenberg-9-kern
scripts/gotenberg-suite.sh 9.10.3 kern-9 marqius/kern:latest out/gotenberg-9-kern-9
scripts/gotenberg-suite.sh 9.10.3 gotenberg gotenberg/gotenberg:9.10.3 out/gotenberg-9-gotenberg

# A client library's own tests, here the Python client's ("-" is the Gotenberg release it is compared against)
scripts/clients.sh pyc kern marqius/kern:latest out/pyc-kern
scripts/clients.sh pyc gotenberg - out/pyc-gotenberg

# The scoreboard of what ran
python3 scripts/score.py out
```

Gotenberg 8.40.0's whole suite takes about ten minutes on a machine with four cores, setup included. Each script's first lines say what it takes and what it writes. To run everything on GitHub, fork this repository and run the **Scoreboard** workflow from the Actions tab.

## How do I know nobody changed the results?

Every file a run files under [`results/`](results/) is attested by that run: GitHub signs a statement that this repository's workflow made the file, from which commit and in which run. Check one with the GitHub CLI, signed in:

```bash
gh attestation verify results/marqius-kern-<version>/results.json -R marqiushq/gotenberg-compatibility
```

Each run's logs stay public on the Actions tab, so anyone can read the output behind every number.

## When do the tests run?

At each Marqius Kern release, the same day; every Sunday, with the latest Marqius Kern, so that a change in the world shows within a week; and by hand. Each run files its results under [`results/`](results/) and rewrites the table above. [`results/history.tsv`](results/history.tsv) keeps one line per run.

## How do I switch to Marqius Kern?

Your PDFs keep working as they are, from a container about fifteen times smaller, with no browser or office suite to keep patched. The switch is one name: change the image where you start Gotenberg and keep everything else, the port, the routes, the flags and the environment variables. With Docker:

```bash
docker run --rm -p 3000:3000 marqius/kern:latest
```

Your code keeps calling `http://localhost:3000` as before, and no key is needed to start. If it was written for Gotenberg 9, add `-e KERN_GOTENBERG_VERSION=9.10.3`, so that Marqius Kern reports 9.10.3 and answers a request that says nothing of its version as Gotenberg 9 does.

On Railway, the same in one click. The template gives it a public HTTPS address and a generated password:

[![Deploy on Railway](https://railway.com/button.svg)](https://railway.com/new/template/marqius-kern?utm_medium=integration&utm_source=button&utm_campaign=marqius-kern)

## Licence

The harness in this repository (its scripts, workflows and lists) is under the [MIT licence](LICENSE). The test suites it runs belong to their authors and keep their own licences: Gotenberg's integration tests are fetched from Gotenberg's repository at the release tested, and each client library's or application's tests from its own repository, when a run starts; none of them is copied here. Gotenberg is published by its authors under the MIT licence.

Marqius Kern is proprietary software from Simple AI LLC. The free Community licence covers personal, teaching and open-source use. Anything done by or for a business needs a paid licence: [marqius.com/licence/marqius-kern](https://marqius.com/licence/marqius-kern).

These tests are not affiliated with or endorsed by the Gotenberg project or by the maintainers of the libraries and applications they run. Questions: open an issue, or write to hello@marqius.com.
