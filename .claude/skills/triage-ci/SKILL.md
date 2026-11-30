---
name: triage-ci
description: Explain why a CI run of this suite failed by classifying each failure as a known defect, a new failure, a flaky test or a simulator outage, with its likely cause. Use when asked why CI is red, why a run or pull request failed, or to triage a run.
argument-hint: "[run-id] (default: the latest completed CI run)"
---

Triage one run of the `CI` workflow. Read its artifacts; never re-run it and never retry anything. The answer classifies every failure, and its counts agree with the run's own summary line.

## 1. Pick the run

- If the arguments name a run ID, use that run.
- Otherwise use the latest completed run: `gh run list --workflow ci.yml --status completed --limit 1 --json databaseId,event,headBranch,headSha,conclusion,url`.

Note the run's event, branch and commit. A pull request run deselects known defects (ADR 0002), so it should hold none.

If the run has no `allure-agent-output` artifact, it stopped before or without the tests. Causes include a lint or type failure, the simulator being down before any test, or cancellation. The same applies to a red run in which no test failed, such as a failed history or render step. In each case, read `gh run view <run-id> --log-failed`, name the failed step and its error, and stop there.

## 2. Fetch its evidence

1. Download it into a fresh folder outside the repo: `gh run download <run-id> -n allure-agent-output -D "${TMPDIR:-/tmp}/triage-ci/<run-id>"`. The folder holds `allure-agent/` and `pytest-output.txt`.
2. Read the summary line: the last line of `pytest-output.txt` that contains `Unexpected failures: `.
   - Its first number counts every failed or errored report.
   - It names the distinct known-defect bug IDs.
   - It counts `Simulator unavailable` and `Unexpected failures`.
   - Known-defect failures = failed − simulator unavailable − unexpected.
   - Note any `Fixed defects:` clause.
   - Search the output for `ERROR collecting` and `crashed and worker restarting disabled`. Either one means some tests never ran.
3. Read `allure-agent/index.md` for the run overview. Then read `allure-agent/manifest/tests.jsonl`, which holds one record per test: its `status`, its `labels`, its `flaky` flag, and its `retry_hash`, which is the test's history ID.
4. For each test whose status is `failed` or `broken`, read its `markdown_path` file: the failure message, the steps, and the request and response attachments it links.
5. Fetch the run history kept by full runs published from `main`: `curl -s https://<owner>.github.io/<repo>/history.jsonl`. Each line is one run, named by its `timestamp`. Its `testResults` are keyed by history ID and hold each test's `status` and `message`.
6. List what this run changed:
   - for a run on a branch, compare against `main`;
   - for a run on `main`, compare against the `headSha` of the previous completed run on `main`.

   Use `gh api repos/<owner>/<repo>/compare/<base>...<head-sha> --jq '.files[].filename'`.

Done when every failed or broken test has its message, its steps, its history and the changed files beside it.

## 3. Classify each failure

Apply the first rule that fits:

1. **Simulator unavailable:** the test ended on an `ApiError` with status 502, 503 or 504. The simulator dropped out (ADR 0004). There is nothing to fix in the suite; re-run the workflow by hand.
2. **Known defect:** the record carries a `known_bug` label, and its failure message starts with `AssertionError: <bug ID>: `, as in `AssertionError: BUG-07: …`. Name the bug ID and confirm it is in `BUGS.md`. A marked test that failed any other way is a new failure.
3. **Flaky:** only when all three of these hold:
   - the history shows this test failing with this message and then passing again in a later run: the failure came and went on its own;
   - this failure's message matches one in its history;
   - the run's changes touch none of: its test file, `tests/conftest.py`, `src/bvnk_api/`.

   Allure's `flaky` flag alone is not enough: it counts status changes without their cause.
4. **New failure:** everything else. Examples:
   - a test that passed in every run in the history;
   - a test with no history yet;
   - a test that has failed in every run since it last passed;
   - a known-defect test that failed without its bug ID;
   - a failure whose message differs from its earlier ones.

## 4. Find each likely cause

For each new failure and flaky test, give the likely cause in one or two sentences. Draw on three sources:

- **The failure message:** what was compared, and the two values.
- **The last request and response in the steps:** which endpoint answered, and with what.
- **The changed files.** A new failure whose test, or the code under it in `src/bvnk_api/`, changed in this run is likely a regression in that change. When the history shows the test failing in earlier runs too, the suspects are the changes since its last passing run: find that run's commit by matching its history `timestamp` against `gh run list --workflow ci.yml --branch main --json headSha,createdAt`. A new failure with nothing relevant changed since it last passed points at the simulator.

Say how sure you are, and what would confirm it.

## 5. Answer

1. **The run:** its ID, event, branch, commit and link, with the summary line quoted.
2. **A table:** each failed or broken test, its class, its bug ID or likely cause, and its evidence. List new failures first, then flaky tests, simulator outages and known defects.
3. **The counts per class,** checked against the summary line. If they disagree, say so; never adjust a count to fit.
4. **What to do next:**
   - a new failure: the fix to look at;
   - a flaky test: investigate it and fix its cause, never retry it, as ticket 11 requires;
   - an outage: re-run by hand;
   - a known defect: nothing.

Leave the downloaded folder outside the repo, and never commit.
