# 10: CI and reports

**What to build:** One GitHub Actions workflow with two modes. Pull requests run lint, type checks and every test except known defects, and must pass. Pushes to `main`, a nightly schedule and manual triggers run everything, stay red while a known defect exists, and publish the Allure report to GitHub Pages with run history. Every run uploads the HTML report and Allure's agent-readable output.

**Blocked by:** 03, and a human step: the candidate creates the public GitHub repository and enables Pages.

**Status:** done

- [x] Lint and type checks run first in both modes and stop the run on failure.
- [x] Before any test, one account created through the API layer confirms the simulator is up. If it is not, the run stops with "Simulator unavailable" and publishes nothing, so an outage never replaces the latest report with an all-red one. (Reworded in this ticket: the check first named `/health`, which sometimes answers 500 beside an account creation; see ADR 0004.)
- [x] Pull request runs deselect known defects and fail on any other failure.
- [x] Push, nightly and manual runs execute every test.
- [x] Every run uploads the `pytest-html` report and Allure Agent Mode output as artifacts.
- [x] Full runs on `main` publish the Allure report to Pages even when tests fail, and keep run history there for flaky-test detection. (Narrowed in this ticket: a run that met an outage, or in which some tests never ran, publishes nothing; see ADR 0004.)
- [x] A known defect that starts passing is visible in the run.
- [x] One run of each mode is observed on GitHub with the expected outcome.
- [x] The best-practices-guardian review passes, and the work lands as one commit.

## Comments

### Technical PM record, 2026-11-30

The workflow is built, and everything a laptop can prove is proven. Only runs on GitHub can prove the rest, so four criteria stay unticked and two scores are pending. The guardian's review ended CHANGES NEEDED on four ways the site could publish a broken result; all four are closed, and its second check, scoped to those fixes, ended PASS. The whole change is uncommitted, this record included. Nothing was pushed and nothing on GitHub was changed.

The one full run, made through the workflow's own test step, ends `7 failed, 47 passed in 35.69s`, then `7 failed: known defects BUG-01, BUG-02, BUG-03, BUG-04, BUG-05, BUG-06, BUG-07. Unexpected failures: 0`, exit code 1.

#### Scorecard

| Criterion | Score | Evidence |
|---|---|---|
| Correctness | pending | GitHub must prove the workflow. Locally: the full run above; every `run:` script taken from the YAML and run under `bash -eo pipefail` over 20 cases (Evidence); actionlint with shellcheck clean. |
| Code quality | 4 | Guardian PASS on the second check; all five commit-time checks pass. One judgement call is open and is the candidate's: whether a timeout or connection error during a run counts as `Simulator unavailable` (open nit 1). `.github/workflows/` and `scripts/ci/` have no row in the layout table, which I may not edit (Proposals). |
| Testing principles | n/a | No test changed. |
| Approach | 5 | Each choice has its reason where a reviewer looks: one comment line in the workflow, ADR 0004, the spec's "Added in ticket 10" lines, and Decisions below. |
| Clean | 5 | One list of checks (`.pre-commit-config.yaml`), one pytest command for both modes, one `allure generate` for three outputs, one step that decides publication. Mirrored phrases and paths name their mirror. Two repetitions GitHub's format imposes are open nit 5. |
| Fast | 5 | Nothing in the workflow sleeps or polls. Tests keep their four workers. A newer push cancels a pull request's older run. uv's cache is on by default. The time of a run on GitHub is still to be seen. |
| Reliable | 5 | No retry, no `continue-on-error`. Two full runs ten hours apart, before and after the change, gave the same seven failures and 47 passes. All 54 tests now keep one history identity between runs; 24 did not before. |
| Easy to understand | pending | The run page and the published report are GitHub's to show. Locally: the job summary is the run summary line; no passing test holds a broken step (35 before); the pytest-html report uploads as a bare `report.html`. |
| AI-native | 5 | Scored on what one ticket can show. Reading Allure's own code found that 24 tests would never be seen as flaky, and that `allure agent inspect` adds a second history entry. The guardian found four paths to a broken publication that I had missed; one was reproduced offline, in both its forms, before it was fixed. Every claim below has a command behind it. The agent output is rendered locally and answers `allure agent query`; its upload is GitHub's to show. |

Code quality reaches 5 when the candidate decides open nit 1 and adds the layout rows.

#### Acceptance criteria

