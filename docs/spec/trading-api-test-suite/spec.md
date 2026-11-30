# Spec: Trading API test suite

Status: ready-for-agent

## Problem Statement

BVNK has asked me, as a candidate for AI-Native QA Automation Engineer, to build a test project against a simulator of part of their customer API. The project must run three end-to-end trades (1 ETH → TRX, 420 TRX → USDT, 987 TRX → ETH) and at least two further tests, and produce a test report. Reviewers judge correctness, code quality, testing principles, and the reasoning behind the strategy, tools and structure. The submission then anchors a technical interview in which I defend every decision.

The simulator is not well behaved. Discovery against the live service found six defects that lose or create money, an OpenAPI spec that documents only three of the status codes the API returns, prices that move by several percent between quotes, and settlement that completes about 5 seconds after acceptance rather than at once. The host named in the brief returns 404 for every path; the host named in the recruiter's email serves the API.

The project must therefore prove each trade exactly, report real defects without hiding them, stay readable for a reviewer in a few minutes, and show how I work with AI agents, since the role is AI-native.

## Solution

A Python test suite that drives the simulator only through its public HTTP API, exactly as a customer would. Every test creates its own account, so tests are isolated and run in parallel.

Each required trade is proven by four money checks: an exact service fee, exact wallet balance changes, an output amount consistent with the quoted price within a rounding tolerance, and no movement in any other wallet. Each known defect, those six and a seventh that misreports a price, has a test that asserts the correct behaviour and therefore fails until BVNK fixes it.

Pull request runs skip the known-defect tests. Every other run executes everything, so the suite on `main` stays red while a known defect remains, and publishes an Allure report to GitHub Pages. Every run also produces a self-contained HTML report for reviewers without Allure, and an agent-readable result set so an AI agent can explain any CI failure on request.

The repository ships the AI workflow that built it: agent instructions, coding standards, a reviewing agent, a glossary, this spec and its tickets, and two Claude Code skills.

## User Stories

### Reviewer at BVNK

1. As a reviewer, I want the README to open with the latest results and a link to the report, so that I know the state of the suite in under a minute.
2. As a reviewer, I want three commands to install and run the suite, so that I can reproduce the results without reading the code.
3. As a reviewer, I want a table mapping each of the brief's five required tests to its test name, so that I can find them immediately.
4. As a reviewer, I want each required trade to verify the service fee, the balance changes and the price, so that I can see the trade is proven and not merely accepted.
5. As a reviewer, I want each known defect described with an ID, steps to reproduce and its impact, so that I can judge whether the findings are real.
6. As a reviewer, I want the red run explained in one sentence near the top of the README, so that I read it as seven product defects rather than a broken suite.
7. As a reviewer, I want the run summary to separate known defects from unexpected failures, so that I can tell at a glance whether the suite itself is healthy.
8. As a reviewer, I want a report I can open in a browser without installing Java, Node or Allure, so that I can see results from a local run.
9. As a reviewer, I want the README to state the assumptions made, so that I can see where the candidate filled gaps in the brief.
10. As a reviewer, I want the README to explain the choice of tools and structure, so that I can assess the approach criterion.
11. As a reviewer, I want the README to explain why the suite targets the email's host and not the PDF's, so that I don't read the choice as an error.
12. As a reviewer, I want the test code to read as business steps, so that I can follow a test without knowing the HTTP details.
13. As a reviewer, I want the README to say how AI was used and what the candidate decided personally, so that I can assess the AI-native side of the role honestly.
14. As a reviewer, I want running the tests to need no AI tool and no account, so that the brief's licensing rule is met.

### Maintainer of the suite

