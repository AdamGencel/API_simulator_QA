# 09: Quote pricing: the 30-quote fee test and a target-amount trade

**What to build:** Two pricing tests. The first is quote-only: it proves the service fee is actually deducted on a low-value pair, where one quote's rounded price is too coarse to prove it, by applying the fee and price checks to 30 fresh 987 TRX → ETH quotes, none accepted. The second covers the API's other quoting mode: a trade created by naming the target amount, ETH for exactly 1000 TRX.

**Blocked by:** 02

**Status:** done

- [x] The 30-quote test creates 30 quotes of 987 TRX → ETH on a fresh account and accepts none.
- [x] For each quote it asserts the fee equals the source amount × 0.0001 and the output amount matches (source amount − fee) × price within the tolerance.
- [x] A failure lists every failing quote, not only the first. The loop lives in a named helper, keeping the test body linear.
- [x] Whether prices are rounded or truncated to 8 decimal places is confirmed, and whether the quote's other fee fields agree with its fee; both results are recorded for the README.
- [x] The target-amount behaviour is reproduced five times by hand first: the quoted source amount, fee and price for ETH → 1000 TRX.
- [x] The target-amount trade asserts that after settlement the target wallet gained exactly 1000 TRX and the source wallet lost exactly the quoted source amount; that the fee is the source amount × 0.0001 to the source currency's precision; and that the price is target units per source unit, as the glossary defines it. **Met by two tests:** the price assertion is the BUG-07 test, apart from the trade test (decision 4).
- [x] If the price check fails as discovery suggests, the inverted price becomes BUG-07 in the known-defect register, with its `known_bug` marker, steps to reproduce and impact.
- [x] The target-amount findings are recorded for the README's minor issues and known defects.
- [x] The best-practices-guardian review passes, and the work lands as one commit. **The guardian's last finding, one rename, is applied as it wrote it (Guardian verdict). The commit is the candidate's.**

## Comments

### From ticket 02 (technical PM, 2026-11-28)

Ticket 02 built the checks this ticket applies to 30 quotes:

- `assert_fee_and_price(quote, source_amount=..., target_precision=...)` is the fee check and the price check as one unit. It raises on the first failing check, so listing every failing quote needs a helper around it.
- The doubled-fee control does not require the price check on 987 TRX → ETH: the fee moves the output amount by 1.57 to 1.63 tolerances, so its test data sets `price_check_must_fail` to `False`. This test is what covers that pair.
- Six live 987 TRX → ETH quotes sat between 3% and 92% of the tolerance, on both sides of the expected amount.

### Technical PM record, 2026-11-30

The three tests are written and proven, the inverted price is filed as BUG-07, and all nine scores are 5. The guardian's second check ended CHANGES NEEDED on one rename, which is applied as the guardian wrote it; it said the rename needs no third check, and none was run. The whole change is uncommitted, this record included; the commit is the candidate's to make.

The one full run ends `7 failed, 47 passed in 34.95s`, then `7 failed: known defects BUG-01, BUG-02, BUG-03, BUG-04, BUG-05, BUG-06, BUG-07. Unexpected failures: 0`. `tests/test_quote_pricing.py` holds three tests: two pass, and the third fails as BUG-07.

#### Scorecard

