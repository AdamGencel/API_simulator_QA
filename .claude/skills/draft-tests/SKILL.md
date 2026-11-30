---
name: draft-tests
description: Draft pytest tests for one simulator endpoint from the committed OpenAPI snapshot, to this repo's coding standards and glossary. Use when asked to draft, write or add tests for an endpoint.
argument-hint: "<METHOD> <path>, e.g. GET /api/v1/quote"
---

Draft tests for the endpoint named in the arguments. The draft is a proposal for review: it reuses the suite's layers, proves business outcomes, and states its own limits. Never commit; leave the draft uncommitted for the candidate.

## 1. Read the contract

Find the endpoint in `tests/openapi.snapshot.json`: its parameters, request body, responses and security, with every `$ref` resolved under `components`.

The snapshot documents only 200, 201 and 422. Error codes it omits come from Implementation Decisions → Tests in `docs/spec/trading-api-test-suite/spec.md`: the codes observed in discovery are the contract. Read `BUGS.md` for known defects on this endpoint.

Done when you can list every parameter, every status the endpoint returns, and every response field.

## 2. Read the rules

Read `CODING_STANDARDS.md` whole, and `GLOSSARY.md`. Every name in the draft uses the glossary's word for its concept.

## 3. Find what exists

Read every module in `src/bvnk_api/`, and `tests/conftest.py`. Then grep `src/bvnk_api/` and `tests/` for the endpoint's API method: an assertion helper that calls it may already prove a behaviour.

Done when you know:

- the API method and the model the tests will call, or the home where a missing one belongs;
- the fixtures and assertion helpers to reuse;
- which of the endpoint's behaviours existing tests already prove. Those stay out of the draft.

## 4. Choose the behaviours

List the behaviours the endpoint promises that no test proves yet: its business outcome, each error it returns, what it must leave unchanged, and isolation between accounts. Each behaviour becomes one test named for the behaviour and its outcome.

For each test, write down:

- where its expected values come from: the spec, the test's inputs, or an earlier response, never the response under assertion;
- the broken behaviour it would still pass on. If that defeats the test's purpose, redesign the test.

## 5. Write the draft

Put the tests in `tests/test_<behaviour area>.py`. Add code under `src/` only where the layout table in `CODING_STANDARDS.md` gives it a home, and only when a test calls it.

## 6. Check it once

1. Run `uv run pre-commit run --all-files`.
2. Run the new file once on the suite's four workers, writing its reports outside `reports/`: `uv run pytest tests/test_<behaviour area>.py --html="${TMPDIR:-/tmp}/draft-tests/report.html" --alluredir="${TMPDIR:-/tmp}/draft-tests/allure-results"`. The simulator is shared, so the draft gets this one run. The qa-engineer's five parallel runs come before the tests join the suite.

A failing test is either the draft's mistake, which you fix and run once more, or a simulator behaviour, which you report with its evidence. A known defect needs five reproductions before it gets a `known_bug` marker, so a draft never adds one.

## 7. Report

- The file, and each test with the behaviour it proves.
- What each test would still pass on.
- What you added under `src/`, and why.
- The check results.
- Questions for the reviewer.
- Next: a `best-practices-guardian` review of the draft.

`example/` holds one run of this skill: the draft as generated, the guardian's review of it, and a pointer to the corrected tests.