15. As a maintainer, I want every endpoint path, header and payload shape to live in one API layer, so that an API change is a one-place edit.
16. As a maintainer, I want responses parsed into typed models with `Decimal` amounts, so that schema drift fails clearly at the API layer and money is never compared as floats.
17. As a maintainer, I want the fee rate and the tolerance rule to exist once, so that a rule change is a one-place edit.
18. As a maintainer, I want the base URL, timeouts and poll interval configurable through environment variables, so that the suite runs against another environment without code changes.
19. As a maintainer, I want each test to create its own account, so that tests pass alone, in any order and in parallel.
20. As a maintainer, I want the three required trades written as one parametrised flow, so that adding a trade is one new parameter.
21. As a maintainer, I want each known-defect test marked with its bug ID, so that a fixed defect means deleting one marker.
22. As a maintainer, I want a known-defect test that starts passing to be flagged, so that a fixed defect is noticed and its marker removed.
23. As a maintainer, I want a test that fails when the simulator's OpenAPI spec differs from a committed snapshot, so that contract changes surface as one clearly named failure.
24. As a maintainer, I want lint and type checks to run before the tests in CI, so that style and type errors fail fast.
25. As a maintainer, I want test files named by behaviour area, so that I can tell from a file name where a new test belongs.
26. As a maintainer, I want failure messages that state the values compared, so that I can diagnose a failure without rerunning it.
27. As a maintainer, I want the wait for settlement to record each state change in the report, so that a timed-out test shows the path it took.
28. As a maintainer, I want dependencies locked, so that every machine installs exactly what CI ran.

### Engineer opening a pull request

29. As an engineer opening a pull request, I want the pull request run to exclude known-defect tests, so that defects I cannot fix in BVNK's simulator do not block my change.
30. As an engineer opening a pull request, I want the pull request run to fail on any other failure, so that a regression I introduce is caught before merge.

### Team watching product health

31. As a team member, I want every push to `main`, a nightly schedule and manual triggers to run every test, so that known defects stay visible every day.
32. As a team member, I want each run's Allure report published to GitHub Pages, so that anyone can open the latest results from one link.
33. As a team member, I want Allure to separate product defects from test defects, so that I know whether to look at the simulator or at the suite.
34. As a team member, I want run history kept across runs, so that a test that alternates between pass and fail is identified as flaky.

### AI agent working on the repo

35. As an AI agent, I want the repo's commands, standards, glossary and layout described in agent instructions, so that I can work without guessing.
36. As an AI agent, I want each CI run to publish its results in Allure's agent-readable form, so that I can read what failed without parsing HTML.
37. As an AI agent, I want a `/triage-ci` skill, so that when asked why a run failed I fetch the results and classify each failure as a known defect, a new failure or a flaky test, with its likely cause.
38. As an AI agent, I want a test-drafting skill that reads the committed OpenAPI snapshot and the coding standards, so that I can draft tests for a new endpoint that follow the repo's rules.
39. As an AI agent, I want the best-practices-guardian agent to review every change before commit, so that the standards are enforced consistently.

### Trades

40. As a reviewer, I want the 1 ETH → TRX trade proven end to end, so that the first mandatory test is met.
41. As a reviewer, I want the 420 TRX → USDT trade proven end to end, so that the second mandatory test is met.
42. As a reviewer, I want the 987 TRX → ETH trade proven end to end, so that the third mandatory test is met.
43. As a reviewer, I want each trade to check its preconditions first (both wallets exist, are active, and the source wallet holds enough), so that a failed precondition is reported as such and never as a defect.
44. As a reviewer, I want each quote checked against the request before acceptance (currencies, wallets, amount, pending state, a 20-second acceptance window), so that the test trades what it asked for.
45. As a reviewer, I want each trade's quote to move from pending to accepted to settled, so that the quote lifecycle is verified.
46. As a reviewer, I want a trade created by naming the target amount proven end to end, so that the API's second quoting mode is covered and its pricing quirks are reported.

### Quotes

47. As a reviewer, I want a test proving an expired quote cannot be accepted and moves no money, so that the 20-second expiry rule is verified.
48. As a reviewer, I want a test proving a quote accepted twice moves money once, so that acceptance is idempotent where it matters.
49. As a reviewer, I want a test proving a quote larger than the source balance is rejected, so that insufficient funds are handled.
50. As a reviewer, I want tests proving invalid quote requests are rejected with the right status, so that input validation is verified.
51. As a reviewer, I want the service fee proven deducted on a low-value pair across many quotes, so that the fee check holds where a single quote's rounded price is too coarse to prove it.

### Security

52. As a reviewer, I want every protected endpoint to reject a missing or invalid token, so that authentication is verified.
53. As a reviewer, I want one account unable to read or trade from another account's wallets and quotes, so that account isolation is verified.

### Smoke

