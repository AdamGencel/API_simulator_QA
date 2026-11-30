# Trading API test suite

End-to-end tests for a simulator of part of BVNK's customer trading API. They run three required trades, prove each one exactly, and report the simulator's real defects without hiding them.

## Results

- **Latest full run** (30 November 2026, on CI): 50 passed, 7 failed. All 7 failures are known defects, BUG-01 to BUG-07, and there were 0 unexpected failures.
- **Latest report:** [Allure report on GitHub Pages](https://adamgencel.github.io/API_simulator_QA/). Every CI run that reaches the tests also uploads a self-contained HTML report.
- **Why `main` is red:** each known defect has a test that asserts the correct behaviour, so it fails until BVNK fixes the simulator ([ADR 0002](docs/adr/0002-red-main-with-pull-request-quarantine.md)). Pull requests skip those tests and must pass.

These figures will be refreshed after the ten-run stability check (ticket 11).

## Run it

Needs [uv](https://docs.astral.sh/uv/). No AI tool and no sign-up are needed: every test that uses an account creates its own on the simulator.

```bash
git clone https://github.com/AdamGencel/API_simulator_QA.git && cd API_simulator_QA
uv sync
uv run pytest
```

`uv run pytest` runs on four parallel workers and writes `reports/report.html`. Its last line separates known defects from unexpected failures, for example `7 failed: known defects BUG-01, …, BUG-07. Unexpected failures: 0`. To run the way a pull request does, skipping known defects, use `uv run pytest -m "not known_bug"`.

## The required tests

| Required by the brief | Test |
|---|---|
| Trade 1 ETH → TRX | `tests/test_trade_settlement.py::test_accepted_trade_settles_at_the_correct_fee_and_price_moving_only_its_two_wallets[1-ETH-to-TRX]` |
| Trade 420 TRX → USDT | `…[420-TRX-to-USDT]`, the same test |
| Trade 987 TRX → ETH | `…[987-TRX-to-ETH]`, the same test |
| Further test 1 | `tests/test_quote_acceptance.py::test_expired_quote_cannot_be_accepted` |
| Further test 2 | `tests/test_quote_pricing.py::test_service_fee_is_deducted_on_every_one_of_30_low_value_quotes` |

Each trade is proven by four money checks:

- **The service fee:** exactly 0.01% of the source amount.
- **The balances:** each wallet changes by exactly the quoted amounts.
- **The price:** the output amount follows from the fee and the price, within a rounding tolerance.
- **The other wallets:** none of them moves.

A control then doubles the fee on a copy of the quote and confirms the checks catch it. The suite has 57 tests in all, covering quote acceptance, quote listing, quote validation, concurrency, pricing, authentication, account isolation, smoke checks and the API contract.

## Known defects

Each one is in the [known-defect register](BUGS.md), with steps to reproduce it and its impact.

| ID | Defect |
|---|---|
| BUG-01 | Two overlapping trades from one wallet debit it once: money is created |
| BUG-02 | Two overlapping trades into one wallet credit it once: money is lost |
| BUG-03 | A quote accepted after its funds were spent still settles, leaving a negative balance |
| BUG-04 | A negative source amount is quoted, and accepting it runs the trade in reverse |
| BUG-05 | A same-currency quote (ETH → ETH) credits money with no debit |
| BUG-06 | A source amount below the currency's precision is quoted as zero, and the target is credited for nothing |
| BUG-07 | A quote by target amount reports its price inverted: source units per target unit |

### Minor issues

None of these is a known defect of its own:

- **Pagination:** negative pagination values are accepted.
- **Quotes by target amount** follow their own pricing path. Ticket 09's trade of ETH for exactly 1000 TRX found:
  - a price that did not move between five quotes;
  - a fee of 0.01% of the amount exchanged, not of the source amount, reported to 33 decimal places;
  - the inverted price, which is BUG-07.

  The money still moves exactly as quoted.
- **No quote field shows the amount after the fee,** although the output amount is computed from it.
- **Prices are displayed rounded to 8 decimal places but computed unrounded,** so no money is lost. On low-value pairs, though, one quote proves the fee only to about ±60%.
- **Ignored fields:** `payInMethod` and `useMaximum` are accepted but ignored.
- **Status codes:** expired quotes and insufficient funds return 412, and a second accept returns a bare 400, where 409 or 422 would be more conventional.
- **`GET /health` sometimes returns 500** while an account is being created. No test reads it.
- **Outages:** the simulator sits behind a load balancer that answers 502 or 503 when its backend drops out, and one outage restarted it and wiped its data. The run summary counts these failures as `Simulator unavailable`. A CI run in which a test meets a 502, 503 or 504, or which cannot create an account before the tests, publishes nothing ([ADR 0004](docs/adr/0004-a-run-that-meets-an-outage-publishes-nothing.md)).

## Assumptions

BVNK's brief asks for an automated test project against its trading simulator. It must run three end-to-end trades (1 ETH → TRX, 420 TRX → USDT and 987 TRX → ETH), plus at least two further tests, and produce a test report. Reviewers judge correctness, code quality, testing principles and the reasoning behind the approach. The brief itself is not committed.

- **The host:** the brief names `http://bvnksimulator.pythonanywhere.com`, which returns 404 for every path. The suite uses `https://qa-simulator.test.bvnk.com`, the host the recruiter's email named, which serves the API. `BVNK_BASE_URL` overrides it.
- **Error codes:** the OpenAPI spec documents only 200, 201 and 422, so the expected error codes are the ones the simulator returned in discovery.
- **BUG-03 to BUG-06 assert invariants, not status codes.** The simulator never returns a correct response for them, so there is no observed code to expect. Their tests assert what any valid fix must satisfy. BUG-04 to BUG-06 expect a 400 or 422 for the invalid quote request, with no quote created. BUG-03 expects the stale quote's acceptance to be rejected (400, 409, 412 or 422), or the quote not to settle, with no negative balance. Any correct fix turns them green.
- **The service fee rate** is 0.01% of the source amount, from the brief. The price is target units per source unit.

## Approach

- **Tools:**
  - Python 3.12 and pytest, with pytest-xdist for four parallel workers;
  - httpx for the API, pydantic models with `Decimal` amounts;
  - pytest-html and Allure for reports;
  - ruff, strict mypy and pre-commit for checks;
  - GitHub Actions for CI.
- **Structure:**
  - one API layer (`src/bvnk_api/api.py`) that owns paths, auth and error handling;
  - models, money rules, settlement waiting and assertion helpers, each in its own module;
  - one flat test file per behaviour area, with test data beside each test as named cases;
  - [`CODING_STANDARDS.md`](CODING_STANDARDS.md) sets where each kind of code lives.
- **Testing principles:**
  - every test that uses an account creates its own, so tests are isolated and run in parallel;
  - expected values come from the brief, the test's inputs or an earlier response, never from the response under assertion;
  - negative tests assert the exact error and that nothing changed;
  - waits poll for a state, with no fixed sleeps;
  - there are no retries anywhere, because a retry would turn a race-condition defect into a green run.
- **Known defects fail the run** ([ADR 0001](docs/adr/0001-known-defects-fail-the-run.md)). A pytest plugin tags each one with its bug ID and prints a one-line summary. A known-defect test that starts passing is reported as fixed.
- **The 30-quote test's limit is statistical.** On 987 TRX → ETH, one quote's rounded price is too coarse to prove the fee was deducted, so the test checks 30 quotes. Its fee and price checks cannot fail on correct behaviour. Its control can, if every quote's rounding hides a wrong fee, but only about 3 times in 10^22 while prices move. Its power against a wrong fee rate is about 99.6% for a half-rate fee, not certainty.

## How AI was used

The suite was built with Claude Code. I made the decisions; agents did most of the building, and each change was reviewed before I committed it.

- **Spec and tickets:** [`docs/spec/trading-api-test-suite/`](docs/spec/trading-api-test-suite/spec.md). I wrote the spec in an interview with Claude. Each finished ticket records how it was built, its review and the decisions made.
- **Standards and glossary:** [`CODING_STANDARDS.md`](CODING_STANDARDS.md) and [`GLOSSARY.md`](GLOSSARY.md) give every agent the same rules and words.
- **Agents** (`.claude/agents/`):
  - `technical-pm` ran tickets 01 to 10: it planned each ticket, dispatched the work and scored it on a 5/5 scorecard;
  - `engineer` and `qa-engineer` wrote the framework and the tests;
  - `research-team` argues a hard question to one answer;
  - `best-practices-guardian` reviewed every change.

  [Ticket 06's record](docs/spec/trading-api-test-suite/issues/06-quote-acceptance.md) shows a scorecard and a review.
- **Hooks** (`.claude/hooks/`):
  - `block-cd` keeps agents in the repo root;
  - `guard-git` blocks force-pushes, remote deletions, commits that skip checks, and committing secrets;
  - `guard-env` blocks a Bash, Read, Edit or Grep call that names a secrets file.
- **Skills** (`.claude/skills/`):
  - `/draft-tests` drafts tests for an endpoint from the OpenAPI snapshot. Its [example](.claude/skills/draft-tests/example/) keeps the draft as generated and the review that corrected it.
  - `/triage-ci` explains a red CI run, failure by failure. Its [evidence](.claude/skills/triage-ci/example/answer.md) is its answer on a run with one seeded failure, which it named as new and traced to the change that caused it.

**Decided by hand:**

- the host;
- that known defects fail the run and `main` stays red;
- no retries;
- the public repository;
- that only I commit;
- investigating the simulator's 503s instead of working around them;
- dropping the `/health` test;
- closing the early-expiry gap the review had filed as a nit;
- running later tickets with a lighter process to save usage.
