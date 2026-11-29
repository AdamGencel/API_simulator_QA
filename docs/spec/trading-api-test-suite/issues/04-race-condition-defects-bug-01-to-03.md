# 04: Race-condition defects BUG-01 to BUG-03

**What to build:** Tests for the three defects where trades overlap before settlement: two trades from one wallet debit it once (BUG-01), two trades into one wallet lose a credit (BUG-02), and a quote accepted after its funds were spent elsewhere still settles, leaving a negative balance (BUG-03). Each asserts the correct behaviour and fails until BVNK fixes it.

**Blocked by:** 02, 03

**Status:** done

- [x] Each defect reproduces in five out of five manual attempts before its test is written. Overlap comes from sequential accepts inside the settlement window, not threads.
- [x] The check of whether a wallet's available balance drops at acceptance is done, and the result is recorded in the known-defect register.
- [x] BUG-01 asserts the source wallet is debited by both source amounts.
- [x] BUG-02 asserts the target wallet is credited with both output amounts.
- [x] BUG-03 asserts no wallet balance goes negative, and balances move only if the trade settles successfully.
- [x] Each test carries its `known_bug` marker, fails against today's simulator, and is listed in the known-defect register with steps to reproduce and impact.
- [x] The best-practices-guardian review passes, and the work lands as one commit.

## Comments

### Technical PM record, 2026-11-29

The ticket passes: every applicable score is 5. A run now ends `4 failed, 3 passed`, then `4 failed: known defects BUG-01, BUG-02, BUG-03, BUG-04. Unexpected failures: 0`. The three new tests each assert the correct behaviour and fail with a message that carries their bug ID. A settlement failure inside a known-defect test now counts as an unexpected failure, which closes the nit ticket 03 left.

The guardian's one review found one blocking breach of a written rule and three remote ways BUG-03's test could pass with the defect still present. All four are fixed and verified. At the candidate's request, a second guardian check confirmed the blocking fix alone: PASS. No other review ran.

The whole change is uncommitted. The last criterion's "lands as one commit" is the candidate's step; its box is ticked so that this file is true once the change lands.

#### Scorecard

