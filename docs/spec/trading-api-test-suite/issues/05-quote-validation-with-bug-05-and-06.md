# 05: Quote validation, with BUG-05 and BUG-06

**What to build:** Tests proving invalid quote requests are rejected with the exact codes the simulator returns, plus the two remaining invalid-input defects: a same-currency quote that credits money with no debit (BUG-05), and a source amount below the currency's precision that credits the target with nothing debited (BUG-06).

**Blocked by:** 03

**Status:** done

- [x] Each case asserts its exact observed code and that no quote was created: a zero source amount (400); both or neither of the source and target amounts (400); a currency that does not match its wallet, on either side (400); a malformed body (422); a malformed wallet ID or quote ID (422).
- [x] The cases are named parametrised cases where they share one flow.
- [x] BUG-05 and BUG-06 each reproduce in five out of five manual attempts before their tests are written.
- [x] Each defect test asserts the quote request is rejected with 400 or 422 and no quote is created, carries its `known_bug` marker, and fails against today's simulator.
- [x] The known-defect register lists BUG-05 and BUG-06.
- [x] The best-practices-guardian review passes, and the work lands as one commit.

## Comments

### From ticket 01 (technical PM, 2026-11-27)

Seen while proving the API layer sends invalid values through: a source amount of zero returns 400 with the detail `One of 'amountIn' or 'amountOut' must be specified but not both.` The simulator treats zero as absent. `create_quote` takes only a source amount so far; the target amount and the malformed-ID cases need its signature widened here.

### Technical PM record, 2026-11-29

The ticket passes: every applicable score is 5, and the guardian's verdict is PASS with nothing blocking. A run now ends `6 failed, 12 passed`, then `6 failed: known defects BUG-01, BUG-02, BUG-03, BUG-04, BUG-05, BUG-06. Unexpected failures: 0`, the line the spec gives as its example. `tests/test_quote_validation.py` holds two parametrised tests and twelve cases: nine pass on the exact code the simulator returns, and three fail on a 201 under their bug IDs.

The guardian reviewed the whole change once and found nothing blocking. Four of its nine nits were fixed then. At the candidate's request, nit 2 was fixed afterwards and a guardian check of that fix alone gave PASS; the rest are listed below for the candidate.

The whole change is uncommitted. The last criterion's "lands as one commit" is the candidate's step; its box is ticked so that this file is true once the change lands.

#### Scorecard

| Criterion | Score | Evidence |
|---|---|---|
| Correctness | 5 | Full run on the final tree: `6 failed, 12 passed in 30.51s`. Every failure is a known defect in `BUGS.md`. BUG-05 and BUG-06 reproduced 5 of 5 before their tests were written. The nine other cases pass on the codes a 25-call probe observed the same day. |
| Code quality | 5 | Guardian PASS, nothing blocking, and PASS again on the later 5xx fix. All five commit-time checks pass. The new code sits in the homes the layout table names: one method and two signatures in `api.py`, the cases beside their test. |
| Testing principles | 5 | Precondition: the case's two wallets are active and hold the valid amount, so only the named fault is invalid. Outcome: the exact code, then the account's quotes and every wallet balance as they were. Expected values: the codes from the probe and the spec, the before-state from earlier reads. Each case has a fresh account. |
| Approach | 5 | Each choice below has its reason. The ones a reader meets in code carry it there: the docstring on the valid request, the comments over `_REJECTION_STATUSES`, the sub-precision amount and `get_wallet`, and the docstring on `create_quote_with_body`. |
| Clean | 5 | Two test bodies for twelve cases, in 134 lines. Their shared check is one helper. `create_quote` delegates to `create_quote_with_body`, so the path and the parsing exist once, and one line formats both amounts. |
| Fast | 5 | A validation case's body took 0.28 to 2.92 s across seven saved runs: four calls and no waiting. The file alone runs in 10.7 to 13.4 s. The full suite took 30.5 and 38.7 s, set by settlement and by each test's setup, account creation and one wallet read, which took 0.85 to 5.4 s. |
| Reliable | 5 | Seven saved runs of the twelve cases, five of the file and two of the suite: the same nine pass, the same three fail, the same summary line. No case waits, accepts or settles, so none depends on timing. No retries. |
| Easy to understand | 5 | Each case is one line of data naming the one thing it breaks, such as `_QuoteRequest(source_amount=Decimal("0")), (400,), id="zero-source-amount"`. A defect reads `BUG-06: The quote request created quote <uuid> with source amount 0.00000000 ETH and output amount 0.000013 TRX; expected a rejection with 400 or 422`. |
| AI-native | 5 | Scored on what one ticket can show. The cases were settled from a probe, not from the ticket's wording. The qa-engineer found that the simulator prices ETH in ETH at other than 1. The engineer flagged a failure line that read `0E-8`. The guardian checked the register against the raw reproduction data and found two sentences that claimed more than the data showed. Each fix has its proof below. |

