# 07: Security: authentication and account isolation

**What to build:** Tests proving every protected endpoint rejects a missing or invalid token, and that one account can neither read nor trade from another account's wallets and quotes.

**Blocked by:** 01

**Status:** done

- [x] Every protected endpoint returns 401 with no token and with an invalid token, as named parametrised cases.
- [x] Another account's wallet and quote return 404, and accepting another account's quote returns 404.
- [x] A wallet ID and a quote ID that exist for no account return 404, and accepting an unknown quote returns 404, so isolation is shown to be indistinguishable from absence.
- [x] A quote request naming another account's wallet, as source or target, is rejected with 400.
- [x] After each isolation case, the other account's balances are unchanged.
- [x] The best-practices-guardian review passes, and the work lands as one commit.

## Comments

### Technical PM record, 2026-11-29

The tests are written and proven, every guardian verdict is PASS, and all nine scores are 5. The ticket is done; the commit is the candidate's to make.

Two follow-ups at the end of this file closed the two scores that stood at 4. The first found that the 503s are the simulator's backend dropping out, not a request limit, and made each worker share one connection (Fast). The second, on the candidate's decision, names such an outage in the run summary (Reliable).

This record was written before the follow-ups. Where they changed a fact, the line says so.

A full run on the final tree ends `6 failed, 36 passed in 30.29s`, then `6 failed: known defects BUG-01, BUG-02, BUG-03, BUG-04, BUG-05, BUG-06. Unexpected failures: 0` (66.19 s before the follow-up). `tests/test_authentication.py` holds one test with 14 cases. `tests/test_account_isolation.py` holds two tests with six cases. All 20 pass.

The guardian reviewed the whole change once and returned CHANGES NEEDED with one blocking finding. It was fixed along with three nits, and a guardian check of the fix alone gave PASS. A third review, of the first follow-up's change, gave PASS with nothing blocking. A fourth, of the second follow-up's, found one blocking comment; it was fixed and a check of the fix gave PASS. Open nits are listed below for the candidate; none was looped.

The whole change is uncommitted.

#### Scorecard

| Criterion | Score | Evidence |
|---|---|---|
| Correctness | 5 | Full run on the final tree: `6 failed, 36 passed in 30.29s`, every failure a known defect in `BUGS.md`. The 20 new cases assert the codes three probes observed the same day: 401, 404 and 400. Run against a fake simulator with one defect at a time, each of 13 defects failed the cases meant to catch it and no others. |
| Code quality | 5 | Guardian PASS on the fix after CHANGES NEEDED on the whole change, PASS on the first follow-up's change, and PASS on the second's after one blocking comment was fixed. Its one remaining remark on the first is a nit on a docstring word, which it advised leaving without re-review (open nit 1). All five commit-time checks pass. Each new name sits in the home the layout table gives it. |
| Testing principles | 5 | Preconditions: the wallets are active and funded, and a pending quote exists before the call under test. Outcomes: the exact code, then each account's quotes and balances. Expected values: codes from the probes; the other account's rejection is compared with an earlier response, the unknown ID's; the pending quote as it was created. Each test has fresh accounts. What each test cannot catch is under Limits. |
| Approach | 5 | Each choice below has its reason. In code: one comment each on the invalid token, the two unknown IDs, the source of the seven operations, the cookie-free client and the session fixture's scope. |
| Clean | 5 | Three test bodies for 20 cases, in 175 lines. The fixtures for the two accounts share two private helpers. `rejection_of` replaces `pytest.raises(ApiError)` in the one test that used it, and `status >= 500` now appears once, as `ApiError.is_server_error`. |
| Fast | 5 | Rescored in the follow-up. Three back-to-back runs took 31.01, 30.13 and 30.42 s for 42 tests, against 54 to 66 s before. A run opens four connections, one per worker, against about 108. The tests wait on nothing but their calls, settlement and the expiry window; nothing sleeps on a timer but the settlement poll's pause. |
| Reliable | 5 | Rescored in the second follow-up. Four full runs on shared connections, three of them back to back, each ended `6 failed, 36 passed` with the same six known defects and `Unexpected failures: 0`. No retries anywhere. A run that meets a simulator outage now says so: the lost tests are counted as `Simulator unavailable`, not as unexpected, proven offline on the real security tests and on a matrix of scratch tests. Such a run is still incomplete; the suite names the lost tests and does not rerun them. |
| Easy to understand | 5 | Case IDs read as the action and the token state, such as `accept-quote-no-token`. The isolation body runs one call on an unknown ID and on the other account's, then asserts `other_account_rejection.body == unknown_rejection.body`. A leak would read `The call succeeded and returned Wallet(id=46, currency='ETH', ...); expected a rejection`. |
| AI-native | 5 | Scored on what one ticket can show. Three probes settled the facts before any test was written. The tests were red before the framework code existed. The qa-engineer ran the tests against a fake simulator with 12 injected defects and listed what each test would still pass on; one item on that list, a same-owner check, became a probe, a third case and a 13th defect. The qa-engineer also caught a comment in dispatch A's work that said the opposite of its point. The 503s were traced through the run's own Allure timings, without further load. In the follow-up the first reading of them, a request limit, was tested and dropped: the proxy was identified with two calls, a cap was built, run once and removed when the evidence went against it, and a prediction written down in advance was watched and reported as failed. |

#### Guardian verdict

One review of the whole change, sorted into blocking findings and nits and asked to name, for each test, the broken behaviour that would still pass it. Then one check of the fix alone. Both verdicts are quoted in part; the table lists every finding.

```text
VERDICT: CHANGES NEEDED

One wording breach blocks; no test logic needs to change. The three tests meet criteria 1 to 5, and the seven authentication cases match the snapshot's seven bearer-secured operations one to one (`/init` and `/health` are open).

None defeats a criterion. A 200 or 201 fails in `rejection_of` or `assert_quote_request_rejected`, a 403 fails the status assertion, and a rejection that still acts fails `assert_account_unchanged`.

Tooling
- clean: ruff format, ruff check, mypy, banned patterns and the flat-tests check all passed.
```

```text
VERDICT: PASS

Violations
- None. All four fixes hold against every section of CODING_STANDARDS.md and GLOSSARY.md.

Tooling
- clean. `pre-commit run --all-files`: ruff format, ruff check, mypy, banned patterns and the flat tests/ check all passed.
```

