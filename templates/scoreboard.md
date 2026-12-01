**Marqius Kern {{kern_version}}**, tested on {{date}} on GitHub's own Ubuntu 24.04 machines ([the run and its logs]({{run_url}})). {{headline}}

| Test suite, run unchanged against both programs | Tests | Pass with Gotenberg | Of those, pass with Marqius Kern | Do not |
|---|--:|--:|--:|--:|
| [Gotenberg {{gotenberg_8}}'s own integration tests]({{page_gotenberg_8}}) | {{tests_8}} | {{gotenberg_8_passed}} | {{kern_8_passed}} | {{kern_8_failed}} |
| [Gotenberg {{gotenberg_9}}'s own integration tests]({{page_gotenberg_9}}), Marqius Kern answering both APIs | {{tests_9}} | {{gotenberg_9_passed}} | {{kern_9_passed}} | {{kern_9_failed}} |
| The same tests, Marqius Kern answering Gotenberg 9's API only (`KERN_API=9`) | {{tests_9}} | {{gotenberg_9_passed}} | {{kern_9_only_passed}} | {{kern_9_only_failed}} |
| The {{clients_count}} client libraries' and applications' own tests below | {{clients_tests}} | {{clients_gotenberg_passed}} | {{clients_kern_passed}} | {{clients_kern_failed}} |

{{clients_table}}

✓ every test that passes with Gotenberg passes with Marqius Kern too; ✗ some do not. The figures are what each test runner reported. A test that fails with Gotenberg as well is shown on the suite's page and not held against either program.

{{differences}}

{{check}}