| # | Criterion | State | Rests on | A run on GitHub will show |
|---|---|---|---|---|
| 1 | Lint and type checks first, stopping the run | ticked | `tests` needs `checks`; `publish` needs `tests`. `uv run pre-commit run --all-files` passes locally with `UV_LOCKED=1`. | The order of the jobs. |
| 2 | Readiness check; an outage publishes nothing | ticked | The script run live (exit 0), against a closed port and against a 503 stub (exit 1, `Simulator unavailable: ...`). Every later step needs the test step's exit code, which a stopped run never writes. | The step passing. |
| 3 | Pull requests deselect known defects and fail on any other failure | ticked | `-m "not known_bug"` collects 47 of 54. pytest's exit code survives the pipe to `tee`: exit 1 in the full run. | 47 tests on the pull request. |
| 4 | Other runs execute every test | ticked | `-m ""` collects 54; the full run ran 54. | 54 tests on `main`. |
| 5 | Every run uploads both artifacts | open | Both files exist after a local render. `archive: false` is unproven. | `report.html` and `allure-agent-output` on any run. |
| 6 | Full runs on `main` publish, with history | open | The fetch script over seven cases; two local renders grow the history file to 1, then 2 lines. | The first publication and the second. |
| 7 | A fixed defect is visible | ticked | A line with `Fixed defects: BUG-04` gives a warning annotation carrying the line, and the job summary holds it. | Nothing until BVNK fixes a defect. |
| 8 | One run of each mode observed | open | — | The candidate's steps below. |
| 9 | Guardian passes; one commit | open | Guardian PASS. | The commit is the candidate's. |

#### Guardian verdict

One review of the whole change, asked to name, for each job, every path by which it finishes green or publishes while what it guards is broken. Then one check scoped to the fixes.

```text
VERDICT: CHANGES NEEDED

`tests` has four paths that publish a broken result; `checks` and `publish` have none in the files.
```

```text
VERDICT: PASS

All four items are closed and no fix opened a new path to publishing or going green while broken. Item 2's publish path stays open on purpose, as a recorded gap that waits for the candidate's decision.
```

| Finding | Kind | What was done |
|---|---|---|
| 1. A 404 on the history fetch started a new history; Pages also answers 404 during an incident or after a rename. | Blocking | A 404 now fails the step unless a manual run ticks the new `start-history` input. The steps that build the site chain on the fetch and the render succeeding. |
| 2. The check before the tests counts a transport error as unavailable; the run summary counts only 502, 503 and 504, so a run that ends in timeouts publishes. | Blocking | Recorded in ADR 0004 as a gap, inferred and not observed. Counting it changes ticket 07's summary and the spec, so it is the candidate's decision (open nit 1). The guardian accepted this in its second check. |
| 3. pytest exits 1 with tests that never ran: a crashed worker, a file that fails to load. The comment said otherwise. | Blocking | Reproduced offline. The summary step withholds publication on either, and the comment is corrected. |
| 4. `allure generate` exits 0 when a plugin fails, so a site with no `index.html` could publish. | Blocking | The render step checks `reports/allure-report/index.html` and `reports/allure-agent/index.md` are present and not empty. |
| "The call every test makes first": the contract test creates no account. | Nit | Reworded in the script, the ADR and the spec. |
| The ADR claimed a job summary for the stop before the tests. | Nit | The ADR now says an annotation, and a job summary only for an outage during the run. |
| "Answers 500" for `/health`: it does so sometimes, in 3 of 16 rounds. | Nit | "Sometimes" added in the script and this ticket. |
| "Dropped out" beside "unavailable". | Nit | "Was unavailable" throughout the workflow. |
| `allurerc.yaml`'s two paths are repeated in the workflow with no note. | Nit | One comment line in `allurerc.yaml` names the workflow. |
| Criterion 6 said every full run publishes. | Nit | Narrowed to `main`, with the two exceptions. |
| A pull request can mark any test `known_bug`; a renamed summary phrase would reopen outage publishing; a skipped `Tests` passes a required check. | Nit | Open nits 2, 3 and 10. |

Before the guardian saw the change I had closed one more path myself: a failed history fetch left the publishing steps free to run, so a site with its history reset could have been published. That is the chain named in finding 1.

#### Decisions