| Finding | Class | Outcome |
|---|---|---|
| 1. Three fixture docstrings in `tests/conftest.py` said "second account"; every other name says "other account" (One word per concept). | Blocking | Fixed as the guardian wrote it. |
| 2. `rejection_of` returned a 5xx as a rejection, while `_quote_unless_rejected` re-raises one. | Nit | Fixed: a server error propagates, and both helpers read `ApiError.is_server_error`. |
| 3. `echo` took `payload`; the module's word for a request body is `body`. | Nit | Fixed. |
| 4. `wallets_before` and `quotes_before` said "The fresh account's", which now fits both accounts. | Nit | Fixed: "of `api`'s account". |
| 5. `echo`'s docstring omits the `ApiError`, as `create_account`'s does. | Nit | Left, as the guardian advised (open nit 4). |
| 6. Each lambda case reads one or two of its arguments. | Nit | Left, as the guardian advised (open nit 2). |
| 7. `_SOURCE_CURRENCY`, `_TARGET_CURRENCY` and `_SOURCE_AMOUNT` now open four test files. | Nit | Left, as the guardian advised (open nit 3). |
| 8. Spec line 156 omits the 400 for a quote request naming another account's wallet. | Nit | Proposed below; the spec is the candidate's. |
| 9. Per test, the broken behaviour it would still pass on. | Limit | Recorded under Limits. The guardian judged that none defeats a criterion. |
| 10. Second check: `rejection_of`'s docstring says "4xx", and a 3xx would be returned too. | Nit | Open (nit 1); the guardian advised no re-review. |

#### Decisions

The tests

1. **Three probes settled the facts before and during the work**: two fresh accounts each time, 59 calls in all (Evidence).
2. **One authentication test, 14 named cases**: seven operations by two token states, from two stacked `parametrize` decorators. The seven are the operations the OpenAPI snapshot marks with bearer security.
3. **The invalid token is `"0" * 64`**, the shape of a real token and held by no account. A simulator that checked only the shape would reject `not-a-token` and accept this one. On the fake, the defect "any 64-hex token is accepted" fails exactly the seven `invalid-token` cases.
4. **Each authentication case is a valid request but for the token.** It names the account's real wallet and its pending quote. It asserts 401, the status only, because the two details differ (`Not authenticated`, `Unauthorized`) and carry no rule. Then the account's quotes must equal the pending quote alone, and its balances must be as before. That catches a 401 that still accepted or created a quote.
5. **The test builds the client without a valid token itself**, `api.with_token(token)` in Arrange, on the connection its account's client uses (changed in the follow-up from `TradingApi(settings, token)` in a `with` block). Spec line 128 holds: the API layer is still constructed without a token, once per worker.
6. **Isolation test one runs each call twice**: on IDs no account holds, then on the other account's wallet ID and quote UUID. It asserts the unknown one is 404, and that the other account's rejection has the same status and the same whole body. That is "indistinguishable from absence" with no error text copied into the test, and it covers criteria 2 and 3 in three cases: read a wallet, read a quote, accept a quote.
7. **The unknown IDs are fixed constants**: wallet `999_999_999` and quote `00000000-0000-4000-8000-000000000000`, each with its reason beside it. Nothing is generated at run time.
8. **Isolation test two has three cases**: the other account's wallet as source, as target, and as both. It asserts 400, the status only, as the ticket says. The third case came from the qa-engineer's list of what the test would still pass on: a simulator that only required both wallets to share an owner would pass the first two. A probe showed the real simulator returns 400, and on the fake that defect fails the third case alone.
9. **Both accounts are asserted unchanged after every isolation case.** The other account's quotes and balances are criterion 5. The acting account's quote list staying as it was also shows the other account's quote never appears in it.
10. **`rejection_of` replaces `pytest.raises(ApiError)`**, in the malformed-request test too, so a call that wrongly succeeds fails with what it returned and not `DID NOT RAISE`. This closes ticket 05's open nit 6.

The framework

11. **`rejection_of(call)` takes no expected statuses.** Each test asserts the status, and one test compares two rejections. It returns a 4xx and lets a 5xx propagate, as `assert_quote_request_rejected` has done since ticket 05, so a 503 from the proxy reads as an error and not as `assert 503 == 401`.
12. **`_quote_unless_rejected` was not widened**, though ticket 06's note expected it. `rejection_of` made that unnecessary, and the two older helpers keep their messages to the character.
13. **`echo(body)` returns the parsed response with no model.** Its only caller here sends it without a valid token and reads nothing. Ticket 08 adds the model when its test reads the fields.
14. **Three fixtures mirror the three for `api`**: `other_account_api`, `other_account_wallets_before` and `other_account_quotes_before`. Two private helpers hold what the pairs share. Since the follow-up both accounts' clients come from the session-scoped `unauthenticated_api`. The two quotes fixtures each call `list_quotes()` directly (the engineer's question): a wrapper around one call would add nothing.

Process

15. **One guardian review, then a check of the fix alone** (PASS). The agents ran no guardian reviews of their own.
16. **I made the small edits myself**: the unknown-wallet comment, the third isolation case, and the four fixes after the review. Each was checked by the commit-time checks, the fake simulator and an offline proof.
17. **The fake simulator is a scratch file, not part of the suite.** The spec says no test mocks the simulator; the fake only shows that the tests can fail.
18. **Nothing was changed for the 503s.** Since the follow-up each worker shares one connection; no pacing and no retry was added.
19. **No ADR and no `research-team` call.** Nothing here is hard to reverse.

#### Limits

What each test would still pass on, from the guardian's review and the qa-engineer's list. None has a state to poll for.

- **Authentication:**
  - A token that is invalid in another way and accepted: `not-a-token`, a real token with one character changed, a `Basic` scheme. The probe saw 401 for the first two on all seven operations.
  - A 401 whose body leaks data; only the status is asserted.
  - A protected operation added later with no token check; the seven cases are a hand copy of the snapshot's list.
  - An unauthenticated call that takes effect on some other account, or about 5 s later in balances alone.
- **Isolation, read and accept:**
  - A leak in a response header or in timing.
  - The other account's TRX or USDT wallet, or a quote of its that is no longer pending; the test uses its ETH wallet and a pending quote.
  - An acceptance that returns 404 and settles about 5 s later with the quote still listed as pending.
  - The other way: a correct simulator whose 404 body named the ID requested would fail the body comparison.
- **Isolation, quote request:**
  - A 400 whose sentence shows the wallet exists; only the status is asserted. The probe saw the sentence an unknown wallet gets, `Source wallet with ID #<id> not found.`
  - The same request by target amount. The probe saw 400 for it, with either wallet the other account's.
- **All three:** each test holds a pending quote and compares the account's quote list with it at the end, so a body that ran past the 20-second acceptance window would fail falsely. The slowest of their bodies in six runs took 4.19 s.

#### The simulator's 503s, and what a connection costs

Superseded. This is the first reading, kept as written: it took the 503s for a request limit at the proxy. The follow-up shows there is no such limit, and that sharing connections does not bring the 503s on.

What was seen:

- The qa-engineer ran the 23 new and changed tests five times back to back on four workers: `23 passed`, `16 passed, 7 errors`, `18 passed, 5 errors`, `23 passed`, `23 passed`.
- All 12 errors were at fixture setup: 8 on `GET /init`, 3 on `GET /api/wallet`, 1 on `GET /api/v1/quote`. Each body was an HTML page, `503 Service Temporarily Unavailable`, not the simulator's JSON.
- The errors fell in one stretch: the last tests of run 2 and the first of run 3. Inside it other calls were answered 200, which points to a request limit at the proxy and not an outage. Run 1 made 166 calls in 23 s, about 7 a second. Run 2 began at once and, by my estimate from its length, made about 135 calls in 14 s.
- The full run made 368 calls in 65 s, 5.6 a second, with no 503.
- A call on an open connection took a median 0.25 s. The first call on a new connection took a median 0.76 s. `/health` took about 0.57 s. No response header names a limit.

What follows:

- The limit's size is unknown. It lies above 5.6 calls a second sustained for a minute, and was reached after about 36 s at an estimated 7 to 10 a second.
- The suite opens about 110 connections a run, two for each account and one more for each authentication case. Sharing one connection per worker would save about 55 s of call time. By my estimate it would also raise the request rate by about a third, into the range where the 503s appeared. The two changes belong to one decision.
- A CI runner closer to the simulator will send calls faster than this machine did.

What was not done:

- No fix. A rate cap is a timed wait, a retry on 503 is a retry, and fewer workers changes a settled number.
- No further measurement. Finding the limit means sending calls until it trips. Five more runs with 75 s between them, to show the tests are stable when runs are spaced, were refused by the session's permission check as extra load on the shared simulator.

#### Evidence

Probe 1 (technical PM, two fresh accounts A and B, 43 calls, through the suite's API layer).

| Request | Result |
|---|---|
| Shape of a token | 64 lowercase hex characters, one segment |
| Each of the seven protected operations with no token, naming A's wallet and pending quote | 401 `{"detail":"Not authenticated"}` |
| The same seven with `not-a-token`, and with A's token changed by one character | 401 `{"detail":"Unauthorized"}` |
| `POST /echo` with A's token | 200, `auth_token_expiry_time` and `request_payload` |
| B reads A's ETH wallet; wallet `999999999`; wallet `0` | 404 `{"detail":"Not Found"}` each |
| B reads A's quote; an unknown quote UUID | 404, the same body |
| B accepts A's quote; an unknown quote UUID | 404, the same body |
| B requests 1 ETH → TRX with A's ETH wallet as source | 400 `Source wallet with ID #1597 not found.` |
| B requests it with A's TRX wallet as target | 400 `Destination wallet with ID #1598 not found.` |
| The same two with wallet `999999999` | 400, the same sentences with that ID |
| Afterwards | A's quote unchanged and `PENDING/PENDING`; B's quote list `[]`; no balance moved; wallet IDs 1597 to 1599 and 1600 to 1602 |

Probe 2 (7 calls): `"0" * 64` as the token returned 401 `Unauthorized` on `GET /api/wallet` and `POST /echo`. The quote a `POST` returned equalled the one in the account's quote list.

Probe 3 (9 calls), after the qa-engineer's list: B requesting 1 ETH → TRX with both wallets A's returned 400 `Destination wallet with ID #2117 not found.` A request by target amount with A's wallet as source, then as target, returned 400 with the matching sentence. Both quote lists stayed `[]`.

Red first (qa-engineer), with the tests written and no framework code changed:

- mypy: `Found 3 errors in 3 files`, each `Module "bvnk_api.assertions" has no attribute "rejection_of"`.
- One run of the two new files: `ImportError: cannot import name 'rejection_of' from 'bvnk_api.assertions'` at collection, `2 errors in 0.74s`. No request was made.

Green (engineer), one run of the two new files and the validation file: `3 failed, 28 passed in 21.77s`, then `3 failed: known defects BUG-04, BUG-05, BUG-06. Unexpected failures: 0`.

Five runs back to back (qa-engineer), the 23 new and changed tests, before the third isolation case and the fixes after the review:

| Run | Result | Slowest test body |
|---|---|---|
| 1 | `23 passed in 23.23s` | under 2.92 s |
| 2 | `16 passed, 7 errors in 14.47s` | under 2.42 s |
| 3 | `18 passed, 5 errors in 17.08s` | under 2.46 s |
| 4 | `23 passed in 29.15s` | under 3.73 s |
| 5 | `23 passed in 30.68s` | 4.19 s |

The fake simulator (qa-engineer; rerun by the technical PM on the final tree; no call to the real simulator). With no defect, all 20 cases pass on one worker and on four. With one defect:

| Defect | Cases that failed |
|---|---|
| Protected operations ignore the token | all 20 |
| Any 64-hex token is accepted | the 7 `invalid-token` cases |
| A missing or invalid token gets 403 | all 14 authentication cases |
| An unauthenticated accept or quote request returns 401 and takes effect | `accept-quote-*`, `request-quote-*` (4) |
| Another account's wallet is readable | isolation `read-wallet` |
| Another account's quote is readable | isolation `read-quote` |
| Another account's quote can be accepted | isolation `accept-quote` |
| Another account's 404 has a different body | the 3 cases of isolation test one |
| Another account's gets 403, an unknown one 404 | the same 3 |
| Accepting another account's quote returns 404 and accepts it | isolation `accept-quote` |
| A quote naming another account's wallet is created | the 3 cases of isolation test two |
| That request returns 400 and the quote is created | the same 3 |
| A quote is rejected only when its two wallets have different owners | `other-accounts-source-and-target-wallets` alone |

Failure lines from those runs: `The call succeeded and returned Wallet(id=46, currency='ETH', ...); expected an ApiError` (now ending `expected a rejection`); `assert 403 == 401`; a body difference printed as `- {"detail": "Not Found"}` and `+ {"detail": "Not Found: owned by another account"}`; `The account's quotes changed from [] to [{"uuid":"9ea9a6b0-...`.

Offline proof of `rejection_of` on the final tree (technical PM, scratch script): a call that returns a wallet, a list or `{}` raises `AssertionError: The call succeeded and returned Wallet(id=1601, currency='ETH', precision=8, balance=Decimal('3.7'), status=<WalletStatus.ACTIVE: 'ACTIVE'>); expected a rejection`. A raised 401 and 404 are returned. A raised 500 and 503 propagate as `ApiError`.

Final tree before the follow-up, live (technical PM); the follow-up's Evidence holds the runs on the final tree:

- `uv run pre-commit run --all-files`: all five checks pass.
- `uv run pytest`, once: `6 failed, 36 passed in 66.19s (0:01:06)`, then `6 failed: known defects BUG-01, BUG-02, BUG-03, BUG-04, BUG-05, BUG-06. Unexpected failures: 0`. No 503.
- Allure, that run: all 20 new cases `passed`, bodies 1.3 to 3.6 s, median 1.6 s. They made 153 of the run's 368 calls: 84 for authentication, 69 for isolation.
- Allure, `accept-quote-no-token`: `POST /api/v1/quote`; the rejected `PUT` with no `authorization` header and the response `401`, `Not authenticated`; `GET /api/v1/quote`; `GET /api/wallet`. In `accept-quote-invalid-token` the request shows `authorization: ***`.
- Allure, isolation `accept-quote`: the other account's `POST`; a `PUT` on the unknown UUID, 404 `Not Found`; a `PUT` on the other account's quote, 404 `Not Found`; then each account's quote list and wallet list.
- Allure, `other-accounts-source-and-target-wallets`: 400 `Destination wallet with ID #2156 not found.`, then the four reads.
- Pull request mode, collected without running: `36/42 tests collected (6 deselected)`.

Simulator use for the whole ticket: the three probes (59 calls), 18 calls to measure latency and read the token's alphabet, one run of three files by the engineer, the qa-engineer's five runs, and one full run. The fake's runs made none.

#### How the agents did the work

| Dispatch | Agent | Work | Result |
|---|---|---|---|
| — | technical PM | Probes 1 and 2; the decisions the two briefs carried | The tables above |
| A | qa-engineer | The two test files, red; the malformed test moved to `rejection_of` | Three mypy errors and an `ImportError`, all for `rejection_of` |
| B | engineer | `rejection_of`, `echo`, three fixtures and two helpers; the offline proof | `3 failed, 28 passed`; all checks pass; one question |
| C | qa-engineer | Readability; five runs; the fake simulator with 12 defects | Three edits; the 503s found; every defect caught; a list of what each test passes on |
| — | technical PM | Probe 3; the third isolation case; the unknown-wallet comment; a 13th defect on the fake | 400 in the probe; the new case alone fails the new defect |
| D | guardian | The whole change | CHANGES NEEDED: one blocking, seven nits, the limits |
| — | technical PM | The blocking fix and three nits; the offline proof; the fake rerun | All checks pass; 20 pass on the fake; 13 defects caught |
| E | guardian | The fix only | PASS; one nit |
| — | technical PM | The gate; the timings read from Allure | All checks pass; `6 failed, 36 passed in 66.19s` |

The engineer returned one question, the two quotes fixtures; decision 14 answers it. The qa-engineer's three edits in dispatch C: the invalid token's comment said a shape check "would still reject it", the opposite of its point, and now reads "so only a lookup of the token can reject it"; `send_request` became `send_protected_request` and `send_wallet_or_quote_request`; isolation test one's name gained `_and_changes_nothing`. The session's permission check refused one command of mine, the five spaced runs; nothing ran. Nothing was committed by any agent.

#### Open nits, for the candidate to accept or drop

1. **`rejection_of`'s docstring says "4xx"**; the code returns any `ApiError` that is not a 5xx (guardian's second check). Its wording: "Return the non-5xx ApiError the call raises; fail if it succeeds; a 5xx's ApiError propagates."
2. **Most lambda cases ignore some of their arguments** (guardian, qa-engineer): `list-wallets` reads one of four. A case table needs one signature.
3. **`_SOURCE_CURRENCY`, `_TARGET_CURRENCY` and `_SOURCE_AMOUNT` open four test files** (guardian). They are test data, kept beside the test.
4. **`echo`'s docstring does not name the `ApiError`** (guardian). `create_account`'s does not either; `_request`'s names it once.
5. **One invalid token form is tried.** A third token state, `not-a-token`, would add seven cases and about 42 calls a run (qa-engineer, guardian).
6. **The 401's body and the 400's sentence are not asserted** (qa-engineer, guardian). Asserting them copies the simulator's wording into the tests.
7. **The seven authentication cases are a hand copy of the snapshot's secured operations** (guardian). Ticket 08's contract test could fail when the two lists differ.
8. **Allure shows a lambda parameter as `<function <lambda> at 0x…>`** (qa-engineer). The case ID carries the meaning; the validation file has shown the same since ticket 05.
9. **Twenty more expected rejections show as `broken` steps in Allure.** Ticket 05's nit 3 is the same point; ticket 10 decides it.
10. **`config.py`'s comment says calls took a median 0.06 s and at most 0.21 s.** In this ticket's full run the median was 0.28 s and the maximum 2.7 s. The follow-up found why: the comment records the network of 27 November, and the round trip from this laptop has been about three times longer since. A wording that needs no figure: "A call returns in well under this; the bound only stops a hung call stalling the run."

