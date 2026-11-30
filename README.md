# Gotenberg compatibility: does marqius-kern pass Gotenberg's own tests?

**marqius-kern is a Gotenberg-compatible PDF server.** It answers Gotenberg's HTTP API on one server, both Gotenberg 8's (8.40.0) and Gotenberg 9's (9.10.3); the table below shows how much of each. Its image starts the way Gotenberg's does: the command `gotenberg` with Gotenberg's flags and environment variables, port 3000, `GET /health`, curl inside, user 1001.

**This repository checks that with other people's tests.** It runs Gotenberg's own integration tests, and the test suites of 12 client libraries and applications that call Gotenberg (the .NET client's in both its Gotenberg 8 and Gotenberg 9 forms), unchanged, against two programs: Gotenberg itself and marqius-kern. A test counts against marqius-kern only when it passes with Gotenberg. Every run happens on GitHub's machines, in public, and every results file is signed by the run that made it, so nobody can quietly change a number.

> marqius-kern is a product of Simple AI LLC, which publishes these tests. The harness is open source (MIT). We publish the misses along with the matches. If anything here looks unfair to either program, open an issue.

## The results

<!-- scoreboard:start -->

**marqius-kern {{kern_version}}**, tested on {{date}} on GitHub's own Ubuntu 24.04 machines ([the run and its logs]({{run_url}})). {{headline}}

| Test suite, run unchanged against both programs | Tests | Pass with Gotenberg | Of those, pass with marqius-kern | Do not |
|---|--:|--:|--:|--:|
| [Gotenberg {{gotenberg_8}}'s own integration tests]({{page_gotenberg_8}}) | {{tests_8}} | {{gotenberg_8_passed}} | {{kern_8_passed}} | {{kern_8_failed}} |
| [Gotenberg {{gotenberg_9}}'s own integration tests]({{page_gotenberg_9}}), marqius-kern answering both APIs | {{tests_9}} | {{gotenberg_9_passed}} | {{kern_9_passed}} | {{kern_9_failed}} |
| The same tests, marqius-kern answering Gotenberg 9's API only (`KERN_API=9`) | {{tests_9}} | {{gotenberg_9_passed}} | {{kern_9_only_passed}} | {{kern_9_only_failed}} |
| The {{clients_count}} client libraries' and applications' own tests below | {{clients_tests}} | {{clients_gotenberg_passed}} | {{clients_kern_passed}} | {{clients_kern_failed}} |

{{clients_table}}

✓ every test that passes with Gotenberg passes with marqius-kern too; ✗ some do not. The figures are what each test runner reported. A test that fails with Gotenberg as well is shown on the suite's page and not held against either program.

{{differences}}

{{check}}

<!-- scoreboard:end -->

## What does this repository prove?

That code written for Gotenberg keeps working when it talks to marqius-kern instead, as far as the tests of the people who wrote that code can tell:

- **Gotenberg's own tests.** Gotenberg's integration suite, at the release tested, checks Gotenberg's routes, form fields, headers and status codes, scenario by scenario. It runs here unchanged against both programs: Gotenberg 8.40.0's suite, and Gotenberg 9.10.3's.
- **Your client library's tests.** Many applications call Gotenberg through a client library: Gotenberg.Sharp.API.Client in .NET, gotenberg-client in Python, gotenberg-go-client in Go, kotenberg in Kotlin, laravel-pdf in PHP and others. Their own test suites, and those of applications such as Paperless-ngx, solidtime and InvoiceShelf, run here unchanged against both programs.

What it does not prove: that every page you print looks the same. These are the tests their authors wrote, and they check what those authors thought to check.

## What is marqius-kern?

A PDF server that answers Gotenberg's API, built on marqius, our own document engine. It converts HTML, Markdown, URLs, Office documents and PDFs through the same routes Gotenberg has (`/forms/chromium/...`, `/forms/libreoffice/convert`, `/forms/pdfengines/...` and Gotenberg 9's `/forms/pdf/...`), with the same form fields; the results above show where its answers differ. Its image is on Docker Hub as `marqius/kern` (https://hub.docker.com/r/marqius/kern); more on https://marqius.com/gotenberg/.

## Which Gotenberg API does marqius-kern answer: 8 or 9?

Both, on one server, so that code written for either can call it unchanged; the results above show how much of each it answers.

- **By default** `GET /version` answers `8.40.0`, and a request that says nothing of its version is answered as Gotenberg 8 answers it. A request that uses Gotenberg 9's routes or fields is answered as Gotenberg 9 answers it.
- **`KERN_GOTENBERG_VERSION=9.10.3`** makes it report 9.10.3, so that a request that says nothing of its version is answered as Gotenberg 9 answers it. Gotenberg 8's API still works.
- **`KERN_API=9`** makes it answer Gotenberg 9's API only, as Gotenberg 9 does: Gotenberg 8's routes answer 404.

Gotenberg 9.10.3's suite runs here against both of the last two settings.

## Will my Gotenberg client library still work?

If it is in the table above, its own tests answer that: the last column says how many of the tests that pass with Gotenberg pass with marqius-kern too, and each suite's page lists every one that does not, with the reason. The suites, and the commit each is pinned to, are in [`suites.tsv`](suites.tsv).

Some widely used clients (gotenberg-php, the Symfony bundle, chromiumly) test only against mocks, not a real server, so their tests cannot tell one server from another and are not here. If your library or application has tests that call a real Gotenberg and it is not here, open an issue with a link to it.

## Why does marqius-kern not pass every test?

Each test that passes with Gotenberg and not with marqius-kern is listed under the table, grouped by its reason, and on its suite's page with what the test runner said. The reasons are of three kinds:

- **On purpose.** marqius-kern differs by design. For example, it keeps each picture with its own compression, so one of Gotenberg's scenarios, which expects a PDF larger than 300 KB before it is optimised, fails. And when it answers both APIs, it keeps answering a field that Gotenberg 8 has, where Gotenberg 9 refuses it.
- **A different answer.** marqius-kern answers, but not as Gotenberg does.
- **Not in this version.** A route or option this version of marqius-kern does not have yet; it answers 501 Not Implemented with the reason.

The reasons are kept in [`known-differences.tsv`](known-differences.tsv). A reason shows only while the failure it explains is there; a failure no line explains is shown as "reason not recorded yet", with the runner's own words.

## How are the tests run?

- **Other people's tests, unchanged.** Gotenberg's suite is fetched from Gotenberg's repository at the release's tag. Each client suite is fetched at a pinned commit and run as its own CI runs it, with the runtime its CI uses or the nearest that still installs. Where a run differs from its CI, its page says how; never so that a test passes.
- **Two programs, nothing else under test.** Gotenberg from its own image, and marqius-kern from its own. The other services a suite needs (a database, a mail server, a web server for its test pages, its own helper images) are started as its CI starts them, the same for both programs.
- **The same bytes on every machine.** Before a run starts, each image is pinned by its digest, and every machine of the run tests those exact bytes. Each results page names the digests.
- **One program per machine.** Each job runs on a fresh GitHub machine (Ubuntu 24.04, x86-64) with one program. Gotenberg's suite is split into four groups of feature files per program, each on a machine of its own, and every scenario runs exactly once.
- **Under the name the suite expects.** Gotenberg's suite starts the image `gotenberg/<repository>:<version>` that its flags name, and client suites start names such as `gotenberg/gotenberg:8`. On each machine the image under test is tagged under those names, so no test is changed.
- **Gotenberg 9's suite twice.** Once with marqius-kern answering both APIs and reporting 9.10.3, once answering Gotenberg 9's API only. Each is a copy of marqius-kern's image built in the job from a two-line Dockerfile that sets the variable.
- **What counts.** A test counts against marqius-kern only when it passes with Gotenberg in the same run. Gotenberg's suite runs a failed scenario again, up to three times, and counts it as passed if a run passes; both programs are counted that way. A test that fails with both is shown on its suite's page and not held against either.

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

At each marqius-kern release, the same day; every Sunday, with the latest marqius-kern, so that a change in the world shows within a week; and by hand. Each run files its results under [`results/`](results/) and rewrites the table above. [`results/history.tsv`](results/history.tsv) keeps one line per run.

## How do I switch to marqius-kern?

Change the image's name where you start Gotenberg, and keep everything else: the port, the routes, the flags and the environment variables. With Docker:

```bash
docker run --rm -p 3000:3000 marqius/kern:latest
```

Your code keeps calling `http://localhost:3000` as before. If it was written for Gotenberg 9, add `-e KERN_GOTENBERG_VERSION=9.10.3`, so that marqius-kern reports 9.10.3 and answers a request that says nothing of its version as Gotenberg 9 does.

## Licence

The harness in this repository (its scripts, workflows and lists) is under the [MIT licence](LICENSE). The test suites it runs belong to their authors and keep their own licences: Gotenberg's integration tests are fetched from Gotenberg's repository at the release tested, and each client library's or application's tests from its own repository, when a run starts; none of them is copied here. Gotenberg is published by its authors under the MIT licence.

marqius-kern is proprietary software from Simple AI LLC. The free Community licence covers personal, teaching and open-source use. Anything done by or for a business needs a paid licence: [marqius.com/licence/marqius-kern](https://marqius.com/licence/marqius-kern).

These tests are not affiliated with or endorsed by the Gotenberg project or by the maintainers of the libraries and applications they run. Questions: open an issue, or write to hello@marqius.com.