#### Guardian verdict

One review of the whole change, sorted into blocking findings and nits as the candidate asked. The verdict is quoted with its paths shortened and without its nits, which the table lists.

```text
VERDICT: PASS

No blocking findings. All 12 cases pass or fail for the intended reason: the recorded runs (qa-check-05/run1.txt) show each 400 and 422 with the matching detail, and the three known-defect cases fail on a 201. Every BUG-05 and BUG-06 figure matches repro_output.jsonl.

Blocking
- None.

Tooling
- Clean: `pre-commit run --all-files` passed all five checks (ruff format, ruff check, mypy, banned patterns, flat tests).
```

| Nit | Outcome |
|---|---|
| 1. `TradingApi`'s docstring still said "one method per endpoint". | Fixed: "a method per endpoint and a raw quote request". |
| 2. `create_quote_with_body`'s docstring said it was for requests `create_quote` cannot build, yet `create_quote` calls it. | Fixed: "Request a quote with `body` sent as given, so a test can send a malformed one." |
| 3. Narrow the method to `create_quote_with_empty_body()`, so no test can pass field names. | Open (nit 4 below). Decision 13 stands. |
| 4. `_REJECTION_STATUSES` does not say it is the set no one has observed, beside five `(400,)`. | Open (nit 5). The comment over it says so. |
| 5. Both tests ended with the same four "nothing changed" lines. | Fixed after the review: one helper in the test file, `_assert_account_unchanged`, proven on a stub (Evidence). The guardian proposed a `quotes_before` fixture and a helper in `assertions.py`; that waits for a third caller (nit 8). |
| 6. `pytest.raises` is a second form of the rejection check. | Open (nit 6), by decision 9. |
| 7. A simulator that answered every quote request with 400 or 422 would pass all three known-defect cases and print "Fixed defects". | Open (nit 1): a scope trade-off for the candidate. |
| 8. `assert_quote_request_rejected` turns a 5xx into a failed assertion, so a server error on a known-defect case is filed under its bug ID. Predates this ticket. | Fixed at the candidate's request (nit 2): a 5xx re-raises its `ApiError`. A guardian check of the fix gave PASS. |
| 9. Two register sentences: BUG-06's output amount formula was equally true without the fee, and BUG-05's holds only to 8 decimal places in one attempt. | Fixed: both now say so. |

The fixes were verified by the commit-time checks, an offline proof and a full run, not by a second review.

#### Decisions

The cases