The open nits of tickets 03 to 06 are untouched, except ticket 05's nit 6, which decision 10 closes.

#### Proposals for the spec and `CODING_STANDARDS.md`

Not made; both are the candidate's.

- **Spec, line 156:** add to the 400 clause "a quote request naming a wallet the account does not own". (guardian)
- **Spec, simulator facts:** a token is 64 lowercase hex characters; a missing token and an invalid one get 401 with different details; another account's wallet or quote gets the same 404 body as an unknown one. (The load balancer fact is now in the spec, added with the second follow-up.)
- **Standards, Tests:** "A rejection is a 4xx: a helper that returns or asserts one lets a 5xx's `ApiError` propagate." (guardian)
- **Standards, Tests:** "A parametrised callable has one signature; a case may ignore an argument another case reads." (guardian)
- **Standards, Tests:** "Test data may repeat across test files; knowledge of the API may not." (guardian)
- **Standards, Comments:** "An endpoint method's docstring leaves the `ApiError` to `_request`'s." (guardian)

#### Notes for later tickets

- Ticket 08: `echo(body)` returns the parsed JSON, with the fields `auth_token_expiry_time` (as `2026-11-30 20:44:07`) and `request_payload`; add a model when the smoke test reads them. `/health` took about 0.57 s a call. Open nit 7 fits the contract test.
- Ticket 10: no request limit was found up to 33 calls a second, so a faster CI runner is not a risk in itself. A CI run can still lose tests to an outage of the simulator's backend, and its summary line will say `Simulator unavailable`; decide whether a pull-request run that meets one is rerun by hand before that run becomes a required check. Decide open nits 8 and 9 before the report is published.
- Ticket 11: ten runs back to back take about five minutes, and on 29 November's evening two of five full runs met an outage; a run that meets one shows `Simulator unavailable` in its line, so decide beforehand how the ten are counted. The suite is 42 tests, about 385 calls and 31 s on four workers.
- Ticket 12: user stories 52 and 53 map to the three test names here. For the README: the suite's duration, the simulator's outages and the summary's third count, and why the invalid token is 64 zeros.
- Ticket 13: `/triage-ci` should class a failure ended by a 502, 503 or 504 as simulator unavailable, apart from known defects, new failures and flaky tests.

#### For the candidate

Superseded by the list at the end of this file, which carries forward what still applies.

### Follow-up: the 503s diagnosed, 2026-11-29

The 503s are not a request limit. The simulator's backend drops out for one to four seconds (the third time for at least six; corrected under the outage table) behind its AWS load balancer, which then answers 502 or 503 itself. It happened three times this evening, and no client change removes it: a run held to six calls a second was hit, and three back-to-back runs at 13 calls a second were not.

What changed in the code is the connection. Each worker now shares one, and a run takes 31 s where it took 54 to 66. Fast is now 5. Reliable stayed 4 here, on one decision for the candidate: how the suite treats an outage. The candidate decided, and the second follow-up below records what was built. The whole change is uncommitted.