| Criterion | Score | Evidence |
|---|---|---|
| Correctness | 5 | Full run: `7 failed, 47 passed in 34.95s`, every failure a known defect in `BUGS.md`, `Unexpected failures: 0`. The 30-quote test passed on 30 distinct quotes; the trade moved exactly 1000 TRX and 0.07957785 ETH; BUG-07 failed with the difference the register gives. |
| Code quality | 5 | Guardian: CHANGES NEEDED on the whole change, then CHANGES NEEDED on one rename with every earlier finding confirmed fixed. The rename is applied as written and all five commit-time checks pass. Each new name sits in the home the layout table gives it. |
| Testing principles | 5 | Preconditions: both wallets active and funded. Outcomes: fee and price on each of 30 quotes; exact balance changes in two wallets and none in the third; the quote matched against the request; the fee to the source currency's precision. Expected values are the brief's rate, the test's 987 and 1000, and the quote read before the wallets. What each test cannot catch is under Limits. |
| Approach | 5 | Each choice below has its reason. In code: one comment each on the count of 30 and the 1 ETH precondition, and one docstring on each new assertion. |
| Clean | 5 | The price rule, the fee rate and the half-unit rounding rule each exist once, as the guardian confirmed. Three test bodies and one helper in 110 lines. One open nit: two fee messages share their opening words. |
| Fast | 5 | The 30-quote test took 4.18 s for its 30 calls, the trade 6.02 s, which is the simulator's settlement, and the BUG-07 test 0.14 s. The suite took 34.95 s with 54 tests, against 36.54 s with 51. Nothing sleeps. |
| Reliable | 5 | Three live runs of the three tests gave the same result: the engineer's, the qa-engineer's and the full run. No retries. The control fails on correct behaviour about 3 times in 10^22. The candidate has deferred repeated runs to ticket 11. |
| Easy to understand | 5 | The names state the behaviour. The 30-quote body is three steps: request the quotes, check each, prove the checks can fail. A failure opens `3 of 30 quotes failed the fee and price checks:` and lists each one. |
| AI-native | 5 | Scored on what one ticket can show. Five hand reproductions came before any test, and the tests were red before the code existed. The qa-engineer asked what happens if prices stop varying; I answered with a control; the guardian then showed that my control could not see the fault the test is named for, and its fix made a fee that is not deducted fail the test with certainty. Each step has an offline replay on real quotes (Evidence). |

#### Guardian verdict

One review of the whole change, sorted into blocking findings and nits and asked to name, for each test, the broken behaviour that would still pass it. Then one check of the fixes alone. Both verdicts are quoted in part; the table lists every finding.

```text
VERDICT: CHANGES NEEDED

The new control cannot see the fault the 30-quote test is named for, and four doc lines say more than the raw files show. Tooling is clean. Nothing was committed.

Tooling
- clean: `ruff check`, `ruff format --check`, `mypy`.
```

```text
VERDICT: CHANGES NEEDED

One rename blocks, with no logic change. Every finding from the first review holds fixed, and every figure you listed matches the files. Ruff and mypy will catch a missed call site, so the rename needs no third check.

Tooling
- `ruff check`, `ruff format --check` and `mypy` are clean.
```

| Finding | Class | Outcome |
|---|---|---|
| 1. The control doubled the fee. With the fee not deducted, 5 of 30 real quotes still pass both checks, and the doubled copy fails on each, so prices frozen at such a price gave a green test with no fee deducted. | Blocking | Fixed as the guardian proposed: a copy with the fee removed, and a copy with it doubled, must each fail the price check on some quote. Replayed offline (Evidence). Confirmed fixed in the second check. |
| 2. The control's message named neither the wrong fee nor the spread of prices (Failures explain themselves). | Blocking | Fixed: it names the wrong fee, the count of quotes and the count of distinct prices. |
| 3. The target-amount tolerance was summed in `assertions.py` (Layout). | Blocking | Fixed: `target_amount_price_tolerance` in `money.py`. |
| 4. The spec said prices move "by up to 4%"; one run's consecutive quotes were 5.9% apart. | Blocking | Fixed: 6.4%, the largest move in the three sets of quotes. |
| 5. `BUGS.md` said "on every quote by target amount" and "in the API's two quoting modes"; one pair and one amount were seen. | Blocking | Fixed: "on ETH → TRX" and "on this quote". The title and the spec's row name ETH → 1000 TRX. |
| 6. The spec bullet kept "The test cannot fail on correct behaviour" beside the control's own chance of failing. | Blocking | Fixed: "The fee and price checks cannot fail on correct behaviour", and the control's chance has its own bullet. |
| 7. "In its 2 runs": one run was on disk. | Blocking | Fixed after the full run: three runs, the first two quoted from the agents' reports. |
| 8. `BUGS.md`: say what difference a BUG-07 failure shows. | Nit | Fixed as the guardian wrote it. |
| 9. The spec's "rounds the same way" claims more than one value shows. | Nit | Fixed: "is not truncated either". |
| 10. Two fee messages share their opening words. | Nit | Open (nit 1). |
| 11. Second check: `assert_missing_and_doubled_fees_are_caught`, "removed" and `_without_fee` were three words for one copy (One word per concept). | Blocking | Fixed as written: `assert_removed_and_doubled_fees_are_caught` and `_with_removed_fee`. Ruff and mypy pass, and no old name remains in `src/`, `tests/`, `BUGS.md` or the spec. No third check, on the guardian's advice. |
| 12. Second check: "24 of those 68 prices" are quotes; the chance assumes the price stays near 0.00008. | Nit | Fixed in the spec's wording. |
| 13. Second check: the control's message does not say how to read its price count. | Nit | Open (nit 2). |
| 14. Per test, the broken behaviour it would still pass on. | Limit | Recorded under Limits. After finding 1's fix the guardian judged that none defeats a test's purpose. |