1. **The readiness check creates one account through the API layer.** `scripts/ci/simulator_available.py` calls `TradingApi.create_account()`, the first call of every test but the contract test, and treats any `ApiError` or transport error as unavailable. `/health` sometimes answers 500 while any caller of the shared simulator creates an account, and a false stop would cost a run. The script reuses the API layer, so the base URL and the path stay in their one home.
2. **A run that meets an outage publishes nothing and is never retried** (ADR 0004). Before the tests, the run stops. During them, the run stays red, keeps its artifacts, and gets an error annotation. A person re-runs it; "no retries anywhere" stands. This answers ticket 07's question for pull requests too.
3. **An answered call is a passed step.** `_request` closes its Allure step before it raises `ApiError`, so an expected rejection no longer shows as a broken step in a passing test: 35 such steps before, none now. A call that gets no answer still raises inside the step and stays broken. An unexpected status fails or breaks the test itself, with the call in its message. This closes the nit open since tickets 05, 06 and 07.
4. **A callable parameter is shown by its case ID.** Allure Report 3 identifies a test across runs by its full name and its parameter values. allure-pytest wrote each lambda as `<function <lambda> at 0x…>`, an address that changes every run, so 24 of 54 tests would have started a new history each run and could never be marked flaky. One autouse fixture in `tests/conftest.py` writes the case ID in its place. This also closes ticket 07's nit 8.
5. **One `allure generate` writes the report, the Agent Mode output and the history entry.** `allurerc.yaml` names the history file and both plugins. `allure agent inspect` beside `generate` would add a second history entry per run, and wrapping pytest in `allure agent -- ...` would put another tool between pytest's exit code and the job. `CLAUDE.md`'s render command is unchanged.
6. **Run history is `history.jsonl` on the Pages site.** Each published run fetches it, `generate` adds one entry and keeps the last 30, and the run publishes it again. Full runs take turns through the concurrency group, so two cannot read the same file and drop an entry. A deployment purges the Pages CDN before it reports success, so the next run reads the new file. The fetch needs no token and no extra permission.
7. **The history fetch fails closed.** Only a 200 is read as a history. A 404 starts a new one only on a manual run with `start-history` ticked; anything else publishes nothing. The first publication therefore takes one manual run.
8. **Only a full run on `main` publishes, and one step decides it.** "Summarise the run" writes `publish=true` when the event is not a pull request, the ref is `main`, pytest exited 0 or 1, no worker crashed, no file failed to load, and the summary line has no `Simulator unavailable`. Each later publishing step runs only if the one before it succeeded. A manual run on another branch runs every test and publishes nothing.
9. **`publish` is the only job with a write permission.** It runs only when `tests` uploaded a Pages artifact. The workflow's default is `contents: read`, checkouts keep no credentials, and no `${{ }}` expression sits inside a script.
10. **`checks` runs `uv run pre-commit run --all-files`.** `.pre-commit-config.yaml` is the one list of checks, so commits and CI cannot drift.
11. **Both modes share one pytest command.** `MARKER_EXPRESSION` is `not known_bug` on a pull request and empty otherwise (ADR 0002).
12. **Everything is pinned.** Six actions by commit SHA with the version beside it, uv 0.13.10, Node 24, `ubuntu-24.04`, `allure@3.33.0`, and `UV_LOCKED=1` so a stale lock file fails the run.
13. **The pytest-html report uploads as a bare `report.html`,** which opens without unzipping. `allure-agent-output` holds Allure's agent folder and `pytest-output.txt`, because the agent output lacks the console's run summary line.
14. **A fixed defect shows as a warning annotation and in the job summary.** The run is not failed for it: ADR 0001 rejected strict `xfail`.
15. **The expiry test's 31 poll steps stay** (ticket 06, nit 10). Each is a real call with its evidence, and none is broken now.
16. **No change to `CLAUDE.md` or `CODING_STANDARDS.md`.** Both are the candidate's; see Proposals.

#### Limits

- **Only GitHub can prove:** the job order and the marker expression on a real pull request; the concurrency group; `archive: false`; the `github-pages` environment and `deploy-pages` with these permissions; the Pages URL, the first-run 404 and the purge after a deployment; job outputs read from a failed `tests` job; `npx allure@3.33.0` under Node 24 on the runner; the schedule.
- **A timeout or connection error during a run still publishes,** as unexpected failures (finding 2). So does a restart that wipes accounts with no 502, 503 or 504 reaching a test. Both are inferred.
- **Two phrases mirror other tools' console text:** pytest-xdist's `crashed and worker restarting disabled`, which it prints only because `pyproject.toml` sets `--max-worker-restart=0`, and pytest's `ERROR collecting`. A false match only withholds publication.
- **Ticking `start-history` while Pages answers 404 during an incident would replace a real history.** Only a manual run on `main` can do it.
- **`npx allure@3.33.0` pins Allure itself, not the packages it depends on.**
- **`reports/report.html` on this laptop is an empty report.** A `--collect-only` call by the engineer overwrote it; pytest-html writes on every invocation. The next `uv run pytest` restores it. The Allure results of the full run are intact.

