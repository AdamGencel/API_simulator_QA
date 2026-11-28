# 01: First required trade settles

**What to build:** The thinnest working suite: running the tests creates a fresh account, trades 1 ETH for TRX through the whole quote lifecycle, waits for settlement, and proves both wallet balances moved by exactly the quoted amounts. This ticket lays the shared layers every later ticket builds on, and confirms the reporting tools work together before anything depends on them.

**Blocked by:** None (can start immediately).

**Status:** done

- [x] The first commit holds everything already in the repo, before any code: the setup documents, ADRs, discovery record, agents, hooks and the OpenAPI snapshot.
- [x] The project installs with one `uv` command on Python 3.12, with dependencies locked.
- [x] Tooling enforces every mechanical rule the coding standards hand to it: formatting; strict `mypy`, so every signature is typed; unused imports and variables; a banned-API rule on timed sleeps in tests, on `xfail` and on retry plugins (a short grep check where `ruff` cannot match); pytest's `--strict-markers`; and a check that `tests/` holds no subfolders. Each rule is shown to fail on a deliberate violation before it is trusted. The discovery record is excluded from these checks.
- [x] A pre-commit hook runs the formatter, the linter, the type checker and the layout check on every commit, and a commit that fails any of them is rejected.
- [x] Base URL, request timeout, settlement timeout and poll interval each come from configuration and can be overridden by an environment variable. The base URL defaults to the simulator host from the recruiter's email.
- [x] The API layer has one method per endpoint the ticket needs (create account, list wallets, get wallet, create quote, get quote, accept quote). Any non-2xx response raises one error type carrying the status and body. It sends invalid values through without validating them, can be constructed without a token, masks tokens in logs, and attaches each request and response to the Allure report.
- [x] Wallet and Quote models hold only the fields tests read, with `Decimal` amounts and statuses as the closed sets the spec lists (quote, payment and wallet status); extra fields are ignored. A status outside its set fails with an error naming the field and the value.
- [x] The settlement wait polls every 0.5 seconds and stops on any final state. Success returns the quote; any other final state, or the timeout, fails with the last state seen. Each state change appears as an Allure step.
- [x] Each test gets a fresh account through a fixture, and tests run in parallel with `pytest-xdist`.
- [x] The 1 ETH → TRX test creates a quote, accepts it, waits for settlement, and asserts the source wallet fell by exactly the source amount and the target rose by exactly the output amount.
- [x] Every run writes a self-contained `pytest-html` report.
- [x] Allure Report 3 renders the results `allure-pytest` writes from a local run. If it cannot, stop and report before going further.
- [x] `CLAUDE.md` lists the install, test, lint and type-check commands, and notes that the simulator is shared and must not be hammered.
- [x] The best-practices-guardian review passes, and the work lands as one commit.

## Comments

### Technical PM record, 2026-11-27

The ticket passes: every applicable score is 5, and the guardian's final verdict is PASS with nothing open. The suite holds one test, `test_settled_trade_moves_only_its_two_wallets_by_the_quoted_amounts[1-ETH-to-TRX]`, which passes against the live simulator in about 7 seconds.

#### Scorecard