54. As a reviewer, I want `/echo` to return the token expiry and the body sent, so that the authentication check endpoint works.
55. As a reviewer, I want wallet pagination to return the requested slices, so that listing wallets works.

### Known defects

56. As a reviewer, I want each known defect covered by a test that asserts the correct behaviour, so that each finding is reproducible on demand.

## Implementation Decisions

### Stack

- Python 3.12, pytest, `httpx`, hand-written `pydantic` v2 models, `uv` with a lock file, `ruff` and `mypy`. Reasons:
  - **Python and pytest:** the job posting names Python as BVNK's primary language and PyTest as a required skill, and pytest's fixtures and parametrisation carry the suite's isolation and data-driven trades.
  - **`httpx`:** the same interface as `requests`, plus timeouts by default and full type hints.
  - **Hand-written `pydantic` models:** the OpenAPI spec is loose (statuses as free strings, no error bodies), so hand-written models can be stricter than generated ones: closed status sets and `Decimal` amounts.
  - **`uv`, `ruff`, `mypy`:** one-command installs that match CI exactly, one tool for lint and format, and type errors caught before a test runs.
- `pytest-xdist` for parallel runs. No automatic retry plugin, since retries turn race-condition defects into green runs.
- Reporting: `allure-pytest` writes results; Allure Report 3 renders them in CI and produces Agent Mode output; `pytest-html` writes a self-contained HTML report on every run.

### Modules

The package separates knowledge about the API from the tests:

- **Configuration**: base URL, request timeout, settlement timeout and poll interval, each overridable by an environment variable. The base URL defaults to the email's host.
- **API layer**: one method per endpoint. It owns paths, the bearer header and request and response handling; it masks tokens in logs and attaches each request and response to the Allure report. Any non-2xx response raises one error type carrying the status and body. Added in ticket 10: the Allure step for a call closes before that error is raised, so an answered call is a passed step whatever its status, and an expected rejection no longer shows as a broken step in a passing test. Methods accept invalid values (negative, zero, sub-precision, mismatched currency) without validating them, so negative and known-defect tests use the same layer. It can be constructed without a token, so the authentication tests use it too.
- **Models**: Wallet and Quote with the fields tests read, `Decimal` amounts, and statuses as closed sets of the values observed in discovery. Extra fields are ignored.
  - Quote status (`quoteStatus`): `PENDING`, `ACCEPTED`, `PAYMENT_OUT_PROCESSED`, `EXPIRED`.
  - Payment status (`paymentStatus`): `PENDING`, `PROCESSING`, `SUCCESS`, `EXPIRED`.
  - A trade's lifecycle is `PENDING/PENDING` → `ACCEPTED/PROCESSING` → `PAYMENT_OUT_PROCESSED/SUCCESS`; an unaccepted quote ends `EXPIRED/EXPIRED`. Final states are `PAYMENT_OUT_PROCESSED/SUCCESS` and `EXPIRED/EXPIRED`.
  - Wallet status (`status`): `ACTIVE`.
  - A quote names its wallets in `usePayInMethod.id` (source) and `usePayOutMethod.id` (target).
  - A status outside these sets fails at the API layer with an error naming the field and the value, so a contract change surfaces as one clear failure. A correct fix for BUG-03 may introduce a new final status; adding it to the set is then a deliberate change.