#### Decisions

Discovery

1. **Five hand reproductions, each a whole trade on a fresh account**, sent one call at a time: 46 calls. Ten more calls settled rounding and the fee fields. Each sent the target amount as the string `"1000"`, as the suite sends amounts.
2. **BUG-07 is filed.** The ticket's condition is that the price check fails, and it failed in 5 of 5 reproductions with the same four values. Spec check 2 asks for five.

The tests

3. **One file, `tests/test_quote_pricing.py`, three tests**, as the spec's test list names the area.
4. **The target-amount criterion is split over two tests.** The known-defect plugin files every failed assertion in a marked test under its bug ID. One marked test holding the balances, the fee and the price would report a lost credit as BUG-07. So the trade test is unmarked and holds the balances and the fee, and the BUG-07 test holds the price assertion alone.
5. **The BUG-07 test stops at the quote**, as BUG-04 to BUG-06 do. The price is a property of the quote; the trade test covers settlement.
6. **The fee on a target-amount quote is checked to within half a unit of the source currency's precision.** That is how I read the ticket's "to the source currency's precision". The simulator's fee is 0.01% of the amount exchanged and differs from source amount × 0.0001 by 8e-10 ETH. Rounding both and comparing would flip whenever a rounding boundary fell between them.
7. **The expected fee is the brief's rate × the quote's own source amount.** The test's only input is the target amount, so the check relates two fields of one response; the wallet's debit then proves the source amount was the amount taken.
8. **The expected gain is the test's own 1000**, never the quote's output amount. The expected debit is the quoted source amount, read before the wallets it is compared with.
9. **The precondition asks for 1 ETH.** The source amount is unknown until quoted; 1000 TRX cost 0.07957785 ETH.
10. **The price check on a target-amount quote is the same relation as on any quote**, with the test's 1000 as the output amount and one more rounding in its tolerance: the price × half a unit of the source currency's precision, because the quoted source amount is rounded. Offline, the real quote with the price a valid fix would show, 12567.56756757, passes with that term and fails without it. So the test goes green on a valid fix.
11. **The 30-quote test lists every failed check of every failing quote**, after a first line that counts the failing quotes. The loop that requests the quotes is `_create_quotes`.
12. **The 30-quote test ends with a control**, on the qa-engineer's QUESTION: nothing showed whether the 30 prices varied, and a frozen price would cut the test to one quote's power. I chose a control over a count of distinct prices, because it measures the power itself and is the suite's own device. My first version doubled the fee; the guardian's finding 1 replaced it. The control changes one promise of the spec: see For the candidate, item 3.
13. **No request match on the 30 quotes.** The fee check compares with the test's 987, and the settlement test matches a 987 TRX → ETH quote against its request.
14. **The trade test's name stops at "the correct fee"**, to fit the line limit with no `noqa`. It still asserts that only its two wallets moved.