1. **A probe settled what each case means.** Before any test was written I sent one request per candidate case on one fresh account, 25 calls (Evidence). The ticket's five kinds of case became twelve named cases.
2. **Two flows, so two parametrised tests.** `test_invalid_quote_request_is_rejected_without_creating_a_quote` covers a quote request that is well formed and wrong. `test_malformed_request_is_rejected_with_422_and_changes_nothing` covers a request the simulator cannot parse.
3. **Each invalid request differs from a valid one in one respect.** The test data is a frozen dataclass whose defaults are a valid request, 1 ETH → TRX between the account's own wallets. A case names only what it breaks. The three required trades prove the valid request is quoted, so a rejection is the fault's doing.
4. **The three known defects are rows of the same table.** BUG-04's standalone test became the case `negative-source-amount`; BUG-05 and BUG-06 are `same-source-and-target-currency` and `source-amount-below-the-currency-precision`. The marker sits on the `pytest.param`. The register's test IDs follow.
5. **Exact codes where the simulator rejects, 400 or 422 where it does not.** The five rejected cases assert `(400,)`. The three defects assert `(400, 422)`, as the spec says, because the simulator has never rejected them.
6. **The status code only, not the error's `detail`.** The ticket and the spec define the contract as the code. The 400 details are sentences, and three cases share one. Decision 3 fixes the reason for each rejection.
7. **A mismatched currency swaps in the USDT wallet.** Discovery used the TRX wallet on both sides, which adds a second fault. The request still names ETH and TRX.
8. **A malformed ID is one in a path.** The spec's sentence pairs "422 for a malformed ID" with "404 for an unknown wallet or quote", and ticket 07 covers those 404s on the same endpoints. So the cases are `GET /api/wallet/<id>`, and a quote ID on read and on accept. A malformed wallet ID inside a quote request also returns 422 (probe), but is not a case: it needs wallet IDs typed `int | str` on `create_quote`.
9. **The malformed test uses `pytest.raises(ApiError)`.** A 2xx for a malformed ID has never been seen, and pytest's message suffices. `assert_quote_request_rejected` names the quote a request created, which only a quote request can do.
10. **BUG-06's amount is a literal, `0.000000001`, with its reason beside it.** ETH has 8 decimal places.
11. **"Nothing changed" is the account's quote list and every wallet balance, read before and after.** `GET /api/v1/quote` returned `[]` after the probe's 21 rejected requests.

The API layer

12. **`create_quote` takes either amount, both or neither.** `source_amount` and `target_amount` default to `None`, and an amount that is `None` is left out of the body. Only omission was verified live; `null` was not tried.
13. **`create_quote_with_body` is the one exception to "one method per endpoint".** A malformed body is the one invalid input typed parameters cannot express. `create_quote` builds its body and calls it, so the path, the POST and the parsing stay in one place. Tests pass only `{}`, so no field name leaks into a test.
14. **`get_wallet` takes `int | str`**, with the reason in a comment, so a test can send a malformed wallet ID as it already can a malformed quote ID.
15. **The rejection message prints amounts in fixed-point text.** A zero source amount read `0E-8`; it now reads `0.00000000`.

The register

16. **The reproductions sent the body the suite sends**, amounts as strings. Ticket 04's sent numbers, and its entries had to explain the difference.
17. **Claims stop at what was seen.** BUG-05's source amount is "absent from the final balance", not "never debited". Each cause is marked "Inferred, not confirmed", and each entry lists what was not checked.
18. **The ETH-in-ETH price is recorded inside BUG-05, not as a defect of its own.** A same-currency quote should not exist, so its price has no correct value.

Process

19. **One guardian review, then a check of the later 5xx fix alone** (PASS). The review found nothing blocking. I fixed the three nits that made a sentence false and the one both the qa-engineer and the guardian raised, the repeated check.
20. **No control request.** A valid request sent first in each case would close nit 1. It costs eight requests a run and the ticket does not ask for it, so it goes to the candidate.
21. **The agents ran no guardian reviews of their own**, by the candidate's direction for this ticket.
22. **No ADR and no `research-team` call.** Nothing here is hard to reverse, and the probe answered the one unclear question.

#### Evidence

The probe (technical PM, one fresh account, 25 calls). Every body was the valid request with the one change named.

| Request | Status | Detail |
|---|---|---|
| Source amount `"0"`; both amounts; neither amount | 400 | `One of 'amountIn' or 'amountOut' must be specified but not both.` |
| `from` ETH with the USDT wallet as `fromWallet` | 400 | `Request to trade ETH for TRX but source wallet has currency USDT.` |
| `to` TRX with the USDT wallet as `toWallet` | 400 | `Request to trade ETH for TRX but destination wallet has currency USDT.` |
| `from` USDT with the ETH wallet; `to` USDT with the TRX wallet | 400 | The same two sentences, naming the other currencies |
| `{}`; no `reference`; no `fromWallet` | 422 | `missing` |
| `fromWallet` or `toWallet` of `"abc"` | 422 | `int_parsing` |
| `fromWallet` of 0 or -1; `toWallet` of 0 | 422 | `greater_than` 0 |
| `amountIn` of `"abc"`; a body that is not JSON | 422 | `decimal_parsing`; `json_invalid` |
| `GET /api/wallet/abc` | 422 | `int_parsing` on `wallet_id` |
| `GET /api/wallet/0` | 404 | `Not Found` |
| `GET /api/v1/quote/not-a-uuid`; `PUT /api/v1/quote/accept/not-a-uuid` | 422 | `uuid_parsing` |