#### The cause

| Hypothesis | Verdict | Evidence |
|---|---|---|
| nginx `limit_req`, a request-rate limit | Ruled out | No nginx is on the path. A ramp of 181 calls reached 33 calls a second and every answer was 200. A run held to 6 calls a second lost the backend; three runs at 13 a second did not. |
| nginx `limit_conn`, a connection limit | Ruled out | No nginx. The suite never has more than four calls in flight, and the ramp held eight. Outages 2 and 3 came with four connections open in all. |
| Backend unavailability | The cause | The 502 and 503 pages are the load balancer's own. AWS documents its 503 as "The target groups for the load balancer have no registered targets, or all of the registered targets are in an `unused` state" and its 502 as "The load balancer received a TCP RST from the target when attempting to establish a connection". Its page on these errors lists no request limit. |

The proxy was identified with two calls and no load:

- DNS gives three addresses in AWS's Ireland region with a 60-second lifetime, as an AWS load balancer does.
- A plain-HTTP request was answered by the load balancer itself: `Server: awselb/2.0`, and a `301` page in the same HTML as the 503, one `<center><h1>` line and no server footer.
- The simulator's own answers carry `server: uvicorn`, which nginx would replace with its own name.

The three outages:

| # | First 5xx | Lasted | Answers | Suite load when it struck |
|---|---|---|---|---|
| 1 | 20:54:43 | about 4 s, mixed with 200s | 12 × 503 | The qa-engineer's back-to-back runs of 23 tests, 37 s in |
| 2 | 21:56:14.8 | 1.3 s | 4 × 503 | The first full run on shared connections, 10.2 calls a second, 30.5 s in |
| 3 | 22:06:28.0 | at least 0.9 s; the run ended | 4 × 502 | A full run held to 6 calls a second, 56.4 s in |

The simulator kept its data through the first two: wallet IDs ran on from 1602 before the first to 2684 at the third.

Corrected in ticket 08: the third was a restart that wiped the simulator's data. `/health` dates the backend's start to 22:06:34, six seconds after that outage's first 502, so it lasted at least six seconds and not the "one to four" this record gives. A run saved at 22:56 saw wallet IDs 721 to 864, below the 2684 reached before the restart. The line above first read "kept its data through each one".

What stayed clean:

- **Under suite load:** the full runs at 21:19 (66 s at 5.6 calls a second) and 21:30 (54 s at 6.9); the ramp; the three final runs, 94 s at 13 calls a second with 217 calls in the busiest ten seconds.
- **Under no load:** 255 s of one unauthenticated call a second, in two watches. Every answer was 401.

What is not known:

- **Why the backend drops out.** Nothing visible from outside the simulator says.
- **Whether suite load makes an outage likelier.** All three came under suite load, 456 s of it this evening, and none in the 255 s of watching. Chance alone gives that split about one time in four, so it shows nothing either way. Request rate is not the lever: see outage 3 and the three final runs.
- **Whether outages follow a schedule.** The three times fit a cycle of 614 s: six periods, then one. I wrote the next down as 22:16:41 to 22:16:44, then watched from 22:16:10 to 22:17:15. Nothing happened. The fit was chance, or the cycle shows only under load.
- **How often it happens.** No saved output of tickets 01 to 06 holds a 5xx. This evening four of thirteen full or part runs met one of the three.

The other clue, latency, is the network and not the simulator. On 27 November a call on an open connection took 55 to 62 ms; since 28 November it has taken 135 to 285 ms. This evening the TCP handshake alone took 166 ms, and a 401, which costs the simulator no work, took a median 145 ms. `config.py`'s comment records the network of 27 November (open nit 10).

#### What changed

- **`src/bvnk_api/api.py`:** `TradingApi(settings)` opens the connection and holds no token. `with_token(token)` returns a client for that token, or for none, on the same connection, and the token travels with each call. The shared `httpx.Client` keeps no cookies.
- **`tests/conftest.py`:** a session-scoped `unauthenticated_api`, one per xdist worker. `api` and `other_account_api` are each a fresh account's client built from it.
- **`tests/test_authentication.py`:** the client without a valid token is `api.with_token(token)`.
- Per-test fresh accounts stay. There is no pacing, no retry, no new setting and no ADR.

A call cap was built and removed. After outage 2 I read the outages as an effect of rate: both had come about 30 s into the fastest load the suite had yet sent. The engineer built a cap of six calls a second, shared between workers by spacing each worker's calls. Offline, ten calls set 0.1 s apart arrived 0.099 to 0.106 s apart. Live, the capped run sent exactly 60 calls in its busiest ten seconds and lost the backend anyway (outage 3). The cap is gone from the tree. It would have been the suite's one timed wait, so without it no ADR is owed.

#### Scorecard, rescored

| Criterion | Score | Evidence |
|---|---|---|
| Fast | 5 | Runs 3 to 5 took 31.01, 30.13 and 30.42 s, against 54 to 66 s. A run opens four connections against about 108, and a call that opened one took a median 0.71 s against 0.25 s on an open one. Part of the gain is a quicker network this evening: the median call fell from 0.25 s to 0.15 s between 21:30 and 22:23. Nothing sleeps on a timer but the settlement poll's pause. |
| Reliable | 4 | Runs 3 to 5, back to back, each ended `6 failed, 36 passed` with the same six known defects and `Unexpected failures: 0`. The 60 bodies of the security tests took 0.54 to 1.23 s. No retries anywhere. The gap: runs 1 and 2 each lost four tests to an outage. The suite cannot prevent one, and its summary filed the lost tests under `Unexpected failures` with nothing to say the simulator dropped out. The second follow-up closed the gap and rescored this 5. |

The other seven stand at 5, with the changes the scorecard above notes.

#### What the five runs prove

They prove three things about the final tree: back-to-back runs give identical results; the suite's own load, 1,150 calls in 94 s, brings no 5xx; and sharing connections changed no verdict.

They cannot prove that the next run will miss an outage. Two of these five met one, as two of the qa-engineer's five did, where a single outage spanned two runs. The 2-in-5 rate has not moved, because the cause is not in the suite.

When an outage struck, the suite reported it truthfully. Each lost test failed on an `ApiError` naming the 502 or 503 and its page. BUG-03's test, hit by a 503 in run 1 and a 502 in run 2, was counted as unexpected both times and not under its bug ID, as ticket 05's rule intends. Since the second follow-up it would be counted as simulator unavailable.

#### Decisions