The framework

15. **`create_quote_between_wallets` takes either amount**, as `create_quote` does.
16. **Two public assertions match a quote against its request**, one per kind of amount, over one private body. One function with two optional amounts would pass a call that named neither.
17. **`_assert_price` is the one copy of the price rule.** Each caller passes its amounts and its tolerance, and the name of the amount for the message.
18. **`money.py` holds every rounding term**: `rounding_tolerance` is the half unit, `price_tolerance` is unchanged in meaning and result, and `target_amount_price_tolerance` adds the source amount's rounding.

Documents

19. **`BUGS.md` has the BUG-07 entry**, in the form of the other six.
20. **The spec is edited where BUG-07 or a finding made it wrong or silent**: the count of known defects in three places, the test list, the defect table, two money-rule bullets, three simulator facts and the minor issue on target-amount quotes. For the candidate, item 2 lists the one sentence of the candidate's that I reworded.

Process

21. **One guardian review and one check of the fixes**, as the candidate's limits set. The agents ran no guardian reviews of their own.
22. **I made the control, the guardian's fixes, the register entry and the spec edits myself.** Each code edit was checked by the commit-time checks and an offline replay on real quotes.
23. **One full run.** It met no outage. The rename of finding 11 came after it and changed no request and no assertion.
24. **No ADR and no `research-team` call.** Nothing here is hard to reverse.

#### Limits

What each test would still pass on, from the qa-engineer's list and the guardian's review.

- **All three:** nothing ties a quoted price to a market price. A price and an amount that are wrong together but agree with each other pass, as in the required trades.
- **30-quote test:**
  - A fee deducted at a rate slightly off the stated one. The stated fee is compared exactly; the deducted fee shows only through the price check, whose power against a small error is statistical. With half the fee in the expected amount, the check failed 1 of 8, 7 of 30 and 9 of 30 real quotes. A fee not deducted at all, or deducted twice, always fails the test.
  - Quotes for another pair or wallet whose fee is 0.0987 and whose output amount fits its price.
  - A wallet precision reported wrongly would loosen the tolerance.
  - The other way: if prices stopped varying, the control would fail at the price of 24 of the 68 real quotes, on a simulator that deducts the fee correctly. That failure says one price cannot tell a wrong fee from rounding.
- **Target-amount trade test:**
  - A quoted source amount that is wrong for 1000 TRX, or a fee stated but not taken. The debit is compared with the quote's own figure, and while BUG-07 stands no passing check ties that figure to the target amount. The BUG-07 test's relation is the one that would.
  - A fee within 0.063% of the expected fee, which is half a unit of ETH's precision on this amount.
  - The other way: a target amount whose source amount is over 0.5 ETH would fail the fee check, because the simulator's fee base differs from the brief's by one part in 10,000.
- **BUG-07 test:**
  - It files every breach of 1000 = (source amount − service fee) × price as BUG-07. After a fix of the inversion, a fee not taken or a wrong source amount would keep it red under BUG-07's name. The register says what difference BUG-07 shows, +999.99999367 TRX, so another figure reads as another fault. It never goes green while the relation is broken.

#### Evidence

Hand reproductions (technical PM, 00:54 to 00:56 UTC, five fresh accounts, 46 calls). All five were identical apart from the settlement time:

| Step | Result |
|---|---|
| `POST /api/v1/quote`, ETH → TRX, `"amountOut": "1000"` | 201, `PENDING/PENDING`; `amountIn` `0.07957785`; `amountOut` `1000.000000`; `price`, `netPrice` and `grossPrice` `0.00007957`; `fee` and `fees.value.service` `0.000007956989247311827956989247313`; a 20 s acceptance window |
| `PUT /api/v1/quote/accept/<uuid>` | 200, `ACCEPTED/PROCESSING` |
| `GET /api/v1/quote/<uuid>`, about once a second | `PAYMENT_OUT_PROCESSED/SUCCESS` first seen after 6.0, 5.9, 7.1, 6.5 and 6.4 s; only `acceptanceDate`, `amountDue`, `lastUpdated` and the two statuses changed |
| `GET /api/wallet` | ETH −0.07957785, TRX +1000.000000, USDT unchanged |

What the figures say: the fee is 0.01% of 0.0795698924… ETH, the amount exchanged, and is unrounded. The source amount is the two added and rounded, 0.0795778494… shown as `0.07957785`. The price is the amount exchanged for one TRX, 0.0000795698… shown as `0.00007957`: ETH per TRX.

Rounding and fee fields (technical PM, 10 calls for 8 quotes of 987 TRX → ETH, none accepted; then the 30 quotes of the qa-engineer's run and the 30 of the full run, read from their saved responses):

| Quotes | Price shown above the price the output amount implies | Fit rounding or truncation | Fit truncation only | Worst use of the tolerance | Distinct prices |
|---|---|---|---|---|---|
| 8, probe | 4 | 4 | 0 | 82.0% | 7 |
| 30, qa-engineer's run | 12 | 18 | 0 | 95.5% | 22 |
| 30, full run | 18 | 12 | 0 | 98.6% | 23 |

- Prices are rounded, not truncated: 34 of 68 quotes cannot be truncation and none must be. Whether the output amount is rounded or truncated cannot be told from outside; the differences fall on both sides of the expected amount.
- On all 68, `fee` is `0.0987`, `fees.value.service` repeats it, `fees.percentage.service` is `0.01`, and `processingFee` and both `processing` entries are `0`. `amountInNet`, `amountInGross` and `amountDue` equal the source amount, and `netPrice` and `grossPrice` equal the price.

Red first (qa-engineer), with the test file written and no framework code changed:

- pytest: `ImportError: cannot import name 'assert_fee_and_price_of_every_quote' from 'bvnk_api.assertions'`, `1 error in 0.73s`. No request was made.
- mypy: six errors, four for the assertions not yet built and two reading `Unexpected keyword argument "target_amount" for "create_quote_between_wallets"`.

Green (engineer), one live run of the file: `1 failed, 2 passed in 8.28s`, then `1 failed: known defects BUG-07. Unexpected failures: 0`.

One run for flakiness (qa-engineer): `1 failed, 2 passed in 7.33s`, the same summary line, no 5xx.

Offline proofs on real quotes (engineer, then technical PM on the final code; no call to the simulator):

| Proof | Result |
|---|---|
| Every-quote check on 8 real quotes | Passes |
| The same with three quotes altered | Fails: `3 of 8 quotes failed the fee and price checks:` and four lines, two of them for the quote that failed both checks |
| Target-amount price check on the real quote | Fails, with the message below |
| The same with the price 12567.56756757 | Passes: a difference of 0.0000068 TRX against a tolerance of 0.0000633; without the source-rounding term the tolerance is 0.0000005 and it fails |
| Target-amount fee check on the five real quotes | Passes |
| The same with the fee doubled | Fails: `service fee is 0.0000159…, expected 0.000007957785 for the source amount 0.07957785: a difference of +0.00000795…, beyond the tolerance of 0.000000005` |
| Request match on the real quote, asked for 999 | Fails: `does not match the request: output amount is 1000.000000, expected 999` |

The control, replayed on the 68 real quotes (technical PM, on the final code):

| Case | Result |
|---|---|
| The real quotes, as three sets of 8, 30 and 30 | The test's two assertions pass on each set |
| Fee not deducted, prices as they varied | The checks fail 7 of 8, 25 of 30 and 25 of 30 quotes |
| Fee not deducted, each quote's price repeated 30 times | Red for all 68: the checks fail for 57, and the control for the other 11 |
| Fee deducted twice, each quote's price repeated 30 times | Red for all 68: the checks fail for 55, and the control for the other 13 |
| Correct fee, each quote's price repeated 30 times | Passes for 44; the control fails for 24 |
| Fee-removed copy and fee-doubled copy on the real quotes | The price check fails 55 and 57 of 68 |
| No quotes at all | The control fails |

The control's message: `With each service fee removed, the price check still passed on all 30 quotes (distinct prices: 1) and can no longer catch a wrong fee`.

Final tree, live (technical PM):

- `uv run pre-commit run --all-files`: all five checks pass, before the full run and again after the rename.
- `uv run pytest`, once, at 01:30:41 UTC: `7 failed, 47 passed in 34.95s`, then `7 failed: known defects BUG-01, BUG-02, BUG-03, BUG-04, BUG-05, BUG-06, BUG-07. Unexpected failures: 0`, exit code 1. No 5xx.
- Allure, that run: 54 tests and 327 calls in test bodies. The 30-quote test passed in 4.18 s with 30 calls; the trade test passed in 6.02 s with 14; the BUG-07 test failed in 0.14 s with 1.
- The BUG-07 failure: `AssertionError: BUG-07: Quote 3d7db35f-6a5b-49ea-aca9-d165e6f581a1 target amount is 1000, expected 0.000006331376386865591397849462365 = (0.07957785 - 0.000007956989247311827956989247313) x 0.00007957: a difference of +999.9999936686236131344086022, beyond the tolerance of 0.00000050039828710`.
- Pull request mode, collected without running or writing reports: `47/54 tests collected (7 deselected)`.

Simulator use for the whole ticket: 56 probe calls, two runs of the new file at about 50 calls each, and one full run. The guardian's reviews and the offline proofs made none.

#### How the agents did the work

| Dispatch | Agent | Work | Result |
|---|---|---|---|
| — | technical PM | The probes; the decisions the briefs carried | The tables above |
| A | qa-engineer | The test file, red | One `ImportError` and six mypy errors, all for names not yet built |
| — | technical PM | Shortened the trade test's name | No `noqa` |
| B | engineer | One API keyword, two tolerance functions, four assertions; four offline proofs | `1 failed, 2 passed`; all checks pass; four points for me |
| C | qa-engineer | One run; readability; what each test would still pass on | Two edits; the list; one QUESTION |
| — | technical PM | The control; the BUG-07 entry; the spec edits | Offline replay; all checks pass |
| D | guardian | The whole change | CHANGES NEEDED: seven blocking, three nits, the limits |
| — | technical PM | The fixes; the full run | `7 failed, 47 passed in 34.95s` |
| E | guardian | The fixes only | CHANGES NEEDED: one rename, three nits; all else confirmed |
| — | technical PM | The rename; two wordings | All checks pass; the replay passes |

The qa-engineer's two edits in dispatch C: the comment on the count of 30 now says a half-rate fee failed 5 of 30 quotes, which the spec measured, and that 99.6% follows from it; and the trade test names its wallets `source_before` and `target_before`, as the settlement test does. The qa-engineer's QUESTION is decision 12. The engineer raised four points: the message's name for the amount (decision 17), the BUG-07 message's wording (nit 3), the name `rounding_tolerance`, and the output-rounding term kept in the target-amount tolerance (nit 4). Nothing was committed by any agent.

#### Open nits, for the candidate to accept or drop

1. **`_assert_service_fee` and `assert_service_fee_to_source_precision` share their message's opening words** (guardian). One helper taking a tolerance would hold it, and would change the exact check's message.
2. **The control's message does not say how to read its price count** (guardian): with more than one distinct price, the likely cause is a fee not deducted as stated.
3. **The BUG-07 message reads "target amount is 1000, expected 0.0000063…"**, as if the target amount were wrong (qa-engineer, engineer). The qa-engineer's wording: "(source amount − fee) × price buys X, not the requested target amount 1000". It would change the shared price message, or need a second one.
4. **The target-amount tolerance keeps the output-rounding term**, half a unit of TRX's precision, though the target amount is the test's exact input (engineer). It adds 0.0000005 TRX to a tolerance of 0.0000633.
5. **`docs/discovery/README.md` says "the six known defects" and ADR 0001 says "Six tests"**. Both are records of their day and are left as written.
6. **The spec's Problem Statement still says discovery "found six defects that lose or create money".** That is true: BUG-07 moves no money wrongly.

The open nits of tickets 03 to 08 are untouched.

#### Proposals

Not made; each is the candidate's.

- **Standards, Tests (guardian):** "A control breaks the check the way the named fault would."
- **Standards, Tests:** "A known-defect test holds one assertion, the defect's: the plugin files every failed assertion in a marked test under its bug ID."
- **`.claude/agents/technical-pm.md`, Gate:** "A control or a tolerance the PM writes is replayed offline against the fault it guards, before the guardian sees it." My first control was replayed against a doubled fee, not against the fee not deducted.

#### Notes for later tickets

- Ticket 10: the suite is 54 tests; pull request mode collects 47.
- Ticket 11: 54 tests in 34.95 s on four workers. The 30-quote test adds 30 calls from one worker in about 4 s. Its worst quote used 98.6% of the tolerance; arithmetic keeps a quote under 100% while the simulator rounds the price and the output amount, and a truncated output amount could pass it by 0.1% on rare quotes. Watch that test across the ten runs.
- Ticket 12: seven known defects. User story 46 maps to the trade test and the BUG-07 test, and story 51 to the 30-quote test. For the minor issues, from the spec's README-only list: a target-amount quote's price does not move, its fee is 0.01% of the amount exchanged and is unrounded, and its price is BUG-07. For the statistical limit: a fee not deducted, or deducted twice, always fails the 30-quote test; a rate slightly off is caught by chance, and half the rate failed 1 of 8, 7 of 30 and 9 of 30 quotes here against the spec's 5 of 30.
- Ticket 13: a BUG-07 failure opens `BUG-07: Quote <uuid> target amount is 1000, expected`, and a failure of the 30-quote test opens `<n> of 30 quotes failed the fee and price checks:` or `With each service fee`.
- Ticket 14: a target-amount quote is `api.create_quote_between_wallets(source, target, target_amount=...)`, matched with `assert_quote_matches_target_amount_request`.

#### For the candidate

1. **Commit when ready.** Nothing is committed.
2. **Read the spec edits.** One sentence of yours is reworded: "The test cannot fail on correct behaviour; its power…" now reads "The fee and price checks cannot fail on correct behaviour; their power…", because the control can. "Six" became seven known defects in the Solution, user story 6 and the run summary's example. Everything else is added lines marked "ticket 09".
3. **Decide whether the control stays.** With it, a fee not deducted fails the test whatever the prices. Its cost is that the test would fail on a correct simulator whose price stopped varying at any of 24 of the 68 prices seen. Removing it is one call in the test and one function.
4. **The guardian's last literal verdict is CHANGES NEEDED**, for the rename now applied. Ask for a third check if you want a PASS on record.
5. **Consider telling BVNK about BUG-07.** `price` means opposite things in the two quoting modes on ETH → TRX.
6. **Be ready for five questions.**
   - "This test always passes. How do you know it can fail?" The control and its replay on 68 real quotes.
   - "Why 30 quotes?" The spec's Money rules, and the half-rate counts in the note for ticket 12.
   - "Why is the price check not in the trade test?" Decision 4.
   - "Is the inverted price really a defect?" The BUG-07 entry: the same field, the same pair, two meanings.
   - "Would your BUG-07 test go green on a fix?" Decision 10 and its offline proof.