Afterwards `GET /api/v1/quote` returned `[]` and no balance had moved.

Ten reproductions on fresh accounts, one after another (qa-engineer, 139 calls). Every request returned 201 in `PENDING/PENDING` and was then listed, every accept returned 200 in `ACCEPTED/PROCESSING`, and every trade reached `PAYMENT_OUT_PROCESSED/SUCCESS`. USDT never moved.

BUG-05, 1 ETH → ETH with the ETH wallet on both sides. Correct: rejected.

| Attempt | Source amount | Service fee | Price | Output amount | Settled after | ETH change | TRX change |
|---|---|---|---|---|---|---|---|
| 1 | 1.00000000 | 0.0001 | 1.00000000 | 0.99990000 | 5.3 s | +0.99990000 | 0 |
| 2 | 1.00000000 | 0.0001 | 1.00000000 | 0.99990000 | 5.1 s | +0.99990000 | 0 |
| 3 | 1.00000000 | 0.0001 | 1.00000000 | 0.99990000 | 5.2 s | +0.99990000 | 0 |
| 4 | 1.00000000 | 0.0001 | 1.00000000 | 0.99990000 | 5.1 s | +0.99990000 | 0 |
| 5 | 1.00000000 | 0.0001 | 1.02777778 | 1.02767500 | 5.2 s | +1.02767500 | 0 |

BUG-06, 0.000000001 ETH → TRX. Correct: rejected.

| Attempt | Source amount | Service fee | Price | Output amount | Settled after | ETH change | TRX change |
|---|---|---|---|---|---|---|---|
| 1 | 0E-8 | 1E-13 | 12675.67567568 | 0.000013 | 5.1 s | 0 | +0.000013 |
| 2 | 0E-8 | 1E-13 | 12783.78378378 | 0.000013 | 5.2 s | 0 | +0.000013 |
| 3 | 0E-8 | 1E-13 | 12351.35135135 | 0.000012 | 5.3 s | 0 | +0.000012 |
| 4 | 0E-8 | 1E-13 | 12756.75675676 | 0.000013 | 5.2 s | 0 | +0.000013 |
| 5 | 0E-8 | 1E-13 | 12405.40540541 | 0.000012 | 5.0 s | 0 | +0.000012 |

Red first (qa-engineer), with the tests written and no framework code changed:

- mypy: `Unexpected keyword argument "target_amount" for "create_quote"` and `Argument "source_amount" ... has incompatible type "Decimal | None"; expected "Decimal"`.
- One run: `9 failed, 3 passed in 10.87s`, then `9 failed. Unexpected failures: 9`. The eight invalid-request cases failed with `TypeError: TradingApi.create_quote() got an unexpected keyword argument 'target_amount'`, and `empty-quote-request-body` with `AttributeError: 'TradingApi' object has no attribute 'create_quote_with_body'`.
- The three malformed-ID cases passed at once. The layer already sends any ID it is given, and mypy does not check a lambda's untyped parameter (nit 7).

Green (engineer), one run of the file: `3 failed, 9 passed in 10.91s`, then `3 failed: known defects BUG-04, BUG-05, BUG-06. Unexpected failures: 0`. The request bodies in that run's Allure attachments: both amounts as `"amountIn": "1", "amountOut": "1000"`; neither amount key present; `"amountIn": "0.000000001"`; and `{}`.

Five runs of the file, one after another (qa-engineer): each ended `3 failed, 9 passed`, in 10.66 to 13.37 s, with the same summary line. One run of the file makes 66 calls: six per passing case, two of them in the fixtures, and four per known-defect case, which stops at the request.