#### Evidence

Simulator use: one full run, one readiness call and one single-test rerun, all by the engineer. The guardian and I made none.

| Check | Result |
|---|---|
| `UV_LOCKED=1 uv run pre-commit run --all-files`, final tree | All five checks pass |
| actionlint 1.7.12 with shellcheck 0.11.0, final tree | Clean |
| `zizmor --offline` 1.33.1, final tree | No findings; one suppressed at the pedantic level (open nit 7) |
| "Run the tests" script, the full run | `7 failed, 47 passed in 35.69s`; step exit 1; `exit-code=1` written; the summary line is the output's last line |
| Broken steps inside passing tests | 35 before, 0 after |
| Tests with an address in a parameter | 24 before, 0 after |
| One case rerun in a second process | Its parameter reads `'malformed-wallet-ID'` both times |
| A file that fails to import, under xdist, in a scratch project | `ERROR collecting`, `2 passed, 1 error`, exit 1 |
| `os._exit(1)` in a test with `--max-worker-restart=0`, same project | `worker gw0 crashed and worker restarting disabled`, `1 failed, 3 passed` of 5 tests, exit 1 |
| Render at the repo root, twice | History 1 line, then 2; report and agent output present; agent output: 54 tests, 7 failed |
| `--history-limit 2` on a 3-line history | 2 lines after the render |
| `allure agent inspect` with a config that names a history file | Adds a history line (the reason for decision 5) |
| A random query string on a Pages URL | `x-cache: HIT`: the CDN ignores it, so the fetch does not use one |
| Pages deployment statuses in GitHub's API reference | `purging_cdn` precedes `succeed` |

"Summarise the run", over nine cases:

| Case | Step exit | Annotation | `publish` | Job summary after the line |
|---|---|---|---|---|
| The full run, push to `main` | 0 | — | true | — |
| The full run, pull request | 0 | — | — | — |
| The full run, manual on another branch | 0 | — | — | — |
| `Simulator unavailable: 4 (HTTP 503)`, nightly | 0 | error | — | Not published: the simulator was unavailable during the run. |
| `Fixed defects: BUG-04`, nightly | 0 | warning | true | — |
| Exit code 2, push to `main` | 0 | — | — | Not published: pytest exited with 2, so the run did not finish. |
| Crashed worker, push to `main` | 0 | — | — | Not published: a worker crashed or a test file failed to load, so some tests never ran. |
| File failed to load, push to `main` | 0 | — | — | The same line |
| No summary line | 1 | — | — | — |

"Fetch the published run history", against a local server:

| Case | Step exit | `reports/history.jsonl` |
|---|---|---|
| 200 | 0 | The published file |
| 200 with `start-history` | 0 | The published file |
| 404 on a push | 1 | Absent |
| 404, manual, not ticked | 1 | Absent |
| 404, manual, ticked | 0 | Absent, so the render starts one |
| 503, ticked | 1 | Absent |
| Closed port | 7 | Absent |

The render step's two file checks: both files present, exit 0; either missing or empty, exit 1.

#### How the agents did the work

| Dispatch | Agent | Work | Result |
|---|---|---|---|
| — | technical PM | Read Allure 3.33.0's code and help; tried history, `agent inspect`, the two plugins and `awesome` in the scratchpad; fetched the action versions and SHAs; settled the design | The decisions the brief carried |
| A | engineer | The workflow, the script, the fixture, the step change and the config; nine local validations and the one full run | All pass; seven points raised, each accepted or recorded here |
| — | technical PM | Chained the publishing steps on the fetch and the render; ADR 0004; the spec lines | The fetch script over four cases; linters clean |
| B | guardian | The whole change | CHANGES NEEDED: four blocking, five nits |
| — | technical PM | The four fixes and the nits; both failures reproduced offline | 20 cases; linters and commit-time checks clean |
| C | guardian | The four fixes only | PASS |