| Criterion | Score | Evidence |
|---|---|---|
| Correctness | 5 | Two full runs on the final tree: `4 failed, 3 passed in 16.06s` and `in 16.04s`. Every failure is a known defect, reproduced 5 of 5 before its test was written and recorded in `BUGS.md`. The three required trades pass. |
| Code quality | 5 | The guardian's one blocking finding (two helpers took a `Quote` and read only its UUID) is fixed; lint, format and strict mypy pass. Its six nits: five fixed, one recorded here. A second guardian check, scoped to the blocking fix, gave PASS. The new code sits in the homes the layout table names. |
| Testing principles | 5 | Four preconditions raise `PreconditionError`: wallets ready, the trades overlapped, the source wallet ran short, the rejection came inside the acceptance window. Expected values: BUG-01 from the test's two source amounts, BUG-02 from the two quotes' output amounts at creation, BUG-03 from the wallets read before the Act. BUG-03 also asserts that nothing moved. Each test has a fresh account. |
| Approach | 5 | Each choice below has its reason. The ones a reader meets in code carry it there: the comment over `SettlementError`, over the two amounts in BUG-01, over `_REJECTION_STATUSES` and over the one-second margin. |
| Clean | 5 | One test file of 164 lines. BUG-01 and BUG-02 share one helper for the overlap. `wait_for_final_state` and `wait_for_settlement` share one polling loop. The fix pass deleted the one conditional assertion helper. |
| Fast | 5 | BUG-01 and BUG-02 take 6.3 to 6.5 s: one settlement time, since both trades settle together. BUG-03 takes 11.3 to 11.4 s: two settlements in sequence, which its scenario requires. Nothing sleeps. The full run takes 16.0 s on four workers. |
| Reliable | 5 | Each new test failed the same way in all 8 of its runs. The overlap is proven 0.5 to 0.9 s after the first accept, inside about 5 s of settlement time; the stale quote is accepted 5.8 to 6.3 s into its 20 s window. A run that misses either margin fails loudly as a missed precondition. No retries. |
| Easy to understand | 5 | The failures read `BUG-01: ETH wallet 706: balance went from 3.70000 to 1.70000000, a change of -2.00000000; expected a change of -3` and `BUG-03: ETH wallet 703 holds a negative balance of -2.30000000`. Each test body is three blocks; BUG-01's and BUG-02's Act is one line. |
| AI-native | 5 | Scored on what one ticket can show. The classification fix was shown wrong before and right after, offline and then live with a 1 s settlement timeout. The qa-engineer added a guard nobody asked for (an expired quote's 412 would have reported BUG-03 as fixed). The guardian traced three false-pass paths; each fix was then proven on a stub, 14 cases. |

#### Guardian verdict

One review of the whole change, sorted into blocking findings and nits as the candidate asked. The verdict is quoted with its paths shortened and without its nits, which the table lists.

```text
VERDICT: CHANGES NEEDED

One written-rule breach blocks. The last run shows all three tests failing under their own bug IDs. The first three nits are the only false-pass paths I found: all remote, all in BUG-03.

Blocking
- tests/test_trade_concurrency.py:103,132 — A parameter asks only for what the function reads — `first_quote: Quote, second_quote: Quote` and `quote: Quote`; both helpers read only `.uuid` → `first_quote_uuid: str, second_quote_uuid: str` and `quote_uuid: str`, as `wait_for_settlement` takes.

Tooling
- clean: `ruff check`, `ruff format --check`, `mypy`, `scripts/checks/banned_patterns.py`.
```

| Finding | Outcome |
|---|---|
| Blocking: `_settle_two_overlapping_trades` and `_accept_and_return_whether_settled` took `Quote` objects and read only the UUID. | Fixed: both take UUID strings, as `wait_for_settlement` does. Verified by reading the diff, by mypy, and by two full runs. |
| Nit: a stale trade that settled without a negative balance (a balance clamped at zero) would pass. | Fixed (decision 10): the test now asserts the stale trade did not settle and that no balance moved, without a condition. |
| Nit: any 4xx counted as a rejection, so a 401, 404 or 429 would report BUG-03 as fixed. | Fixed (decision 11): four named statuses. |
| Nit: quote timestamps are whole seconds, so a quote may expire up to 1 s early, and a 412 at 19 to 20 s would pass as a rejection. | Fixed (decision 12): the guard starts one second before the window's end. |
| Nit: `BUGS.md` rounded 8,130.765789 down, against its other bounds. | Fixed: `8,131 to 8,432 USDT`. The guardian checked the other figures against the raw data and found them right. |
| Nit: the reproductions sent `amountIn` as a JSON number, 1.1 to 1.7 s apart; the register's steps show a string and no pause. | Fixed: each entry now says so and cites the test's own 8 runs, which send a string. |
| Nit: ticket 01's decision 20 and ticket 02's decision 5 call `SettlementError` an `AssertionError`. | Recorded here (decision 1). Those records are history and stay as written. |

The fixes to the three false-pass paths were verified by reading, by the two full runs, and by a scratch proof on a stub API (Evidence).

At the candidate's request, the guardian then checked the blocking fix alone, with no new nits sought:

```text
VERDICT: PASS

The fix meets A parameter asks only for what the function reads. Lint and type checks are clean.
- _settle_two_overlapping_trades (tests/test_trade_concurrency.py:110-111) takes first_quote_uuid: str, second_quote_uuid: str; _accept_and_return_whether_settled (line 140) takes quote_uuid: str. All three call sites pass .uuid (lines 42, 62, 88).
- No new rule breaches: quote_uuid: str matches settlement.py:15,24 and api.py:98,101.
- ruff check, ruff format --check and mypy pass.
```

#### Decisions

The fix ticket 03 left

1. **`SettlementError` is a plain `Exception`.** The known-defect plugin files every failed assertion in a marked test's body under its bug ID. Every test waits for settlement before it asserts, so a wait that fails has checked nothing the test is named for: it is an error, as `ApiError` and `PreconditionError` are. Ticket 03's decision 3 already listed "a timeout" among the unexpected failures. This reverses ticket 01's decision 20, and ticket 02's decision 5 no longer has an opposite to mirror.
2. **The cost is one Allure label.** A required trade that does not settle now shows as `broken`, not `failed`. Its category (Test defects), pytest's exit code and the summary line are unchanged.
3. **One exception for both causes**, the timeout and a final state other than settled. Changing only the timeout would leave an accepted trade that expired in a BUG-01 test filed under BUG-01.
4. **Rejected: teaching the plugin about `SettlementError`** (it would tie the plugin to one module, and the next assertion subclass would reopen the hole), and a second wait for known-defect tests (two functions for one job).
5. **The reason sits over the class**, in one comment line, so nobody restores the old base class. No ADR: the change is one line and easy to reverse.

The tests

6. **`tests/test_trade_concurrency.py`**, the spec's name for this behaviour area.
7. **Two tests for BUG-01 and BUG-02, not one parametrised test.** They are two behaviours whose expected values are computed differently. Each name states its criterion. Their shared flow is one helper, `_settle_two_overlapping_trades`.
8. **BUG-01 trades 1 ETH and 2 ETH**, not discovery's 1 and 1, so the final balance shows which debit stayed: the second's, every time.
9. **The overlap is a checked precondition.** After the second accept the first quote must still be `ACCEPTED/PROCESSING`. Without the check, a simulator that settled faster would let the test pass with no overlap and report a fixed defect.
10. **BUG-03 asserts three things: no wallet balance is negative, the stale trade did not settle, and no balance moved after the spending trade settled.** The ticket says "balances move only if the trade settles successfully". The test is stricter: the Arrange proves the wallet holds 0.7 ETH against a 3 ETH quote, so a settled trade is wrong whatever the balances read. The spec names the valid fixes as "either a rejected acceptance or a failed settlement", and the test passes on both.
11. **A rejection is 400, 409, 412 or 422.** The simulator has never rejected this acceptance, so the spec names no code. These are the statuses it uses to refuse a quote or an acceptance elsewhere, and the 409 the spec calls conventional. Any other status is an error: a rate-limited 429 must not read as a fix.
12. **A rejection must come inside the acceptance window.** Today the simulator answers an expired quote with 412. Without the guard, a run slow enough to let the stale quote expire would pass and print `Fixed defects: BUG-03`. The test times the quote from before its request and treats a rejection from 19 s on as a missed precondition; the one-second margin covers the simulator's whole-second timestamps.
13. **BUG-03's first trade settles before the stale accept.** That isolates BUG-03 from the overlap defects. The test also requires the source wallet to hold less than the stale quote's amount by then.
14. **Each marked test asserts only its criterion.** No fee, price or quote-against-request checks: the required trades cover those, and each extra assertion is one more failure a bug ID could claim.
15. **`wait_for_final_state` returns the quote in any final state.** BUG-03 needs it for a fix that ends the stale trade unsettled. It shares `_poll_until_final` with `wait_for_settlement`. The expiry wait and its deadline stay with ticket 06.
16. **`assert_no_negative_balance` lives in `assertions.py`**; the helpers with one caller stay in the test file.

The register

17. **The available-balance result is recorded in BUG-01**, for all fifteen reproductions, and again in BUG-03 with its own readings: neither `balance` nor `available` drops at acceptance.
18. **Claims stop at what was seen.** The register says the first debit is "absent from the final balance", not "never debited": no reproduction read the balance between the two settlements. Each cause is marked "Inferred, not confirmed", and each entry lists what was not checked.

Process

19. **The reproduction scripts stay outside the repo**, as ticket 03's did. Their figures are below.
20. **One guardian review, then a check of its blocking fix alone** (PASS, at the candidate's request). I fixed its blocking finding and its three false-pass paths, although the latter were nits: a known-defect test that can report a false fix is the failure this suite must not have.
21. **No `research-team` call.** No question here was both unclear and costly; the one design question, the exception's base class, had a written rule to settle it (ticket 03's decision 3).
22. **`config.py`'s latency comment is untouched.** It is outside this ticket (Open nits, 6).

#### Evidence

Fifteen reproductions on fresh accounts, one after another, with sequential accepts and no threads (qa-engineer, 267 calls). Every quote request returned 201 in `PENDING/PENDING`, every accept returned 200 in `ACCEPTED/PROCESSING`, and every trade reached `PAYMENT_OUT_PROCESSED/SUCCESS`. In BUG-01 and BUG-02 the first quote read `ACCEPTED/PROCESSING` straight after the second accept, every time.

BUG-01, 1 ETH → TRX then 2 ETH → USDT. Correct: ETH falls by 3.

| Attempt | First output (TRX) | Second output (USDT) | Between accepts | ETH change | TRX and USDT change |
|---|---|---|---|---|---|
| 1 | 12025.113158 | 5512.962162 | 1.21 s | -2 | both outputs, exactly |
| 2 | 12419.810526 | 5621.059459 | 1.37 s | -2 | both outputs, exactly |
| 3 | 12701.432432 | 5567.010811 | 1.49 s | -2 | both outputs, exactly |
| 4 | 12915.375000 | 5675.108108 | 1.41 s | -2 | both outputs, exactly |
| 5 | 12809.529730 | 5621.059459 | 1.72 s | -2 | both outputs, exactly |

BUG-02, 1 ETH → TRX then 100 USDT → TRX. Correct: TRX rises by both outputs.

| Attempt | First output (TRX) | Second output (TRX) | Between accepts | TRX change | ETH and USDT change |
|---|---|---|---|---|---|
| 1 | 12051.426316 | 442.263462 | 1.08 s | +442.263462 | -1 and -100 |
| 2 | 12209.305263 | 436.146857 | 1.24 s | +436.146857 | -1 and -100 |
| 3 | 12782.505405 | 438.417692 | 1.08 s | +438.417692 | -1 and -100 |
| 4 | 12350.116216 | 449.469612 | 1.18 s | +449.469612 | -1 and -100 |
| 5 | 13137.575000 | 439.379135 | 1.12 s | +439.379135 | -1 and -100 |

BUG-03, the stale quote 3 ETH → USDT, the spending trade 3 ETH → TRX settled first. Correct: rejected or unsettled, and no negative balance.

| Attempt | Stale output (USDT) | ETH after spending | Stale quote's age at accept | Stale accept | Stale final state | ETH after |
|---|---|---|---|---|---|---|
| 1 | 8367.584211 | 0.7 | 7.62 s | 200 | settled after 5.21 s | -2.3 |
| 2 | 8130.765789 | 0.7 | 8.81 s | 200 | settled after 5.13 s | -2.3 |
| 3 | 8209.705263 | 0.7 | 7.37 s | 200 | settled after 5.71 s | -2.3 |
| 4 | 8431.589189 | 0.7 | 7.79 s | 200 | settled after 5.80 s | -2.3 |
| 5 | 8431.589189 | 0.7 | 8.51 s | 200 | settled after 5.22 s | -2.3 |

The available-balance check. In all fifteen attempts each traded wallet's `balance` and `available` were read before the first accept, straight after each accept, and after settlement. Neither dropped at acceptance, and the two were equal in every reading. In BUG-03, straight after the stale accept, ETH read 0.7 and 0.7 against a 3 ETH quote; after settlement both read -2.3.

The classification fix, on scratch tests that call nothing, outside the repo (engineer). Output was identical on `-n 4` and `-n 0`.

| Scratch test | Before | After |
|---|---|---|
| Marked `known_bug("BUG-01")`, raises `SettlementError` | `AssertionError: BUG-01: Quote ... did not reach a final state ...`; `1 failed: known defects BUG-01. Unexpected failures: 0`; Allure `failed`, Product defects | `bvnk_api.settlement.SettlementError: Quote ...`, no prefix; `1 failed. Unexpected failures: 1`; Allure `broken`, Test defects; label `known_bug=BUG-01` kept |
| Unmarked, raises `SettlementError` | `1 failed. Unexpected failures: 1`; Allure `failed`, Test defects | The same line; Allure `broken`, Test defects |
| Marked, a plain failing `assert` | `AssertionError: BUG-01: source wallet balance is 100, expected 90`; known defect; Product defects | Unchanged |

The same fix, live (technical PM): `BVNK_SETTLEMENT_TIMEOUT_SECONDS=1 uv run pytest tests/test_trade_concurrency.py` ended `3 failed in 6.35s`, then `3 failed. Unexpected failures: 3`. Each failure read `bvnk_api.settlement.SettlementError: Quote <uuid> did not reach a final state within 1.0 s; last state ACCEPTED/PROCESSING`, with Allure status `broken` and its `known_bug` label.

Red first. The test file failed collection before the framework code existed: `ImportError: cannot import name 'assert_no_negative_balance' from 'bvnk_api.assertions'`, with no simulator call.

Final tree, live (technical PM):

- `uv run pre-commit run --all-files`: all five checks pass.
- `uv run pytest`, twice: `4 failed, 3 passed in 16.06s` and `4 failed, 3 passed in 16.04s`, each followed by `4 failed: known defects BUG-01, BUG-02, BUG-03, BUG-04. Unexpected failures: 0`.
- The failures of the first run:
  - `AssertionError: BUG-01: ETH wallet 706: balance went from 3.70000 to 1.70000000, a change of -2.00000000; expected a change of -3`
  - `AssertionError: BUG-02: TRX wallet 701: balance went from 46500.00 to 46945.586505, a change of +445.586505; expected a change of +13038.921640`
  - `AssertionError: BUG-03: ETH wallet 703 holds a negative balance of -2.30000000`
- Allure: each new result has status `failed` and its `known_bug` label. The report rendered with the command in `CLAUDE.md` has one category, "Product defects", holding all four known defects.
- BUG-03's steps show both waits: `Wait for quote <uuid> to settle` for the spending trade, then `Wait for quote <uuid> to reach a final state` for the stale one, with `State ACCEPTED/PROCESSING after 0.1 s` and `State PAYMENT_OUT_PROCESSED/SUCCESS after 5.3 s`.
- Pull request mode, collected without running: `3/7 tests collected (4 deselected)`.

Timings, from the Allure steps of the two full runs and the qa-engineer's fifth run:

| Test | Between the two accepts | First accept to the overlap proof | Test duration, the two full runs |
|---|---|---|---|
| BUG-01 | 0.17, 0.18 and 0.24 s | 0.46, 0.57 and 0.68 s | 6.3 and 6.5 s |
| BUG-02 | 0.23, 0.15 and 0.31 s | 0.58, 0.56 and 0.87 s | 6.5 and 6.3 s |

BUG-03 accepted the stale quote 5.83, 5.86 and 6.31 s after requesting it, and took 11.4 and 11.3 s in the two full runs.

Eight runs of each new test (engineer one, qa-engineer five, technical PM two): the same failure every time. BUG-01 read `-2` against `-3` in all eight, and BUG-03 `-2.30000000`. BUG-02's figures follow the price; each run credited only the second output. The qa-engineer's five runs took 14.6 to 16.8 s.

BUG-03's acceptance helper on a stub API, a scratch test outside the repo (technical PM): `14 passed`.

| Stub answers the accept with | Result |
|---|---|
| 400, 409, 412 or 422, 6 s after the request | Not settled |
| 401, 404, 429 or 500 | The `ApiError` propagates |
| 412, at 19.0, 19.5 or 25.0 s | `PreconditionError: Test precondition not met: the acceptance was rejected 19.5 s after the quote was requested, not before 19 s, ... so the rejection may be the quote's expiry` |
| 412, at 18.9 s | Not settled |
| 200, then `EXPIRED/EXPIRED` | Not settled |
| 200, then `PAYMENT_OUT_PROCESSED/SUCCESS` | Settled |

Simulator use for the whole ticket: the fifteen reproductions (267 calls), six runs of the new file, one run of it with the 1 s timeout, and two full runs.

#### How the agents did the work

| Dispatch | Agent | Work | Result |
|---|---|---|---|
| A | engineer | The `SettlementError` fix, with scratch proofs before and after | Misfiled before, an unexpected failure after, on both worker settings |
| B, with A | qa-engineer | Fifteen reproductions with the available-balance check; `BUGS.md`; the failing tests | 5 of 5 for each defect; red on two missing names |
| — | technical PM | Five register sentences cut back to what was seen; the comment over `SettlementError` | — |
| C | engineer | `wait_for_final_state`, `assert_no_negative_balance`, two docstrings | `3 failed: known defects BUG-01, BUG-02, BUG-03. Unexpected failures: 0` |
| D | qa-engineer | Readability, then five runs | One rename, one message, one read removed; identical five times |
| E | guardian | The whole change | CHANGES NEEDED: one blocking finding, six nits |
| F | qa-engineer | The blocking fix and the three false-pass fixes | All checks pass |
| — | technical PM | Register evidence lines; one comment reworded; the gate on the final tree; the stub proof | Above |
| G | guardian | The blocking fix only, at the candidate's request | PASS |

No agent returned a question. The qa-engineer added the acceptance-window guard without being asked and flagged it for a decision; I kept it (decision 12). I had seen the clamped-balance path when I read the test, and meant to report it to the candidate as a limit of the spec's wording. The guardian's finding, with an assert block simpler than the one under review, changed my mind (decision 10). Nothing was committed by any agent.

#### Open nits, for the candidate to accept or drop

1. **`_require_short_of_funds` would raise a bare `StopIteration`** if the source wallet were missing from the list (qa-engineer). The failure would still be an unexpected one.
2. **BUG-01 picks the ETH wallet twice** through `require_wallets_ready_to_trade`, once per target, and discards the second (qa-engineer). A single-wallet picker in `assertions.py` would remove it.
3. **BUG-03's test name leaves out its third assertion**, that no balance moved (qa-engineer). A name with all three passes the 100-character line.
4. **Helper docstrings do not name the `SettlementError` and `ApiError` that pass through them** (qa-engineer). The rest of the suite does the same.
5. **`assert_other_wallets_unchanged(..., traded=())` now has two callers** (ticket 03's nit 6). A wrapper named for "no wallet changed" would read better.
6. **`config.py` says calls "took a median 0.06 s and at most 0.21 s".** One run of this ticket measured a median of 0.17 s and a maximum of 1.09 s over 61 calls (engineer). Ticket 11's ten runs could re-measure it.
7. **Balance messages mix decimal places** (`from 3.70000 to 1.70000000`), because they print what the API sent (engineer).

Ticket 03's open nits 2 to 6 are untouched.

#### Rules proposed for `CODING_STANDARDS.md`

Not added, by the candidate's direction for this ticket.

- **Tests:** "In a known-defect test only the defect's own assertions raise `AssertionError`. Every step before them fails as a `PreconditionError`, an `ApiError` or a `SettlementError`." This sharpens the rule ticket 03 proposed.
- **Tests:** "A known-defect test proves its scenario happened. A premise the defect needs, such as two trades overlapping, is a checked precondition, so the test cannot pass for want of it."
- **Tests:** "A known-defect test asserts every clause of its register entry's Expected." (guardian)
- **Tests:** "A test names each status it accepts, never a range." (guardian)
- **Tests:** "A time guard allows for the granularity of the timestamps it stands in for." (guardian)

#### Notes for later tickets

- Ticket 06: `wait_for_final_state(api, quote_uuid, settings)` returns a quote in any final state, on the settlement timeout measured from the call. The expiry wait still needs its deadline from `Quote.acceptance_expires_at`. Quote timestamps are whole seconds. A `SettlementError` is a plain exception, so `pytest.raises(AssertionError)` will not catch it.
- Ticket 10: a settlement timeout now shows in Allure as `broken`.
- Ticket 11: BUG-01 and BUG-02 prove their overlap within 0.9 s of about 5 s; a slow run fails as `Test precondition not met: ... the two trades did not overlap`, which is a finding about load, not a flaky test. Re-measure the call latency for `config.py` (nit 6).
- Ticket 12: the README can say that nothing is reserved at acceptance (`BUGS.md`, BUG-01), and that BUG-03's test accepts a rejection with 400, 409, 412 or 422 or a trade that ends unsettled.

#### For the candidate

1. **Be ready to defend decision 1.** A required trade that never settles now shows as `broken` in Allure, the label for an error, not `failed`. The run is as red, and its last line is the same.
2. **Decision 10 is stricter than the ticket's sentence.** If you want the spec to match the test, its BUG-03 row could read "the stale trade does not settle, no wallet balance goes negative, and no balance moves".
3. **Commit the change yourself.** Nothing is committed.