Final tree, live (technical PM):

- `uv run pre-commit run --all-files`: all five checks pass.
- `uv run pytest`: `6 failed, 12 passed in 30.51s`, then `6 failed: known defects BUG-01, BUG-02, BUG-03, BUG-04, BUG-05, BUG-06. Unexpected failures: 0`. A run before the last test edit, the shared helper, gave the same result in 38.69 s.
- The three new failure lines of the final run:
  - `AssertionError: BUG-04: The quote request created quote f128dec1-1bc3-4db5-92a8-c629ca1865d3 with source amount -1.00000000 ETH and output amount -13137.575000 TRX; expected a rejection with 400 or 422`
  - `AssertionError: BUG-05: The quote request created quote 1cd1d762-54b9-43c3-9ca1-974d07af1067 with source amount 1.00000000 ETH and output amount 0.97287568 ETH; expected a rejection with 400 or 422`
  - `AssertionError: BUG-06: The quote request created quote fcc3327f-ff48-4a9d-991d-b255d1802209 with source amount 0.00000000 ETH and output amount 0.000013 TRX; expected a rejection with 400 or 422`
- Allure: each of the three has status `failed` and its `known_bug` label. A passing case's body shows `GET /api/v1/quote`, the rejected request, `GET /api/v1/quote`, `GET /api/wallet`. The report rendered from the earlier full run has one category, "Product defects", holding all six known defects.
- Pull request mode, collected without running: `12/18 tests collected (6 deselected)`.

The known-defect cases across the seven saved runs. BUG-05's output amount was 0.99990000 ETH five times, 1.02692432 once and 0.97287568 once. BUG-06's was 0.000013 TRX five times and 0.000012 twice, with a zero source amount every time. BUG-04's ranged from -12077.739474 to -13137.575000 TRX.

Offline proofs, scratch scripts outside the repo (technical PM):

- The rejection message on hand-built quotes: `0E-8` prints as `0.00000000`, `-1.00000000` as itself, and `1E-7` as `0.0000001`.
- `_assert_account_unchanged` on a stub API: it passes when nothing changed, fails when a quote appeared, and fails with `Wallets moved: ETH wallet 1: balance went from 3.7 to 4.7` when a balance moved.

Simulator use for the whole ticket: the probe (25 calls), the ten reproductions (139 calls), seven runs of the file (one red, one by the engineer, five by the qa-engineer) and two full runs.

#### How the agents did the work

| Dispatch | Agent | Work | Result |
|---|---|---|---|
| — | technical PM | The probe; decisions 1 to 14 | The table above |
| A | qa-engineer | Ten reproductions; the two register entries; the two tests, red | 5 of 5 for each defect; `9 failed, 3 passed` |
| B | engineer | The three changes to `api.py` | `3 failed, 9 passed`, all three as known defects; all checks pass |
| — | technical PM | Fixed-point amounts in the rejection message; two BUG-05 sentences cut back to what was seen | Offline proof |
| C | qa-engineer | Readability, then five runs | One comment reworded; identical five times |
| D | guardian | The whole change | PASS; nothing blocking; nine nits |
| — | technical PM | Nits 1, 2, 5 and 9; the test-run lines in the register; the gate | All checks pass; two full runs |
| — | main session | Open nit 2, at the candidate's request: a 5xx re-raises its `ApiError` in `assert_quote_request_rejected` | Offline: a 500 in a marked test counted as unexpected, a 404 and a 201 as the defect; the file's twelve cases unchanged live (`3 failed, 9 passed`) |
| E | guardian | The 5xx fix only | PASS |

No agent returned a question. The qa-engineer changed the comment over `_REJECTION_STATUSES` because "accepts" already means accepting a quote in this suite. The engineer left `_request`'s body type alone and copied the mapping instead, because `json.dumps` rejects a mapping that is not a dict. One of my own commands began with `cd`; the hook blocked it and nothing ran. Nothing was committed by any agent.

#### Open nits, for the candidate to accept or drop