No qa-engineer dispatch: no test changed. The red state came first as two counts on the previous run's results, 35 broken steps in passing tests and 24 tests with an address in a parameter; both are 0 now. The engineer asked no question. It departed from the brief in four places: the summary step reads `GITHUB_EVENT_NAME` and `GITHUB_REF` directly; copying the history into the site is its own step; the fixture's name has no underscore; and one extra comment in the script says why not `/health`. It also reported the overwritten `report.html` (Limits), two comments longer than one line's usual length, and the silent failure in open nit 9. Tools run without installing anything: `actionlint-py`, `shellcheck-py` and `zizmor` from PyPI through `uvx`, to validate the workflow. Nothing was committed by any agent.

#### Open nits, for the candidate to accept or drop

1. **A timeout or connection error during a run is not counted as `Simulator unavailable`** (guardian). I recommend counting it: the check before the tests already does. It changes `known_defects.py`, the summary's wording, `allurerc.yaml`'s category and the spec, and needs a full run.
2. **A pull request could quarantine any test by marking it `known_bug`** (guardian). A check in `scripts/checks/` could require each ID to have an entry in `BUGS.md`.
3. **Renaming `Simulator unavailable: ` in `known_defects.py` would reopen outage publishing without a sound** (guardian). Both sides carry a comment; no check ties them.
4. **actionlint is not a commit-time check.** `actionlint-py` as a dev dependency would make it one.
5. **The tests-ran condition is written four times, and two jobs repeat their setup steps.** YAML anchors or a composite action would remove them, at some cost in plain reading.
6. **Allure's own dependencies are not locked.** A `package-lock.json` would lock them and add a Node project to the repo.
7. **`pages: write` and `id-token: write` carry no comment** (zizmor, pedantic level). `deploy-pages` needs both.
8. **No Dependabot entry keeps the six SHA pins current.**
9. **When the output has no summary line, the summary step fails with no annotation.** The reader sees a red step.
10. **If `Tests` becomes a required check, require `Lint and type checks` too** (guardian): a skipped job counts as passing.
11. **A step's title does not carry the status.** The response attachment does; naming it `response 412` would show it one click sooner.
12. **A local render now keeps a history in `reports/history.jsonl` and writes `reports/allure-agent/`.** Both are ignored by git.
13. **GitHub stops a schedule after 60 days without activity in a public repository.**

The open nits of tickets 03 to 09 are untouched, except those this ticket closes: ticket 05's nit 3, ticket 06's nit 10 and ticket 07's nits 8 and 9.

#### Proposals

Not made; each is the candidate's.

- **Standards, Layout:** `| CI workflow | .github/workflows/ci.yml |`, `| Entry points CI runs | scripts/ci/ |`, `| Allure report configuration: categories, history, plugins | allurerc.yaml |`.
- **Standards (engineer):** "Workflow actions are pinned to a commit SHA with the version in a trailing comment. `run:` scripts take values through `env:`, never through `${{ }}`."
- **Standards (guardian):** "A guard fails closed, and a step checks the files it hands on."
- **Standards (guardian):** "A literal a CI decision matches gets a check in `scripts/checks/`."
- **`CLAUDE.md` (engineer):** "pytest writes `reports/report.html` on every invocation, `--collect-only` included. Point `--html` and `--alluredir` at the scratchpad for an exploratory call."
- **`CLAUDE.md`, Commands:** the render command now also writes `reports/allure-agent/` and adds a line to `reports/history.jsonl`.
- **Glossary:** ticket 07's entry for "Simulator unavailable" still stands.

#### Notes for later tickets

- Ticket 11: full runs on `main` take turns, and each adds one history entry. Ten runs back to back would fill a third of the 30 kept. Decide whether the ten run locally or in CI.
- Ticket 12: the report's address is the Pages site's root. The README should say that a run that met an outage publishes nothing, so the report can be older than the latest run, and that the first publication took a manual run with `start-history`.
- Ticket 13: `gh run download <run-id> -n allure-agent-output` gives `allure-agent/` (`index.md` first, then `manifest/tests.jsonl` and `manifest/findings.jsonl`) and `pytest-output.txt`, whose last line is the run summary. `npx --yes allure@3.33.0 agent query --from <folder>/allure-agent summary` answers as JSON. A parametrised test's callable parameter reads as its case ID.
- Ticket 14: a drafted test that takes a lambda parameter needs nothing extra; the fixture covers it.

#### For the candidate

