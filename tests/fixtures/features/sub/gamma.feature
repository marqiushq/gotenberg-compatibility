@health
Feature: /health

  Rule: the health route

    @version
    Example: GET /health
      Then it answers

  Scenario Outline: An outline without examples runs nothing
    Then nothing