1. **Diagnose before fixing.** The proxy was identified first, with two calls that add no load. That removed two of the three hypotheses before any burst was sent.
2. **One ramp, not several.** It raised rate and concurrency together, to 33 calls a second on eight connections, and stopped at 181 calls.
3. **One connection per worker.** With a request limit ruled out, the objection the first record gave no longer held. It is the one change that takes Fast to 5.
4. **`with_token` over a constructor argument.** The token is per call and the connection per worker. `TradingApi.__init__` lost its `token` parameter, which nothing would call. `copy.copy` shares the one `httpx.Client`; a private constructor path would be more code for the same result.
5. **One shared `httpx.Client`, not a shared transport.** httpx ignores the proxy environment variables when handed a transport, and a reviewer behind a proxy must still be able to run the suite.
6. **The shared client keeps no cookies** (the qa-engineer's point). Accounts share the connection and nothing else. The simulator sets none today; the policy keeps the authentication tests about the token if it ever does.
7. **The cap was built on a wrong reading and removed when the evidence went against it.** Kept here so the reasoning can be checked.
8. **No retry was built.** Spec line 120 stands. The case against a narrow exception: a 502 can follow a call the simulator has already acted on, so a re-sent quote request or acceptance can act twice; the tests for BUG-01 to BUG-03 depend on the time between calls; and a retry hides a fault worth reporting.
9. **Five full runs in all, as authorised:** one on shared connections, one with the cap, three on the final tree. Each of the first two stopped the series at its first 5xx.
10. **Only the technical PM called the live simulator.** The agents worked offline: mypy for the red, a local server and the fake simulator for the green. So the qa-engineer's five flakiness runs were replaced by the authorised runs.
11. **One guardian review**, PASS with nothing blocking. Its first nit was applied and not re-reviewed.
12. **No `research-team` call.** AWS's own page on load balancer errors settled what a 502 and a 503 mean.

#### Evidence

Probes (technical PM). Each stops at its first 5xx and stays under 200 calls; 438 calls in all.

| Probe | Calls | What it sent | Result |
|---|---|---|---|
| DNS lookup | 0 | | `54.77.134.69`, `63.32.202.245`, `34.243.183.87`; lifetime 60 s; no IPv6 address |
| `GET /health` over HTTPS | 1 | curl, with timings | `HTTP/2 200`, `server: uvicorn`. TCP handshake 166 ms, TLS 163 ms more, the answer 542 ms after that |
| `GET /health` over plain HTTP | 1 | | `301`, `Server: awselb/2.0`, body `<center><h1>301 Moved Permanently</h1></center>` with no footer |
| Ramp, 21:46:41 | 181 | One `/init`, then `GET /api/wallet`: 10 on one connection, 60 on four, 110 on eight | 4.2, 11.4 and 33.1 calls a second. All 200. Median 197, 251 and 198 ms, so the backend did not slow. `/init` set no cookie |
| Watch of the predicted time | 65 | One unauthenticated `GET /api/wallet` a second, 22:16:10 to 22:17:15 | All 401 |
| Idle watch | 190 | The same, 22:19:33 to 22:22:44 | All 401; median 145 ms |

Full runs (technical PM), `uv run pytest` each time:

| Run | Tree | Started | Result | Calls |
|---|---|---|---|---|
| 1 | Shared connections | 21:55:43 | `9 failed, 33 passed in 34.54s`; `Unexpected failures: 4` | 344 in 33.7 s. Four 503s from 21:56:14.8, each on a settlement or expiry poll |
| 2 | Shared connections and the cap | 22:05:30 | `7 failed, 33 passed, 2 errors in 58.33s`; `Unexpected failures: 4` | 319 in 57.5 s. Four 502s from 22:06:28.0: a quote request, a poll and two fixture calls |
| 3 | Final | 22:22:54 | `6 failed, 36 passed in 31.01s`; `Unexpected failures: 0` | 386 in 30.2 s |
| 4 | Final | 22:23:25 | `6 failed, 36 passed in 30.13s`; `Unexpected failures: 0` | 380 in 29.3 s |
| 5 | Final | 22:23:56 | `6 failed, 36 passed in 30.42s`; `Unexpected failures: 0` | 384 in 29.6 s |

Runs 3 to 5 each end `6 failed: known defects BUG-01, BUG-02, BUG-03, BUG-04, BUG-05, BUG-06. Unexpected failures: 0`. In them `GET /init` took a median 140 to 151 ms, the same as any other call; before the change it took 707 ms against 250 ms.

Red first (qa-engineer), with the test changed and no framework code: `tests/test_authentication.py:60: error: "TradingApi" has no attribute "with_token"  [attr-defined]`, `Found 1 error in 1 file`. No request was made.

Offline proof of the shared connection (engineer; rerun by the technical PM on the final tree), against a local HTTP/1.1 server whose `/init` sets a cookie:

```text
new code: 6 requests on 1 TCP connection(s)
(a) one connection: True
(b) each request carries its own client's token: True
(c) no request carries a Cookie: True
(d) logged requests showing 'authorization: ***': 3; with a raw token: 0
old pattern, same accounts and calls: 5 TCP connections
control, httpx's default cookie jar: next request sends Cookie='session=leak'
```

The fake simulator (technical PM, final tree, four workers, no live call): with no defect all 20 cases pass. Each of the 13 defects fails the same cases as in the table above: 20, 7, 14, 4, 1, 1, 1, 3, 3, 1, 3, 3 and 1.

`uv run pre-commit run --all-files` on the final tree: all five checks pass.

Simulator use for the follow-up: 438 calls in probes and five full runs of 319 to 386 calls. The agents made none.

#### Guardian verdict

One review of the follow-up's change, sorted into blocking findings and nits, and asked whether sharing a connection gives any of the three security tests a way to pass while the behaviour is broken.

```text
VERDICT: PASS

No blocking findings. The answer to your question is no: none of the three tests can pass while authentication or account isolation is broken.

- The token travels per request (`headers=self._auth_headers`). The shared `httpx.Client` holds no default `Authorization`, and its jar stores nothing.
- Sharing only adds ways to fail. A simulator that authenticated by connection or cookie would now accept the tokenless call, and `rejection_of` fails; a fresh connection used to hide that.

Tooling
- Clean: `ruff format --check`, `ruff check`, `mypy`, banned patterns and the flat `tests/` check all passed.
```

| Finding | Class | Outcome |
|---|---|---|
| 1. The test's local `unauthenticated_api` reused the session fixture's name for a client that holds an invalid token in seven cases. | Nit | Fixed: `api_without_valid_token`. |
| 2. A `with` block on a `with_token` copy would close the worker's connection. | Nit | Left, as the guardian advised (open nit 11). |
| 3. This record's decisions 5 and 18 and its connection figures had gone stale. | Nit | Fixed above. |

#### How the agents did the work

| Dispatch | Agent | Work | Result |
|---|---|---|---|
| — | technical PM | The proxy identified; the ramp; latency history read from saved Allure results | No nginx; no limit up to 33 calls a second; the latency is the network |
| F | web-fetch | AWS's page on load balancer errors | The meanings of 502 and 503, quoted |
| G | qa-engineer | The authentication test moved to `api.with_token(token)`, red | One mypy error; the point about cookies |
| H | engineer | `with_token`, the cookie-free client, the session fixture; the offline proof | 20 pass on the fake; one connection where the old pattern opened five |
| — | technical PM | Run 1 | Outage 2 |
| I | engineer | The call cap; its offline proof | All checks pass; gaps of 0.099 to 0.106 s |
| — | technical PM | Run 2; the cap removed; the two watches | Outage 3; the prediction failed; no outage in 255 s |
| J | guardian | The follow-up's change | PASS; three nits |
| — | technical PM | The rename; the fake rerun; runs 3 to 5 | Three identical runs |

The agents returned no questions. The engineer noted that the class docstring still said "as one account"; it now reads "as one account, or with no token". Nothing was committed by any agent.

#### Open nits added

11. **A `with` block on a `with_token` copy would close the worker's connection** (guardian). No caller does it, and every later test on that worker would fail loudly. The guardian's fix is an ownership flag; its proposed rule is "Only the object that opened a shared resource closes it."
12. **The class docstring lost "and two quote variants"** to fit "or with no token" on one line.

Proposed rule for `CODING_STANDARDS.md`, Tests, not made: "A test local never reuses a fixture's name." (guardian)

#### For the candidate

The decision this section asked for is made: name it. The three options were to name an outage in the summary, to allow one narrow retry, or to accept the line as it was. The candidate chose the first ("Name it in summary"). The second follow-up records the build and carries forward the rest of this list.

### Follow-up 2: a simulator outage is named in the run summary, 2026-11-29

The candidate decided how the suite treats an outage: "Name it in summary". A test ended by a 502, 503 or 504 is now counted as `Simulator unavailable`, apart from known defects and unexpected failures. It still fails the run. Reliable is now 5, all nine scores are 5, and the ticket is done. The whole change is uncommitted.

#### The line

- **A run with no outage is unchanged.** Live, on this tree: `6 failed, 36 passed in 30.29s`, then `6 failed: known defects BUG-01, BUG-02, BUG-03, BUG-04, BUG-05, BUG-06. Unexpected failures: 0`, exit code 1.
- **A run that meets one names it.** Offline, the real security tests behind a fake load balancer that refused six requests with 503: `4 failed, 14 passed, 2 errors`, then `6 failed. Simulator unavailable: 6 (HTTP 503). Unexpected failures: 0`, exit code 1. Before the change the same run read `6 failed. Unexpected failures: 6`.
- **With known defects it reads** as run 1 of the first follow-up would now: `9 failed: known defects BUG-01, BUG-02, BUG-04, BUG-05, BUG-06. Simulator unavailable: 4 (HTTP 503). Unexpected failures: 0`.

An outage cannot be produced live on demand, so the new clause has been seen offline only.

#### What changed

- **`src/bvnk_api/api.py`:** `ApiError.is_simulator_unavailable`, true for 502, 503 and 504, beside `is_server_error`.
- **`src/bvnk_api/known_defects.py`:** a report of any phase that ended on such an `ApiError` gets a user property carrying the status. The summary counts those reports and lists the statuses seen.
- **`allurerc.yaml`:** a `Simulator unavailable` category between `Product defects` and `Test defects`.
- **`docs/spec/trading-api-test-suite/spec.md`:** the Run summary section, and one simulator fact: the AWS load balancer and its 502, 503 and 504.
- **`docs/adr/0002-red-main-with-pull-request-quarantine.md`:** one phrase, so its sentence on the summary stays true.

Outcomes and the exit code are untouched. No failure message is rewritten, and nothing is retried.

#### Scorecard, rescored

| Criterion | Score | Evidence |
|---|---|---|
| Reliable | 5 | Four full runs on shared connections, three of them back to back, each ended `6 failed, 36 passed` with the same six known defects and `Unexpected failures: 0`. No retries anywhere. A run that meets an outage now reports the same verdict on the product and names what the simulator did: offline, six refused requests gave `Simulator unavailable: 6 (HTTP 503). Unexpected failures: 0`. Such a run is still incomplete: the suite names the lost tests and does not rerun them. |

The other eight stand at 5. Code quality rests on the two guardian verdicts below.

#### Decisions

1. **Which statuses mean it is knowledge of the API, so it lives in `api.py`.** The plugin asks `ApiError.is_simulator_unavailable`; it does not read message text.
2. **The mark is a user property on the report**, the route the known-defect mark already takes across the xdist boundary. It carries the status, and it is set for setup, call and teardown alike.
3. **The clause sits before `Unexpected failures` and appears only when the count is above zero.** A clean run's line is unchanged, and `Unexpected failures` stays the last word on the suite's health. `Fixed defects` still follows it.
4. **The statuses seen are listed**, as `(HTTP 502, 503)`, so the reader knows which answer came back without opening an error.
5. **A `known_bug` test ended that way counts as simulator unavailable**, not as its defect and not as fixed: it gave no verdict.
6. **A marked test whose body passes and whose teardown then meets a 503 is still listed under `Fixed defects`** (the engineer's question). The body gave its verdict, the 503 is counted as well, and no fixture calls the API at teardown today.
7. **Counts are per report**, as the line's first number has always been. A test that fails its body and errors at teardown is two reports.
8. **504 is counted with 502 and 503.** AWS documents it as the load balancer's own answer when the backend does not respond in time. The simulator has not sent one.
9. **Allure matches on the message's start**, `bvnk_api.api.ApiError: <method> <path> returned 50x: `, with statuses `failed` and `broken`. One comment each in `allurerc.yaml` and `api.py` names the other.
10. **The proof is offline and outside the repo.** The spec rules out unit tests of the suite's own modules, as ticket 03 found, so the qa-engineer wrote two scratch proofs and ran them red first.
11. **One live run**, for the unchanged line. It ran before the guardian's fix, which touched comments, docstrings and documents only; the offline proofs and all five checks were rerun after it.
12. **The guardian's first four nits were fixed with the blocking one**, as it advised, and its check of the fix covered them.
13. **The glossary was not changed.** An entry is proposed below.

#### Limits

- **A defect whose symptom is a 502, 503 or 504** would be named simulator unavailable. It would still fail the run and still show in the line, with its count and status.
- **An outage that surfaces as a timeout or a broken connection**, not as an HTTP status, stays unexpected.
- **The new clause has not been seen live.**
- **The Allure report keeps one result per test.** A test that fails its body and then meets a 503 at teardown is filed by the body's failure, under test defects, while the summary counts both reports.

#### Evidence

Red first (qa-engineer), both proofs on the code before the change, failing on the summary line alone:

- Matrix: `6 failed, 3 passed, 2 errors`, then `8 failed: known defects BUG-04. Unexpected failures: 7. Fixed defects: BUG-06 (remove the known_bug marker)`.
- Fake load balancer: `4 failed, 14 passed, 2 errors`, then `6 failed. Unexpected failures: 6`.

Green (engineer; rerun by the technical PM after the guardian's fix). The matrix, ten scratch tests that call nothing and raise the real `ApiError` with the load balancer's page as its body, on `-n 4` and on `-n 0`: `6 failed, 3 passed, 2 errors`, exit code 1, then `8 failed: known defects BUG-04. Simulator unavailable: 4 (HTTP 502, 503, 504). Unexpected failures: 3. Fixed defects: BUG-06 (remove the known_bug marker)`.

| Scratch test | Counted as | Allure category |
|---|---|---|
| 503 in a fixture, at setup | Simulator unavailable | Simulator unavailable |
| 502 in the test body | Simulator unavailable | Simulator unavailable |
| 504 in a fixture's teardown, after a passing body | Simulator unavailable | Simulator unavailable |
| 503 in a `known_bug` test, through `assert_quote_request_rejected` | Simulator unavailable, not BUG-03 | Simulator unavailable |
| 500 in the test body | Unexpected | Test defects |
| `AssertionError`, unmarked | Unexpected | Test defects |
| `PreconditionError` | Unexpected | Test defects |
| `AssertionError`, marked BUG-04 | Known defect | Product defects |
| Pass, marked BUG-06 | Fixed defect | none |
| Plain pass | Not counted | none |

The categories come from a report rendered with the command in `CLAUDE.md` (technical PM), read from its `widgets/categories.json`: three roots, with the tests as listed.

Other offline runs:

- A collection error: `1 failed. Unexpected failures: 1`, as before.
- The fake load balancer, on `-n 4`: six requests refused, six tests failed or errored, two at setup and four in the body, and each refused request matched its test's error by method and path.
- A `known_bug` test whose fixture meets a 503 at setup: `1 failed. Simulator unavailable: 1 (HTTP 503). Unexpected failures: 0`.
- A `known_bug` test whose body passes and whose teardown meets a 503: `1 failed. Simulator unavailable: 1 (HTTP 503). Unexpected failures: 0. Fixed defects: BUG-02 (remove the known_bug marker)`.
- An unmarked test that fails its body and meets a 503 at teardown: `2 failed. Simulator unavailable: 1 (HTTP 503). Unexpected failures: 1`.
- The 20 security tests on the fake simulator with no defect: `20 passed`.

Live (technical PM), one `uv run pytest` at 22:43:49: `6 failed, 36 passed in 30.29s`, then `6 failed: known defects BUG-01, BUG-02, BUG-03, BUG-04, BUG-05, BUG-06. Unexpected failures: 0`, exit code 1, no 5xx.

`uv run pre-commit run --all-files` on the final tree: all five checks pass.

Simulator use for this follow-up: the one full run. The agents made no call.

#### Guardian verdict

One review of the change, with three questions: can a report be counted as simulator unavailable wrongly or missed, can one be counted twice, and does the spec say what the code does. Then one check of the fix.

```text
VERDICT: CHANGES NEEDED

One comment breaks a written rule; the fix is two lines. The counting is sound: no failure goes uncounted, is counted twice or lands under the wrong heading.

1. No, both ways. Only `_request` makes HTTP calls, and all three `except ApiError` sites re-raise a 5xx. For statuses 500 to 505 the property, the plugin and the Allure regex agree.
2. No. A failed report gets `known_defect` only for an `AssertionError` or `pytest.fail`, `simulator_unavailable` only for an `ApiError`; collection errors get neither; pytest copies the property list per report. The subtraction is exact, never negative.

Tooling
- clean (ruff, mypy, layout checks).
```

```text
VERDICT: PASS

Violations
- None in the lines in scope.

Tooling
- Clean: `ruff format --check`, `ruff check`, `mypy`, banned patterns and the flat `tests/` check all passed.
```

| Finding | Class | Outcome |
|---|---|---|
| 1. Two stacked comment lines on `_SIMULATOR_UNAVAILABLE_STATUSES` (A comment says why, in one line). | Blocking | Fixed as the guardian wrote it: one line there, and the half about the message moved to the comment in `ApiError.__init__`. |
| 2. The spec's new fact said "502 or 503" while the code counts 504. | Nit | Fixed: the fact gives AWS's reason for 504. |
| 3. ADR 0002 said the summary names every failure "as a known defect or an unexpected one". | Nit | Fixed: "as a known defect, simulator unavailable or unexpected". |
| 4. The plugin's docstring said "mark" for what the code calls a property. | Nit | Fixed. |
| 5. `_property_values`' docstring said "a collection has none". | Nit | Fixed: "a CollectReport has none". |
| 6. `failed_reports` also holds errored reports. | Nit | Left, as the guardian advised (open nit 13). |
| 7. The spec's "before the test could give a verdict" is untrue for a teardown. | Remark | Fixed: "while the test ran". |
| 8. The simulator's own 502 to 504 would count, and a transport error would not. | Limit | Recorded under Limits. |

#### How the agents did the work

| Dispatch | Agent | Work | Result |
|---|---|---|---|
| K | qa-engineer | The two offline proofs, red | Both fail on the summary line alone; a list of what they would still pass on |
| L | engineer | The property, the mark, the summary, the Allure category; three more combinations | Both proofs pass; categories as decided; one question |
| — | technical PM | The spec; the live run; the matrix's report rendered | The unchanged line, live |
| M | guardian | The change | CHANGES NEEDED: one blocking comment, five nits, two limits |
| — | technical PM | The blocking fix and four nits; proofs and checks rerun | All pass |
| N | guardian | The fix only | PASS |

The engineer's question, the teardown case, is decision 6. The qa-engineer's list named three combinations its matrix lacked; the engineer ran all three (Evidence). Nothing was committed by any agent.

#### Open nits added

13. **`failed_reports` in `_run_summary` also holds errored reports** (guardian). Its docstring says so; `failure_reports` would say it in the name.
14. **The glossary has no entry for the new term.** Proposed: "**Simulator unavailable**: The state in which the simulator's load balancer answers 502, 503 or 504 in the simulator's place; a test ended by one is counted under this name."

#### For the candidate

1. **Commit when ready.** Nothing is committed.
2. **Consider telling BVNK.** "The simulator's backend dropped out three times in 72 minutes on 29 November" is a finding in itself, and the recruiter can say whether it is known.
3. **Ticket 10:** decide whether a pull-request run that meets an outage is rerun by hand. Its line will say `Simulator unavailable`, and it will still be red.
4. **Open nit 5, a third token state**, is still a scope trade-off: seven more cases and about 42 more calls, about two seconds on shared connections.
5. **Be ready for seven questions.**
   - "Why status only for the 401 and the 400?" Decisions 4 and 8 of the first record.
   - "How do you know another account's wallet looks like a missing one?" Decision 6 of the first record.
   - "Would these tests catch a real hole?" The fake's table.
   - "Your run shows 502s. Is the suite flaky?" The cause, in the first follow-up.
   - "Why no retry?" Decision 8 of the first follow-up.
   - "Why did you remove the cap?" Outage 3.
   - "Could `Simulator unavailable` hide a real defect?" Limits, above.