1. **Enable Pages.** Settings → Pages → Build and deployment → Source: **GitHub Actions**. Nothing else on that page.
2. **Commit, push `10-ci-and-reports` and open a pull request.** Expect the pull-request mode: `Lint and type checks` green; `Tests` green with 47 passed and the job summary `0 failed. Unexpected failures: 0`; artifacts `report.html` and `allure-agent-output`; `Publish the Allure report` skipped.
3. **Merge.** Expect the full mode on `main`: `Tests` red with `7 failed, 47 passed` and the summary line naming BUG-01 to BUG-07 with `Unexpected failures: 0`; both artifacts; one error annotation, `Run history unavailable`, because the site has no history yet; nothing published.
4. **Start the history, once.** Actions → CI → Run workflow → branch `main` → tick `start-history`, or `gh workflow run ci.yml --ref main -f start-history=true`. Expect the same red `Tests`, then `Publish the Allure report` green with the site's address, and `history.jsonl` there with one entry.
5. **Optional: run it once more without the tick.** The history then has two entries, which proves it is kept.
6. **Decide open nit 1,** and whether the layout rows go into `CODING_STANDARDS.md`.
7. **A run that meets an outage:** use "Re-run all jobs". CI will not retry.

### Observed on GitHub, 2026-11-30

The candidate enabled Pages (source: GitHub Actions), committed, pushed, merged pull request #9 and started the history. Each mode ran once on GitHub:

| Run | Mode | Result |
|---|---|---|
| [46419220178](https://github.com/AdamGencel/API_simulator_QA/actions/runs/46419220178) | Pull request | Green. `47 passed in 32.74s`, then `0 failed. Unexpected failures: 0`. Artifacts `report.html` and `allure-agent-output` uploaded; publish skipped. |
| [46419658987](https://github.com/AdamGencel/API_simulator_QA/actions/runs/46419658987) | Push to `main` at `c70269f` | Red. It met a simulator outage: `9 failed, 42 passed, 3 errors`, then `12 failed: known defects BUG-01, BUG-04, BUG-05, BUG-06, BUG-07. Simulator unavailable: 7 (HTTP 503). Unexpected failures: 0`. As ADR 0004 intends, nothing was published. Artifacts `report.html` and `allure-agent-output` uploaded. |
| [46419811112](https://github.com/AdamGencel/API_simulator_QA/actions/runs/46419811112) | Manual on `main` at `c70269f`, `start-history` ticked | Red, as a full run should be while known defects exist: `7 failed, 47 passed in 34.82s`, then `7 failed: known defects BUG-01, BUG-02, BUG-03, BUG-04, BUG-05, BUG-06, BUG-07. Unexpected failures: 0`. Artifacts `report.html`, `allure-agent-output` and `github-pages` uploaded. `Publish the Allure report` succeeded. The report is at https://adamgencel.github.io/API_simulator_QA/, and `history.jsonl` there answers 200. |

The push run was the first real outage CI has met. The run summary named it, and the publish guard held the report back.

One publication shows the history started, not kept, so the criterion on publishing with run history stays unticked. The next full run that publishes, such as the nightly run at 02:23 UTC, will prove it: `history.jsonl` on the site should then hold two entries.

This section is part of ticket 14's change, because ticket 10 was already merged when the runs were observed. The pull request run tested `7dbe24e`.

### Run history kept, 2026-11-30

The two pushes to `main` that merged tickets 14 and 13 each published (runs [46426246457](https://github.com/AdamGencel/API_simulator_QA/actions/runs/46426246457) and [46427157727](https://github.com/AdamGencel/API_simulator_QA/actions/runs/46427157727)), and `history.jsonl` on the site now holds three entries, stamped 12:34, 13:14 and 13:20 UTC: the history is kept, so the last open criterion is ticked.

That closes the scorecard's three open scores, and the ticket is done:

- **Correctness: 5.** Each mode ran on GitHub with the expected outcome, a real outage was held back from publication, and the history grew over three publications.
- **Easy to understand: 5.** In run 46427157727 the step that writes the summary line to the run page succeeded, `report.html` and `allure-agent-output` were uploaded, and the published report shows 57 tests, 50 passed and 7 failed, with a link to its run.
- **Code quality: 5.** The layout rows are in `CODING_STANDARDS.md`, added in the same change as this note. The candidate moved open nit 1, undecided, to ticket 11, whose `## Comments` now carries it, so no judgement call stays open in this ticket.