- **Settlement**: waits for a quote to reach an expected final state, settled or expired. Polls every 0.5 seconds and stops on any final state. Reaching the expected state returns the quote; any other final state, or the timeout (15 seconds by default, measured from acceptance or, for expiry, from the quote's own acceptance expiry), fails with the last state seen. Each state change becomes an Allure step.
- **Money**: the service fee rate (0.01%, from the brief), the expected fee, the expected output amount, and the price tolerance.
- **Assertions**: named money and balance assertions whose failure messages state the values compared.

### Money rules

- Service fee = source amount × 0.0001, exactly.
- Source wallet balance decreases by exactly the source amount; target wallet balance increases by exactly the quoted output amount.
- Output amount ≈ (source amount − service fee) × price, within a tolerance of source amount × 0.5e-8 (the price is rounded to 8 decimal places) plus half a unit of the target currency's precision (the output amount is itself rounded). This was checked against all three trades recorded in discovery; a tolerance without the second term fails the 1 ETH → TRX trade.
- No wallet other than source and target changes.
- Balances are compared only after settlement.
- **Doubled-fee control:** after a trade's money checks pass, the same fee and price checks run once more on a copy of the live quote with its fee doubled. The fee check must fail, and the price check only where the fee moves the output amount by more than twice the tolerance; each trade's test data states whether its price check must fail. If the control passes, the checks have lost the power to catch a wrong fee, and the test fails saying so. The control uses live data only; it guards the checks themselves.
- On a low-value pair one quote cannot prove the fee was deducted: the displayed price keeps about four significant digits, so the tolerance is about 60% of the fee's effect on the output amount. A quote-only test therefore applies the fee and price checks to 30 fresh 987 TRX → ETH quotes, none accepted, and reports every failing quote. Each quote's price is rounded differently, so a wrong fee rate falls outside the tolerance on some of them. Verified live: the correct fee passed all 30 (worst at 92% of the tolerance); a half-rate fee failed 5 of 30, so 30 quotes catch it about 99.6% of the time. The fee and price checks cannot fail on correct behaviour; their power against a wrong rate is statistical, and the README says so.
- Added in ticket 09: the 30-quote test ends with a control across its quotes. A copy of each quote with its fee removed, and a copy with its fee doubled, must each fail the price check on at least one quote. A fee that is stated but not deducted, or deducted twice, then fails the test whatever the prices: either a quote fails the checks, or every quote's rounding hides the fault and the control says the checks have lost their power. Replayed offline on 68 live quotes, each with its price repeated 30 times, no price left the test green with the fee not deducted or deducted twice. On those 68 quotes as they came, the fee-removed copy failed 55 and the fee-doubled copy 57. On correct behaviour the control fails only if all 30 quotes miss one of the copies: (13/68)^30 + (11/68)^30, about 3 chances in 10^22 while prices vary independently around today's 0.00008. Had the price stopped at any one quote's, the control would have failed for 24 of those 68 quotes; that failure is the control at work, since one such price cannot tell a wrong fee from rounding.
- Added in ticket 09: on a quote by target amount the source amount is the simulator's own rounded figure. Its price check is the same relation with the test's target amount as the output amount, and its tolerance adds the price × half a unit of the source currency's precision. Its fee is checked to within half a unit of that precision, because the simulator takes 0.01% of the amount exchanged, not of the source amount.

### Tests

One flat file per behaviour area: trade settlement (the three required trades), trade concurrency (overlapping trades, accepting after funds are spent), quote pricing (the 30-quote fee test, a target-amount trade of ETH for exactly 1000 TRX, and that quote's price, BUG-07), quote acceptance (expiry, double accept, insufficient funds), quote validation, authentication, account isolation, smoke (`/echo`, pagination) and contract (spec drift).

- Test data stays beside the test as named parametrised cases, for example `1-ETH-to-TRX`.
- Fixtures provide a fresh account and an API instance per test.
- Added in ticket 10: a fixture shows each callable parameter in Allure as the test's case ID. Allure builds a test's history identity from its parameter values, and a function's printed form holds a memory address that changes every run.
- Recorded after ticket 14: a tenth file, quote listing, tests what an account's listing holds: the quotes it created, a settled trade in its settled state, and no other account's quotes. Earlier tests called the listing only for a rejected token and to show an account unchanged. The test-drafting skill drafted these tests, and review corrected them.
- Expected error codes are the exact codes the simulator returned in discovery, because the spec documents only 200, 201 and 422: 401 for a missing or invalid token; 404 for another account's or an unknown wallet or quote; 422 for a malformed ID or body; 400 for both or neither of the source and target amounts, a currency that does not match its wallet, and a second accept; 412 for insufficient funds at quote time and for acceptance after expiry.
- The expiry test polls the quote until it reports `EXPIRED/EXPIRED`, then tries to accept it. The poll's deadline is the quote's own acceptance expiry plus the configured settlement timeout. The test takes about 20 seconds, the window the simulator sets, and carries a `slow` marker.
- The contract test compares the live OpenAPI spec with a committed snapshot and names each difference.

### Known defects

Each known-defect test carries a `known_bug` marker with its ID; a pytest hook puts the ID into the failure message and the Allure labels. A register at the repo root holds each defect's ID, reproduction steps and impact; the README summarises it.

| ID | Defect | Correct behaviour the test asserts |
|---|---|---|
| BUG-01 | Two trades from one wallet, both accepted before the first settles, debit the wallet once | The source wallet is debited by both source amounts |
| BUG-02 | Two trades into one wallet, both accepted before the first settles, credit it once | The target wallet is credited with both output amounts |
| BUG-03 | A quote accepted after its funds were spent elsewhere still settles, leaving a negative balance | No wallet balance goes negative, and balances move only if the trade settles successfully |
| BUG-04 | A negative source amount is quoted, and accepting it runs the trade in reverse | The quote request is rejected with 400 or 422, and no quote is created |
| BUG-05 | A same-currency quote (ETH → ETH) is accepted and credits money with no debit | The quote request is rejected with 400 or 422, and no quote is created |
| BUG-06 | A source amount below the currency's precision is quoted as zero, and accepting it credits the target with nothing debited | The quote request is rejected with 400 or 422, and no quote is created |
| BUG-07 | A quote by target amount (ETH → 1000 TRX) reports its price as source units per target unit, the inverse of the price on a quote by source amount | The target amount equals (source amount − service fee) × price, within rounding |

The simulator never returns the correct response for BUG-03 to BUG-06, so there is no observed code to assert. These tests assert the invariant a correct fix must satisfy, so any valid fix turns them green: a 400 or a 422 for an invalid quote request, and for BUG-03 either a rejected acceptance or a failed settlement. The README states this.

### Run summary

At the end of every run, a pytest hook prints one line separating known defects from unexpected failures, for example "7 failed: known defects BUG-01…BUG-07. Unexpected failures: 0".

A test ended by a 502, 503 or 504 is counted apart from both, as in "9 failed: known defects BUG-01, BUG-02, BUG-04, BUG-05, BUG-06. Simulator unavailable: 4 (HTTP 503). Unexpected failures: 0". The simulator dropped out while the test ran. The test still fails the run, and the suite does not retry it.

Allure categories make the same split: failures whose message carries a bug ID are product defects; those ended by a 502, 503 or 504 are filed as simulator unavailable; all others are test defects.

### CI

GitHub Actions, one workflow:

- **Pull requests**: lint, type check, then every test except known defects. Must pass.
- **Pushes to `main`, a nightly schedule and manual triggers**: lint, type check, then every test. Red while any known defect exists.
- Every run uploads the `pytest-html` report and Allure's Agent Mode output as artifacts. Full runs publish the Allure report to GitHub Pages, even when tests fail, and keep run history there for flaky-test detection.
- A known-defect test that passes is reported as a fixed defect whose marker should be removed.
- Added in ticket 10: before any test, CI creates one account through the API layer, the first call of every test but the contract test. If that fails, the run stops with "Simulator unavailable" and publishes nothing. The check does not read `/health`; the simulator facts below say why.
- Added in ticket 10: a run whose summary counts a test under `Simulator unavailable` stays red, keeps its artifacts and publishes nothing. CI never retries; a person re-runs the workflow (ADR 0004). A run in which some tests never ran, through a crashed worker or a test file that failed to load, publishes nothing either.
- Added in ticket 10: only full runs on `main` publish. Run history is one file on the Pages site, `history.jsonl`: each published run reads it, adds its entry and publishes it again, keeping the last 30. Full runs take turns, so no entry is lost. A run that cannot read the file publishes nothing; a new history starts only from a manual run with `start-history` ticked, because Pages also answers 404 during an incident.
- Added in ticket 10: one `allure generate` writes the report, the Agent Mode output and the history entry; `allurerc.yaml` names all three.

### Repository

- Public GitHub repository with a neutral name that does not mention BVNK. The brief's PDF is not committed; the README summarises the task.
- Ships: README, the known-defect register, agent instructions with install, test, lint and type-check commands, coding standards, the glossary, ADRs, the discovery record, this spec and its tickets, the OpenAPI snapshot, the CI workflow, the two Claude Code skills, and the build's agent team and hooks:
  - **Agents:** `technical-pm` (Fable 5.2; plans each ticket, settles questions, gates on a 5/5 scorecard, leaves the work uncommitted), `engineer` and `qa-engineer` (Opus 5.5; framework code and tests), `research-team` (Opus 5.5; five researchers who argue a hard question to one answer), `best-practices-guardian` (read-only review against the standards and glossary).
  - **Hooks:** `block-cd` (keeps every agent in the repo root), `guard-git` (approval for pushes and deletions; blocks force-pushes, remote deletions, commits that skip checks, and committing secrets files), `guard-env` (blocks a Bash, Read, Edit or Grep call that names a secrets file).
  - Each ticket's `## Comments` records the PM's scorecard and the guardian's verdict, as evidence the agents did the work.
  - Recorded after tickets 13 and 14: by the candidate's choice these two ran in the main session with a lighter process, so their records hold the guardian's verdict and no scorecard.
- The best-practices-guardian agent reviews every change before commit. One commit per ticket, made only when the candidate says so.

### README order

1. Results: passed, known defects, a link to the latest report, and one sentence on why `main` is red.
2. Three commands to install and run.
3. The brief's five required tests mapped to test names.
4. Known defects, summarised, linking to the register.
5. Assumptions, including the host choice and why BUG-03 to BUG-06 assert invariants rather than status codes.
6. Approach: tools, structure, the testing principles applied.
7. How AI was used: the agent, skills, standards and spec, and what was decided by hand.

### Claude Code skills (after the core suite)

1. **`/triage-ci`**: downloads the latest CI run's Agent Mode output and explains each failure as a known defect, a new failure or a flaky test, with its likely cause. Added in ticket 13: a fourth class, simulator unavailable, for a test ended by a 502, 503 or 504 (ADR 0004), and a failed step read from the log when a run has no test output.
2. **Test-drafting skill**: reads the committed OpenAPI snapshot and the coding standards and drafts tests for a named endpoint. Ships with one committed example of its output and the guardian's review of it.

## Testing Decisions

- **One seam: the simulator's public HTTP API, exercised through the API layer.** Every test checks the simulator's external behaviour as a customer sees it. No test reaches into the suite's own helpers, and none mocks the simulator.
- **A good test** states one behaviour in its name, arranges its own account, acts through the API layer, and asserts the business outcome: status, response contents, state transition, and the balances that should and should not move. Negative tests also assert that nothing changed.
- **Expected values** come from the brief, the test's own inputs or an earlier response, never from the response under assertion. Where the spec is silent, the exact behaviour observed in discovery is the contract.
- **Waiting** is always on a condition with a timeout, with no exceptions: even expiry is awaited by polling for the expired state.
- **The suite's own arithmetic** is not unit-tested offline. Every trade test runs the doubled-fee control on its live quote, so each run proves the money checks can still fail; the tolerance was also checked by hand against the trades recorded in discovery and 30 fresh quotes.
- **Prior art**: none in the repo; this is its first code. `CODING_STANDARDS.md` is the reference for test style.

### Checks before trusting the suite

1. Confirm Allure Report 3 reads the results `allure-pytest` writes, before any CI work depends on it.
2. Reproduce each known defect five times before writing its test. Trigger the overlapping trades with sequential accepts inside the settlement window, not threads.
3. Check whether a wallet's available balance drops at acceptance. In discovery it did not, which likely explains BUG-01 and BUG-03.
4. Confirm whether the price is rounded or truncated to 8 decimal places, and whether the quote's other fee fields agree with its fee.
5. Run the full suite ten times in parallel and confirm identical results.

## Out of Scope

- Load and performance testing, including k6: the simulator is shared, and light load would find nothing.
- Property-based or fuzz testing such as Schemathesis.
- Unit tests of the suite's own helper modules.
- Any LLM call inside the test run.
- Endpoints the simulator lacks, and BVNK's real sandbox or production APIs.
- Asking BVNK about repo visibility; the repo is public by decision.
- Fixing the simulator's defects or debatable status codes; the suite reports them.

## Further Notes

### Simulator facts from discovery

- Host: `https://qa-simulator.test.bvnk.com`. The brief's `http://bvnksimulator.pythonanywhere.com` returns 404 for every path.
- A new account has three wallets: 3.7 ETH, 46,500 TRX and 10,400 USDT. ETH uses 8 decimal places; TRX and USDT use 6. Prices use 8. Wallet IDs are global integers and differ between accounts.
- Amounts are strings. Prices moved by up to 4% between consecutive quotes in discovery, and by up to 6.4% in ticket 09.
- Quote lifecycle: pending; on acceptance, accepted with payment processing; about 5 seconds later, settled with payment success, when balances move. A quote not accepted within 20 seconds expires.
- Access tokens last 24 hours.
- Found in ticket 07: the simulator sits behind an AWS load balancer, which answers 502 or 503 with its own HTML page when the backend drops out. On 29 November it did so three times in 72 minutes: for about four seconds, for 1.3 seconds and, the third time, for at least six. The third was a restart that wiped the simulator's data: `/health` dates the backend's start to 22:06:34 UTC, six seconds after that outage's first 502, and wallet IDs began again below the 2684 reached before it. A test in flight across such a restart would next see a 401 or a 404, which the run summary counts as unexpected; this is inferred from the wallet IDs, not observed. AWS documents 504 as the load balancer's own answer too, when the backend does not respond in time, so the suite counts all three. No request limit was found, up to 33 calls a second.
- Found in ticket 08: `GET /health` sometimes returns 500, the simulator's own `Internal Server Error`, while an account is being created. It did so in 3 of 16 probe rounds that paired a health read with `GET /init`, in none of 52 health reads with no account creation beside them, and in none of 5 rounds beside a wallet read. In the one failing full run whose calls were kept, the failed read ended within a millisecond of two other workers' account creations. No trigger tried hits every time, so it is not a known defect and has no test. The tests run in parallel, and none reads `/health`.
- Found in ticket 09: prices are rounded to 8 decimal places, not truncated. In 34 of 68 quotes of 987 TRX → ETH the displayed price is above the price the output amount implies, which truncation cannot produce; the other 34 fit either. A quote by target amount is not truncated either: 0.0000795698… is shown as 0.00007957, and a source amount of 0.0795778494… as 0.07957785.
- Found in ticket 09: a quote's other fee fields agree with its fee. `fees.value.service` repeats `fee`, `fees.percentage.service` is `0.01`, the rate as a percentage, and `processingFee` and both `processing` entries are `0`. Seen on 68 quotes by source amount and 5 by target amount.

### Minor issues for the README only

- Negative pagination values are accepted.
- `GET /health` sometimes returns 500 while an account is being created; the simulator facts above hold the evidence. No test reads `/health`.
- A quote created from a target amount follows a different path. Found in ticket 09, on five fresh accounts: ETH → 1000 TRX quoted a source amount of 0.07957785 ETH, a price of 0.00007957 and a fee of 0.000007956989247311827956989247313 every time.
  - Its price did not move between the five quotes; a quote by source amount moved by up to 6.4% between consecutive quotes.
  - Its fee is 0.01% of the amount exchanged, the source amount less the fee, not of the source amount, and is reported unrounded, to 33 decimal places. The two fees differ by one part in 10,000: under half a unit of ETH's precision while the source amount is under 0.5 ETH, so the test checks the fee to that precision.
  - Its price is source units per target unit, the inverse of the price on a quote by source amount. This is BUG-07.
  - The money moves as quoted: the TRX wallet gained exactly 1000 and the ETH wallet lost exactly 0.07957785.
- No quote field shows the amount after the fee: `amountInNet`, `amountInGross` and `amountDue` all equal the source amount, and `netPrice` equals `grossPrice`, although the output amount is computed from the source amount minus the fee.
- `payInMethod` and `useMaximum` are accepted but ignored.
- Expired quotes and insufficient funds return 412 (Precondition Failed), and a second accept returns a bare 400; 422 and 409 (Conflict) would be more conventional.
- Prices are displayed to a fixed 8 decimal places, but the output amount is computed from the unrounded price, so no money is lost. On low-value pairs the displayed price keeps about four significant digits (0.00007872 shown against 0.0000787234… implied), so one quote confirms the fee only to about ±60%. Only the price check proves the fee was deducted (the fee check proves it is reported; the balance checks prove the quoted amounts were honoured), which is why the 30-quote test exists.