| Criterion | Score | Evidence |
|---|---|---|
| Correctness | 5 | The one test this ticket requires passes and proves the trade exactly: source −1 ETH (the test's input), target + the quoted output amount, third wallet unchanged. No failures. |
| Code quality | 5 | Guardian PASS, no violation and no judgement call open, on the whole change. Every file sits in the home the layout table gives it. |
| Testing principles | 5 | Scored on what this ticket owns: business outcome (accepted state, exact balance changes, nothing else moved) and isolation (a fresh account per test; five simultaneous runs pass). Expected values come from the test's input and the quote returned at creation. Preconditions belong to ticket 02 and negative cases to tickets 05 to 07. |
| Approach | 5 | Each tooling choice carries its reason in `pyproject.toml`; each design choice is listed under Decisions below with its reason. |
| Clean | 5 | The whole-change review hunted for repeated knowledge and found two literals stated twice; both now have one definition. No dead code; comments give reasons only. |
| Fast | 5 | The test body takes 5.5 s, of which 5.1 to 5.3 s is the simulator settling the trade. Four workers. The only sleep is the 0.5 s pause between polls, and lint bans any other. |
| Reliable | 5 | Five runs started together on five fresh accounts gave identical results: all passed, same state path, settled after 5.1 to 5.2 s. Done twice, by the qa-engineer and again on the final tree. No retry mechanism exists, and lint plus a lock-file check keep it so. |
| Easy to understand | 5 | The test is 20 lines in three blocks, and its name states the outcome. A failure names the wallet, both balances, the actual change and the expected change. |
| AI-native | 5 | Scored on the half a single ticket can show: every agent artefact used here has evidence that it worked (below). Whether the judgement is new to a reviewer is scored on the whole submission. |

#### Guardian verdict

Final verdict, on the whole change, verbatim:

```text
VERDICT: PASS

Violations
- none

Judgement calls
- none

Tooling
- clean (ruff format --check: 35 files already formatted; ruff check: all checks passed; mypy: no issues in 11 source files)
```

"The earlier finding is closed, and the two edits introduced nothing new. No violation or judgement call remains open on the change as a whole."

How it got there:

| Review | Scope | Verdict | Findings and outcome |
|---|---|---|---|
| 1 | Tooling scaffold | CHANGES NEEDED, then PASS | Two comments over one line, the repo root defined in both check scripts, spec citations without a path: fixed. Judgement call on the repo-wide sleep ban: kept (decision 7). |
| 2 | Framework code | CHANGES NEEDED | Final states belonged in `models.py`; the test did not assert the wallet that should stay; the wait read its settings from the API object; a logger level was set at import. All four adopted. |
| 3 | Framework code | CHANGES NEEDED, then PASS | A misnamed loop variable and a comment that gave a median and a maximum as a range: fixed. The logger setting moved from a conftest hook to `addopts`. |
| 4 | Tests | PASS | Nothing. |
| 5 | Whole change, read fresh | CHANGES NEEDED | Four violations: two literals stated twice in `api.py` (a rename would have silently stopped the masking), Python version repeated in `pyproject.toml`, an untrue comment, a four-job function. Five judgement calls: wallets matched by currency, not ID; the accept response discarded; "status" used for the state pair; public-looking private constants; a `CLAUDE.md` sentence that contradicted the qa-engineer's five-run rule. All nine adopted. |
| 6 | Whole change | PASS, one judgement call | A parameter typed wider than its use. Adopted. |
| 7 | The two edited files | PASS, nothing open | Quoted above. |

Review 5 is the one to notice: four partial reviews had passed, and a fresh read of the whole change still found nine things.

#### Decisions

Structure and tooling

1. **Two commits.** `e65414f` holds what existed before any code; this commit holds the ticket. The first criterion asks for the first, the last for the second.
2. **A real package.** `bvnk_api` in `src/`, built with `uv_build` (uv's own backend, no configuration). `.python-version` pins 3.12, so `uv sync` is the one install command.
3. **Dependencies split by purpose.** `dependencies` is what a test run needs; the `dev` group is what checks the code.
4. **Line length 100**, so signatures and test names that state an outcome stay on one line.
5. **Ruff rule sets** `E`, `W`, `F`, `I`, `B`, `UP`, `PT`, `TID251`, each with its reason beside it in `pyproject.toml`.
6. **Banned APIs live in ruff where ruff can see them**: `time.sleep`, `pytest.xfail`, `pytest.mark.xfail`, `pytest.mark.flaky`, the `flaky` module. `scripts/checks/banned_patterns.py` covers the two things ruff cannot see: a retry plugin in `uv.lock`, which activates without an import, and `xfail` applied by string name.
7. **The sleep ban is repo-wide with one inline exemption**, the pause between polls in `settlement.py`. A per-file ignore would exempt the whole file from every banned API.
8. **Lint covers `src/`, `tests/` and `scripts/`.** `docs/discovery` is excluded as the ticket says. `.claude` is excluded too: the hooks run on the system Python and are the candidate's guard configuration, so reformatting them was not mine to decide (see For the candidate).
9. **`mypy` strict** over `src`, `tests` and `scripts`, with the pydantic plugin. `allure` ships type information, so nothing is relaxed.
10. **pytest options.** Four workers, the same load on the shared simulator from a laptop and from CI. Both reports on every run. `--max-worker-restart=0`, because `allure-pytest` runs `--clean-alluredir` in every xdist worker: a worker restarted after a crash would wipe the results written so far (reproduced: 0 of 4 result files left). With the flag a crash stops the run. `--log-disable=httpx`, because httpx's own request line repeats the API layer's record. No marker is registered yet; `slow` and `known_bug` arrive with the tickets that use them.
11. **Pre-commit runs local hooks through `uv run --locked`**, check-only and on every commit, so tool versions have one source and the hook runs the commands CI will.
12. **Allure Report 3 runs through `npx allure@3.33.0`.** No `package.json`: the repo gains no second toolchain before CI needs one.

Framework

13. **`Settings` is a frozen dataclass built by `load_settings()`** from `BVNK_BASE_URL`, `BVNK_REQUEST_TIMEOUT_SECONDS`, `BVNK_SETTLEMENT_TIMEOUT_SECONDS` and `BVNK_POLL_INTERVAL_SECONDS`. Nothing reads the environment at import. Defaults: the email's host, 10 s, 15 s, 0.5 s.
14. **`create_account()` returns the access token**, and the `api` fixture builds the authenticated `TradingApi` from it. The token never leaves the fixture.
15. **`ApiError` carries the status and the raw body.** Its message is one masked line, because pytest's summary and Allure's status show only the first line.
16. **One masked text feeds both the log record and the Allure attachments.** The `Authorization` header and the `access_token` field show as `***`.
17. **`amountIn` goes out as fixed-point text.** `str(Decimal("0.000000001"))` is `"1E-9"`, and a float loses precision.
18. **Models.** Statuses are `StrEnum` closed sets; pydantic's own error already names the field and the value, so nothing wraps it. `Quote` holds only `uuid`, `output_amount` and the two statuses. Quote IDs are `str`, so later negative tests can send a malformed one.
19. **Lifecycle states live in `models.py`**: `QuoteState`, a public `ACCEPTED_STATE`, and the settled and expired states behind `Quote.is_settled` and `Quote.is_final`. My first brief put them in `settlement.py`; the guardian was right that the layout table and the spec put them with the models.
20. **`wait_for_settlement(api, quote_uuid, settings)`** takes its settings explicitly. `SettlementError` is an `AssertionError`, so a trade that does not settle reports as a failed expectation, not a broken test. Its messages say "state" for the status pair; the ticket and spec say "status".
21. **Two named assertions**: `assert_balance_changed` and `assert_other_wallets_unchanged`. The second matches wallets by ID and also fails on a wallet that disappears or appears.

Test

22. **One parametrised test with the named case `1-ETH-to-TRX`**, so ticket 02 adds two lines for the other trades.
23. **Expected values.** The source wallet must fall by the test's own input. The target must rise by `output_amount` from the quote as returned at creation.
24. **Scope moved in two places.** The no-other-wallet check comes forward from ticket 02, because the standards require it of any test that moves balances. The accepted-state assertion is new: spec story 45 asks for it and no ticket's criteria owned it. The pending-state assertion stays with ticket 02, whose criteria name it.
25. **The captured log stays in the Allure report** as the linear view of a test, at the cost of showing each call twice.
26. **`research-team` was not used.** No question here was both unclear and costly to get wrong; the one risk worth checking early, Allure 3 reading `allure-pytest` results, was settled by trying it.
27. **No ADR.** None of these is hard to reverse.

#### Evidence

Install. `uv sync` resolves 43 packages onto CPython 3.12.16: httpx 0.29.0, pydantic 2.14.4, pytest 9.2.0, pytest-xdist 3.8.0, pytest-html 4.2.0, allure-pytest 2.16.2, ruff 0.17.6, mypy 2.4.1, pre-commit 4.7.0.

Each rule failing on a deliberate violation, planted in a throwaway clone, never in the working tree:

| Rule | Planted violation | Command | Failing output |
|---|---|---|---|
| Formatting | `assert  1==1` | `ruff format --check .` | `1 file would be reformatted` |
| Typed signatures | `def untyped(value):` | `mypy` | `error: Function is missing a type annotation  [no-untyped-def]` |
| Unused import | `import json` | `ruff check .` | ``F401 `json` imported but unused`` |
| Unused variable | `unused = 1` | `ruff check .` | ``F841 Local variable `unused` is assigned to but never used`` |
| Timed sleep | `time.sleep(1)`; `from time import sleep` | `ruff check .` | ``TID251 `time.sleep` is banned: wait on a condition with a timeout instead`` |
| `xfail` | `@pytest.mark.xfail`; `pytest.xfail(...)`; `pytest.param(1, marks=pytest.mark.xfail)` | `ruff check .` | ``TID251 `pytest.mark.xfail` is banned: known-defect tests fail the run`` |
| Retry marker and module | `@pytest.mark.flaky(reruns=3)`; `import flaky` | `ruff check .` | ``TID251 `pytest.mark.flaky` is banned: retries turn race-condition defects into green runs`` |
| Retry plugin installed | `uv add pytest-rerunfailures` | `python scripts/checks/banned_patterns.py` | `uv.lock:816: retry plugin locked as a dependency` |
| `xfail` by name | `request.node.add_marker("xfail")` | `python scripts/checks/banned_patterns.py` | `tests/test_violation.py:5: xfail applied by name` |
| Registered markers | `@pytest.mark.not_registered` | `pytest` | ``'not_registered' not found in `markers` configuration option`` |
| Flat `tests/` | `mkdir tests/unit` | `python scripts/checks/flat_tests.py` | `tests/unit: tests/ must stay flat, with no subfolders` |
| Commit rejected | each of the above staged, then `git commit` | pre-commit | `Failed` for `ruff-format`, `ruff-check`, `mypy`, `banned-patterns` and `flat-tests` in turn |
| Discovery excluded | none; `docs/discovery/` untouched | `ruff check .`, then `ruff check --no-force-exclude docs/discovery` | `All checks passed!`, then `Found 195 errors.` |

Configuration. With all four variables set, `load_settings()` returns `Settings(base_url='http://example.test', request_timeout_seconds=3.0, settlement_timeout_seconds=20.0, poll_interval_seconds=0.25)`. `BVNK_POLL_INTERVAL_SECONDS=fast` fails with `BVNK_POLL_INTERVAL_SECONDS must be a number of seconds, got 'fast'`. `BVNK_BASE_URL=http://bvnksimulator.pythonanywhere.com uv run pytest` fails with `ApiError: GET /init returned 404`, the brief's dead host.

API layer. Without a token, `list_wallets()` raises `ApiError: GET /api/wallet returned 401: {"detail": "Not authenticated"}`, with `status` 401 and the raw body. A zero source amount reaches the server, which answers with its own 400. Tokens: a spy plugin kept in the scratchpad recorded the real token of a run, and a search of `reports/` for it (the HTML report, every Allure result and attachment) found nothing. The attachments show `authorization: ***` and `"access_token": "***"`.

Models. A status outside its set fails naming the field and the value:

```text
1 validation error for Quote
quoteStatus
  Input should be 'PENDING', 'ACCEPTED', 'PAYMENT_OUT_PROCESSED' or 'EXPIRED' [type=enum, input_value='SETTLED', input_type=str]
```

`paymentStatus` with `FAILED` and a wallet `status` of `FROZEN` fail the same way. Extra fields are ignored.

Settlement wait. Success: the Allure steps read `State ACCEPTED/PROCESSING after 0.1 s`, then `State PAYMENT_OUT_PROCESSED/SUCCESS after 5.2 s`. Timeout: `BVNK_SETTLEMENT_TIMEOUT_SECONDS=1 uv run pytest` fails with `SettlementError: Quote <uuid> did not reach a final state within 1.0 s; last state ACCEPTED/PROCESSING`. Other final state: a quote never accepted, waited on with a 40 s timeout, fails after 21 s with `Quote <uuid> reached EXPIRED/EXPIRED instead of settling`, and no balance moved.

Assertions, on hand-built wallets: `assert_other_wallets_unchanged` passes when nothing else moved and fails for a changed wallet, a missing wallet, a new wallet in an untraded currency and a new wallet in a traded currency, for example `Wallets other than the traded ETH wallet 1, TRX wallet 2 moved: BTC wallet 3: balance went from 2 to 2.5`.

Reports. `uv run pytest` writes `reports/report.html`, one file whose only external reference is pytest-html's own credit link. `npx --yes allure@3.33.0 generate reports/allure-results --output reports/allure-report --clean` renders the run: `summary.json` gives `{"stats":{"total":1,"passed":1},"status":"passed"}`, and the test's step tree shows each request with its request and response attached, the wait as one parent step holding the polls and the two state changes, and the fixtures' calls under setup.

The test. One run makes 17 simulator calls and takes 6.9 to 7.2 s in total, 5.5 s in the test body. Five runs started together, each on a fresh account and each writing its reports to its own folder. The qa-engineer ran this in dispatch F with the same outcome; the table is the repeat on the final tree, after the last changes to the test:

| Run | Outcome | Duration | State path | Settled after | ETH change | TRX change |
|---|---|---|---|---|---|---|
| 1 | passed | 7.62 s | ACCEPTED/PROCESSING → PAYMENT_OUT_PROCESSED/SUCCESS | 5.1 s | −1.00000000 | +12809.529730 |
| 2 | passed | 7.65 s | same | 5.2 s | −1.00000000 | +12485.237838 |
| 3 | passed | 7.63 s | same | 5.1 s | −1.00000000 | +12261.931579 |
| 4 | passed | 7.66 s | same | 5.2 s | −1.00000000 | +12748.725000 |
| 5 | passed | 7.63 s | same | 5.1 s | −1.00000000 | +12446.123684 |

The TRX amounts differ because each run got its own live quote; each run's own assertion against its quote passed.

#### How the agents did the work

| Dispatch | Agent | Work | Result |
|---|---|---|---|
| A | engineer | Tooling scaffold; every rule shown failing | Done; two questions returned |
| B | qa-engineer | The failing test and fixtures | Red: `No module named 'bvnk_api.api'` |
| C | engineer | Configuration, models, API layer, wait, assertion | Green; guardian CHANGES NEEDED; two questions returned |
| D | qa-engineer | Test changed for the decided findings | Red: `cannot import name 'assert_other_wallets_unchanged'` |
| E | engineer | Findings applied | Green; guardian PASS |
| F | qa-engineer | Five simultaneous runs; readability check | 5 of 5 identical; guardian PASS |
| — | guardian | Whole change, read fresh | CHANGES NEEDED: nine findings |
| G | qa-engineer | Test changed for two of them | Red: `cannot import name 'ACCEPTED_STATE'` |
| H | engineer | The other seven applied | Green |
| — | guardian | Whole change | PASS, one judgement call |
| I | engineer, qa-engineer | That call applied | Green |
| — | guardian | Confirmation | PASS, nothing open |
| — | technical PM | Gate on the final tree: every check, one run, Allure render, five simultaneous runs | All pass; 5 of 5 identical |

Questions the agents returned and how I settled them: a crashed xdist worker wiping the Allure results (decision 10); where the final states live (decision 19); whether the wait takes its settings explicitly and where the httpx logger is quieted (decisions 20 and 10); whether to assert the pending state here (decision 24).

The `block-cd` hook stopped one `cd` an agent issued. No deliberate violation entered the working tree: they lived in a clone under the scratchpad.

I made three edits myself instead of dispatching them: the two `addopts` lines that settle the agents' questions (`--max-worker-restart=0`, `--log-disable=httpx`), and the `CLAUDE.md` section, which I kept out of the agents' hands because it is an instruction file.

#### Notes for later tickets

- Ticket 02: the trade test already asserts the accepted state, both balance changes and that no other wallet moved. Still open there: preconditions, the quote-against-request checks including `PENDING/PENDING`, fee, price and the doubled-fee control. `Quote` needs the fields those checks read.
- Ticket 05: a zero source amount returns 400 with the detail `One of 'amountIn' or 'amountOut' must be specified but not both.` The simulator treats zero as absent.
- Ticket 06: the wait already stops on `EXPIRED/EXPIRED`; waiting for expiry as the expected state is still to build.
- Ticket 10: pin `allure@3.33.0` in CI as `CLAUDE.md` does.

#### For the candidate

1. **Hooks and lint.** `.claude/hooks/` is outside the checks. Bringing it in means ruff reformats three hook files, three lines over 100 characters get wrapped, and `shell_words.py` needs one type annotation. The hooks are your guard configuration, so I left them alone.
2. **Rules the guardian proposed for `CODING_STANDARDS.md`.** Each fix is in the code, but the standards are unchanged, so a repeat would again be a judgement call. Its wording:
   - **A comment's figures match their source**: cite a measurement as what it is (median, maximum), not as a range.
   - **Wallets are matched by ID.** Currency is not unique to a wallet.
   - **Assert the act's response.** A discarded response from the call under test is an unchecked step.
   - **One word per concept.** Code and messages name one thing one way, glossary term or not.
   - **Module-private constants start with an underscore.**
   - **Instructions agree.** A new rule in `CLAUDE.md` is checked against agent files and tickets.
   - **A parameter asks only for what the function reads.** A helper that uses a mapping's values takes the values, not the mapping.
   - Two more from review 2, whose wording was not kept: a function takes its configuration as an argument, and a module sets no global state at import.
3. **`CLAUDE.md` changed**: a Commands section and the note about the shared simulator, as this ticket requires. Please read it.
4. **Your machine changed.** `uv` was missing, so I installed it with Homebrew (0.13.10); Homebrew ran its routine cleanup of old versions and cached downloads as it did so. uv then downloaded CPython 3.12.16, and `npx` cached `allure@3.33.0`.

### Follow-up, 2026-11-28

Settled after this record, in the main session. The hooks are now under ruff (py39 target) and strict mypy, so decision 8 and item 1 above no longer hold. The spec and this ticket now say "state" for the quote and payment status pair, as the code does. The guardian's proposed rules are in `CODING_STANDARDS.md`.