1. **A simulator that rejected every quote request with 400 or 422 would report BUG-04, BUG-05 and BUG-06 as fixed** (guardian). The three required trades would fail in the same run. A control closes it: each case first sends the valid request and treats a rejection as a missed precondition. It costs eight requests a run and about twelve lines.
2. **Fixed: a 5xx on a known-defect case was filed under its bug ID** (guardian; from ticket 03). At the candidate's request, `assert_quote_request_rejected` now re-raises a 5xx's `ApiError`, so a server error stays unexpected.
3. **An expected rejection shows as a `broken` step inside a passing test in Allure** (qa-engineer), because `_request` raises inside its step. Raising after the step closes would show an answered call as passed, whatever its status. Tickets 06 and 07 add many more such steps.
4. **`create_quote_with_empty_body()` would be narrower than `create_quote_with_body(body)`** (guardian): no test could pass field names. It needs a third, private method to keep the path in one place.
5. **`_REJECTION_STATUSES` could be named for what it is**, such as `_UNOBSERVED_REJECTION_STATUSES` (guardian). `tests/test_trade_concurrency.py` has a constant of the same name with other codes.
6. **The malformed test checks its rejection with `pytest.raises`, the invalid-request test with a helper** (guardian). A 2xx for a malformed request would read only `DID NOT RAISE`.
7. **mypy does not check the lambdas in `pytest.param`**, so a wrong argument type there shows only at run time (qa-engineer).
8. **`quotes_before = api.list_quotes()` opens both tests.** A fixture beside `wallets_before` would remove it, and `_assert_account_unchanged` belongs in `assertions.py` once another file needs it (guardian).
9. **`malformed-wallet-ID` mixes cases inside a case ID** (qa-engineer). It matches "wallet ID" in the suite's messages.

The open nits of tickets 03 and 04 are untouched.

#### Rules proposed for `CODING_STANDARDS.md`

Not added, by the candidate's direction for this ticket.

- **Comments:** "A change updates every comment and docstring it makes false." (guardian)
- **Tests:** "A known-defect test fails under its bug ID only on the defect's symptom; a server error stays unexpected." (guardian)
- **Tests:** "A negative case differs from a valid request in one respect, and its test data shows only that respect."
- **Tests:** "A reproduction sends the request its test sends."

#### Notes for later tickets

- Ticket 06: `create_quote` takes `source_amount` or `target_amount`, each optional. `assert_quote_request_rejected(request, statuses=(412,))` fits the funds boundary. `_assert_account_unchanged` is local to the validation file; a second file that needs it should move it to `assertions.py`.
- Ticket 07: in the probe `GET /api/wallet/0` returned 404, while a wallet ID of 0 or below inside a quote request returned 422, not 400. `get_wallet` takes a string.
- Ticket 09: a target-amount quote is `create_quote(..., target_amount=...)`; the source amount is then left out of the body.
- Ticket 10: decide open nit 3 before the report is published. Eighteen tests take 30 to 39 s on four workers; each test's setup, account creation and one wallet read, takes 0.85 to 5.4 s.
- Ticket 11: in one full run the 987 TRX → ETH trade's body took 11.2 s, although its settled state was seen 6.4 s after acceptance; the calls around it were slow.
- Ticket 12: the summary line now matches the spec's example. Minor issues for the README: zero, both and neither amounts share one error sentence; a 1 ETH → ETH quote showed an output amount of 0.97287568 to 1.02767500 ETH, so the simulator does not price ETH in ETH at 1; a wallet ID of 0 is malformed in a body and unknown in a path.

#### For the candidate

1. **Decision 13 adds one exception to the spec's "one method per endpoint".** If you keep it, a clause in the spec's API layer paragraph could say so. Open nit 4 is the narrower alternative.
2. **Decision 8 reads "a malformed wallet ID" as one in a path.** If you meant one inside a quote request, the probe shows 422 for it too, and one more case would need a wider type on `create_quote`.
3. **Open nit 1 is a scope trade-off.** I recommend the control request: it also proves, inside each test, that the fault and nothing else caused the rejection. It was left out to keep the change to what the ticket asks for.
4. **Be ready to defend decision 6.** The cases assert the code, not the message. Decision 3 is the answer to "how do you know it was rejected for that reason".
5. **Commit the change yourself.** Nothing is committed.
