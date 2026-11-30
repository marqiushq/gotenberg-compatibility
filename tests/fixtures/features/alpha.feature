# A comment, then the feature's tags.
@chromium
@chromium-convert-html
Feature: /forms/chromium/convert/html

  Background:
    Given a container

  Scenario: POST /forms/chromium/convert/html (Default)
    When I make a request with the following form data:
      | files | index.html | file |
    Then the response should be:
      """
      Scenario: not a scenario, inside a doc string
      @not-a-tag
      | not | a row |
      """

  @chromium-ssrf
  Scenario: POST /forms/chromium/convert/html (Filtered)
    Then it is filtered

  Scenario Outline: POST /forms/chromium/convert/html (Scheme <scheme>)
    When I send "<scheme>://x"
    Then the status is 400

    @examples-tag
    Examples:
      | scheme   |
      | ftp      |
      | devtools |
