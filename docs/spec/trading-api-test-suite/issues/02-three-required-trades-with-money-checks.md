# 02: The three required trades with all four money checks

**What to build:** All three trades the brief requires (1 ETH → TRX, 420 TRX → USDT, 987 TRX → ETH) run as one parametrised flow. Each trade checks its preconditions, checks the quote against the request, and after settlement proves the service fee, the balance changes, the price and that no other wallet moved.

**Blocked by:** 01

**Status:** done

- [x] The money rules live in one place: the 0.01% service fee rate from the brief, the expected fee, the expected output amount, and the price tolerance (source amount × 0.5e-8 plus half a unit of the target currency's precision).
- [x] Named assertions state the values compared in their failure messages.
- [x] Before trading, each test asserts both wallets exist, are active, and the source wallet holds enough; a miss is reported as a failed precondition, never as a defect.
- [x] Before acceptance, each quote is checked against the request: currencies, wallets, source amount, pending state, and an acceptance window of 20 seconds.
- [x] After settlement, each trade asserts: fee equals source amount × 0.0001 exactly; source and target balances changed by exactly the quoted amounts; output amount matches (source amount − fee) × price within the tolerance; no other wallet changed.
- [x] After the money checks pass, each trade runs the doubled-fee control: on a copy of the live quote with its fee doubled, the fee check must fail, and the price check too where the trade's test data says so; if a required check passes, the test fails saying the checks can no longer catch a wrong fee.
- [x] The three trades are named parametrised cases (for example `1-ETH-to-TRX`) in one test, and all three pass against the live simulator.
- [x] The best-practices-guardian review passes, and the work lands as one commit.

## Comments

### From ticket 01 (technical PM, 2026-11-27)

Ticket 01 left the trade test further along than this ticket assumes:

- `tests/test_trade_settlement.py` holds one parametrised test with the case `1-ETH-to-TRX`. The other two trades are two more `pytest.param` lines.
- It already asserts the accepted state, both balance changes (`assert_balance_changed`) and that no other wallet moved (`assert_other_wallets_unchanged`). The standards require the last of any test that moves balances, so it came forward from this ticket.
- Still to build here: the preconditions, the quote-against-request checks including the `PENDING/PENDING` state, the fee and price checks, and the doubled-fee control. `Quote` holds only `uuid`, `output_amount` and the two statuses; add the fields these checks read.

### Technical PM record, 2026-11-28

The ticket passes: every applicable score is 5, and the guardian's verdict is PASS with no blocking finding. `test_accepted_trade_settles_at_the_correct_fee_and_price_moving_only_its_two_wallets` runs the three required trades as the cases `1-ETH-to-TRX`, `420-TRX-to-USDT` and `987-TRX-to-ETH`; all three pass against the live simulator in under 10 seconds.

Two fresh technical PM reviews followed this record. The first held Code quality and Testing principles at 4, because the control read the tolerance it guards; the candidate chose a per-trade flag, and the second review confirmed the flag closes the gap. Both are recorded under Guardian verdict and How the agents did the work.

One decision was reversed on the way. I first let the doubled-fee control pass when the fee and price checks failed as a unit. The guardian showed that the exact fee check then always fails first, so a price check that did nothing would pass the whole test. The control now makes each check fail on its own, the price check on the trades whose test data says one quote can prove the fee (decision 8).

#### Scorecard

| Criterion | Score | Evidence |
|---|---|---|
| Correctness | 5 | All three required trades pass, and each proves the fee exactly, both balance changes exactly, the output amount within the tolerance, and that no other wallet moved. No failures. |
| Code quality | 5 | Guardian PASS on all five reviews, none with a blocking finding. The money rules have one home, `money.py`; every file sits where the layout table puts it. Open nits are listed below for the candidate, as agreed. |
| Testing principles | 5 | Preconditions are asserted first and report as broken, never failed. The quote is checked against the request before acceptance. The fee's expected value comes from the brief's rate and the test's own source amount; balances from the test's input and the quote returned at creation. The price has no source but the quote, so the price check proves the output amount follows from the quoted price and the fee (decision 3). Negative cases belong to tickets 05 to 07. |
| Approach | 5 | Each choice below carries its reason; the rate and the tolerance carry theirs in `money.py`, the control's limit its own in the test data. |
| Clean | 5 | The fee and price checks exist once and are called by the test and the control. The precondition prefix and the two rounding terms each have one definition. No dead code; the one check that cannot fire today is required by this ticket (nit 2). |
| Fast | 5 | No new API call: preconditions read the wallets the fixture already fetched, and the quote check reads the creation response. Three trades run in parallel in 9.6 s; a test body takes 6.4 to 6.9 s, of which settlement is 5.1 to 5.7 s. |
| Reliable | 5 | Five runs, 15 trades: same outcome and state path every time. The control is arithmetic on one quote and cannot vary. The final run's 987 TRX → ETH quote is one where a stricter control would have failed (Evidence). No retries. |
| Easy to understand | 5 | The test body is 33 lines in three blocks and reads as steps. Every failure message states the values compared; exact messages are below. |
| AI-native | 5 | Scored on what one ticket can show: every artefact has evidence that it worked, and the review changed the design. The guardian found the control's gap, I reversed my own decision, and the fix is proven on 15 recorded live quotes. A fresh review then found the control still read the tolerance it guards; with the per-trade flag, a tolerance widened 10^7 times now fails the control on both high-value pairs, shown offline by the engineer and again by a second fresh review. |

#### Guardian verdict

Five reviews of the whole change. Per the candidate's direction, each sorted findings into blocking and nits, and the reviewing stopped once nothing blocking remained.

| Review | Verdict | Blocking | Nits and outcome |
|---|---|---|---|
| 1 | PASS | None | Seven. Nit 1, "the doubled-fee control never runs the price check", I treated as a real gap and fixed (decision 8). Fixed in the same pass: wallets looked up by currency twice; the precondition prefix written three times; two docstrings; the constant names in `money.py`. Kept: the wallet status check that cannot fire today. |
| 2 | PASS | None | Three. Fixed: `_active_wallet` lacked `__tracebackhide__`. Left for the candidate: the control reads the tolerance it guards (nit 1 below); the spec's sentence on the control wants one more clause (For the candidate, 1). |
| 3 | PASS | None | Eight, in the first fresh technical PM review. That review scored Code quality and Testing principles 4: the control read the tolerance it guards. The candidate chose the per-trade flag (decisions 8 and 11). |
| 4 | PASS | None | Five, on the per-trade flag (engineer). None fixed: wording in the test comment and this record. |
| 5 | PASS | None | In the second fresh technical PM review, on the final tree. Nits only. |

Review 2's verdict, given before the per-trade flag; the limit it names is now closed (decision 11). Quoted without its hand check of the arithmetic and its nits:

```text
VERDICT: PASS

Every fix does what it says, and nothing blocks. The control's arithmetic is right: it cannot fail on a quote that passed `assert_fee_and_price` with the same arguments, and it now fails on both high-value pairs when `_assert_price` breaks. One limit remains (nit 1): it cannot see a tolerance widened inside `money.py`.

Blocking
- None.

Tooling
- Clean: `ruff check`, `ruff format --check`, `mypy` (18 files). Suite not run.
```

The qa-engineer's own readability review found nothing blocking and eight nits, four of them also raised by the guardian.

#### Decisions

Money rules

1. **`money.py` holds the rules and nothing else**: the fee rate (0.01%, from the brief), the expected fee, the expected output amount and the price tolerance. The rate is private; nothing outside the module reads it.
2. **The fee check's expected value is the brief's rate times the test's own source amount**, compared exactly. It reads nothing from the quote but the fee under test.
3. **The price check uses the quote's own fee**, which the fee check proves first, so that a doubled fee reaches the price check. The price itself can only come from the quote: the API offers no second source. The check therefore proves the output amount follows from the quoted price and the fee, and the balance check proves that amount was credited.
4. **The target currency's precision comes from the wallet response read before the trade** (`currency.quantityPrecision`, as `Wallet.precision`). A table of currencies in `money.py` would repeat what the API serves and need an edit for each new currency.

Preconditions and the quote check

5. **A missed precondition raises `PreconditionError`, a plain `Exception`.** Allure shows a non-assertion error as broken, not failed, so it never reads as a defect. This mirrors ticket 01's `SettlementError`, an `AssertionError` for the opposite reason. The message starts `Test precondition not met:`, because the simulator answers insufficient funds with HTTP 412 "Precondition Failed" and the two must not be confused.
6. **`require_wallets_ready_to_trade` returns the source and target wallets.** My first design checked and returned nothing, so the test looked each wallet up a second time; both reviewers cited "A test picks each wallet by currency once".
7. **The quote is checked against the request at the end of Arrange**, because it must run before acceptance. One message lists every mismatched field. The acceptance window is the quote's acceptance expiry minus its creation time and must equal 20 seconds exactly; comparing against the test machine's clock would add skew. The 20-second constant sits in `models.py` beside the lifecycle states, where ticket 01 put lifecycle knowledge.

The doubled-fee control

8. **Each check must fail on its own; the test data says where the price check must.** On a copy of the live quote with its fee doubled, the fee check must fail on every trade. The price check must fail where the trade's `price_check_must_fail` is `True`: 1 ETH → TRX and 420 TRX → USDT, where the fee moves the output amount by more than twice the tolerance. Why twice: the control runs after the price check has passed, so the live output amount is within one tolerance of its expected value; doubling the fee moves that value by fee × price, and a move beyond two tolerances leaves the copy certainly more than one tolerance out. The flag is stated per trade, not computed from `price_tolerance`, so a widened tolerance cannot also lower what the control requires (decision 11). The recorded margins, about 2.5 million and 3,500 tolerances, leave the flags no room to flake. The control is arithmetic on one quote and cannot vary between runs.
9. **987 TRX → ETH is outside the price half of the control**, and its test data says so instead of hiding it: `price_check_must_fail` is `False`. There the fee moves the output by 1.57 to 1.63 tolerances, so the price check alone passes on some doubled-fee quotes. The spec states the limit ("on a low-value pair one quote cannot prove the fee was deducted") and ticket 09's 30 quotes cover it. Requiring it here would fail some runs: one of the six live 987 TRX → ETH quotes seen in this ticket is such a quote (Evidence).
10. **The control's failure is an `AssertionError`** naming which check passed and both fee values. The spec asks only that the test fails saying so.
11. **What the control does not prove.** It catches a fee or price check that stops raising, a price check that ignores the fee, a tolerance padded inside the check, and `price_tolerance` widened by more than about 3,500 times, where a doubled fee on 420 TRX → USDT fits inside it. Shown offline: widened 10^7 times, the control fails on both high-value pairs. It cannot see a smaller widening; the tolerance's value rests on the live margins below and the spec's hand check. The per-trade flag replaced a condition computed from `price_tolerance`, which went blind whenever the tolerance did; the candidate chose it over that condition, at the price of a hand-kept boolean per trade (nit 1). The control also does not guard `assert_fee_and_price` itself: it calls the fee and price checks directly, so removing the price check from that wrapper would leave all three trades green. No control can guard its own call site; the wrapper's two lines are left to review.

Structure and process

12. **`assert_fee_and_price` is one unit** for the test and for ticket 09's 30 quotes. The control calls its two halves separately.
13. **Timestamps are parsed as `datetime`**, so the window is a `timedelta` and ticket 06 can set its deadline from `acceptance_expires_at`.
14. **The test is renamed** to state the fee and price outcomes it now proves.
15. **The five flakiness runs ran one after another, not together.** Each run already trades in parallel on four workers; five at once would put 15 simultaneous trades on a shared simulator.
16. **Each failure path was proven, in a throwaway clone or script, never in the working tree.** No offline unit test was added; the spec rules them out.
17. **No ADR and no `research-team` call.** Nothing here is hard to reverse, and the one hard question was settled by arithmetic and live data.

#### Evidence

Final tree, with the per-trade flag: `uv run pre-commit run --all-files` passes all five checks, and three single runs of `uv run pytest` gave `3 passed` in 8.62 s (engineer), 8.19 s (main session) and 8.78 s (second fresh review). Before the flag: `3 passed in 9.64s`. The tables below predate the flag; the flag changes no API call and no check, only what the control requires.

Five runs, 15 trades (qa-engineer). Every case passed in every run with the state path `ACCEPTED/PROCESSING` → `PAYMENT_OUT_PROCESSED/SUCCESS`, and every balance moved by exactly the quoted amount.

| Case | Outcome, 5 runs | Test body | Settled after | Source change | Target change, per run |
|---|---|---|---|---|---|
| 1-ETH-to-TRX | 5 passed | 6.10 to 7.46 s | 5.1 to 6.2 s | −1 ETH | +12620.359459, +12566.310811, +12431.189189, +12809.529730, +12446.123684 TRX |
| 420-TRX-to-USDT | 5 passed | 6.01 to 6.97 s | 5.1 to 5.6 s | −420 TRX | +94.444703, +90.946318, +93.724532, +92.426654, +92.318353 USDT |
| 987-TRX-to-ETH | 5 passed | 6.05 to 7.19 s | 5.0 to 5.6 s | −987 TRX | +0.07785789, +0.08030460, +0.07774277, +0.07802425, +0.07736303 ETH |

The money checks on those 15 live quotes, computed from the responses attached to each run:

| Pair | Fee | Tolerance | Price check margin, of the tolerance | Fee × price ÷ tolerance | Price check required by the control |
|---|---|---|---|---|---|
| 1 ETH → TRX | 0.0001 ETH | 0.000000505 TRX | 37% to 91% | 2.46 to 2.54 million | Yes |
| 420 TRX → USDT | 0.042 TRX | 0.0000026 USDT | 7% to 79% | 3,498 to 3,633 | Yes |
| 987 TRX → ETH | 0.0987 TRX | 0.00000494 ETH | 3% to 92% | 1.57 to 1.63 | No |

Every fee equalled the source amount × 0.0001 exactly, and every acceptance window was exactly 20 seconds.

Why decision 9 matters, from the final run: its 987 TRX → ETH quote (price 0.00008079, output 0.07972783) sat 79.5% of a tolerance below its expected amount. With the fee doubled, the price check alone is 82% of a tolerance out and passes. A control that required both checks on every trade would have failed that run.

The control, on the 15 recorded quotes, with a check patched from a throwaway script (engineer; I reran the script):

| Patched to do nothing | 1 ETH → TRX | 420 TRX → USDT | 987 TRX → ETH |
|---|---|---|---|
| Nothing | satisfied, 5 of 5 | satisfied, 5 of 5 | satisfied, 5 of 5 |
| Price check | fails, 5 of 5 | fails, 5 of 5 | satisfied, 5 of 5 (decision 9) |
| Fee check | fails, 5 of 5 | fails, 5 of 5 | fails, 5 of 5 |

The message: `With quote <uuid>'s service fee doubled from 0.042 to 0.084, the price check still passed and can no longer catch a wrong fee`. With both patched it names "the fee check and the price check".

Failure paths in a real run, each one case in a throwaway clone (qa-engineer):

- **Missed precondition**, a 5 ETH → TRX case on an account holding 3.7: `PreconditionError: Precondition failed: source ETH wallet 262 holds 3.70000, less than the 5 needed`, raised at the test's first line. Allure status `broken`. No quote was requested: the only calls were the fixtures' `GET /init` and `GET /api/wallet`. The prefix has since become `Test precondition not met:`.
- **Control**, with `assert_fee_and_price` emptied under the first design: the test failed at its last line with the control's message, Allure status `failed`.

Each named assertion failing on hand-built models, with its exact message (engineer):

| Check | Message |
|---|---|
| Missing wallet | `Test precondition not met: no target TRX wallet; the account holds ETH, USDT` |
| Low balance | `Test precondition not met: source ETH wallet 220 holds 3.70000, less than the 4.70000 needed` |
| Inactive wallet | `Test precondition not met: target TRX wallet 221 is FROZEN, not ACTIVE` |
| Quote, wrong currency | `Quote <uuid> does not match the request: target currency is USDT, expected TRX` |
| Quote, wrong wallet | `Quote <uuid> does not match the request: target wallet ID is 207, expected 206` |
| Quote, wrong amount | `Quote <uuid> does not match the request: source amount is 1.5, expected 1` |
| Quote, not pending | `Quote <uuid> does not match the request: state is ACCEPTED/PROCESSING, expected PENDING/PENDING` |
| Quote, wrong window | `Quote <uuid> does not match the request: acceptance window is 0:00:25, expected 0:00:20` |
| Fee | `Quote <uuid> service fee is 0.0002, expected 0.0001 for the source amount 1` |
| Price | `Quote <uuid> output amount is 12620.359459962839, expected 12620.359459457838 = (1 - 0.0001) x 12621.62162162: a difference of +0.000000505001, beyond the tolerance of 0.000000505` |

The price check passes exactly at the tolerance and 10^-12 TRX inside it, and fails 10^-12 TRX outside it. A missed precondition's traceback ends at the test line for every miss.

Simulator use for the whole ticket: one three-call probe of the quote's shape, eight runs of the three trades, and two single-case demonstrations.

#### How the agents did the work

| Dispatch | Agent | Work | Result |
|---|---|---|---|
| A | qa-engineer | The failing test: three cases, preconditions, quote check, fee and price check, control | Red: `cannot import name 'assert_doubled_fee_is_caught'` |
| B | engineer | `money.py`, the model fields, four assertions; each shown failing on hand-built data | Green: 3 passed in 9.93 s |
| C | qa-engineer | Five runs; the checks' margins on the 15 live quotes; two failure paths in a clone; readability | 15 of 15 passed; no blocking finding, eight nits |
| D | guardian | Whole change, alongside C | PASS; seven nits, the first a real gap |
| E | qa-engineer | Test changed for decision 6 | Red: `cannot import name 'require_wallets_ready_to_trade'` |
| F | engineer | Control rebuilt (decision 8), precondition helper, small fixes; proven on the 15 recorded quotes | Green: 3 passed in 9.56 s |
| G | guardian | The fixes | PASS; three nits |
| — | technical PM | One line added (`__tracebackhide__` in `_active_wallet`); gate on the tree before the flag | All checks pass; 3 passed in 9.64 s |
| H | technical PM, fresh | Review and score, no edits | Code quality and Testing principles 4: the control read the tolerance it guards. 9 of 9 trades passed in three runs |
| I | engineer | Per-trade `price_check_must_fail` flag; `one_quote_proves_service_fee` deleted; this record, ticket 09 and the spec updated | Widened tolerance now fails the control on both high-value pairs (offline); 3 passed in 8.62 s; guardian PASS |
| J | technical PM, fresh | Re-review of the final tree, no edits | Code needs no change; 3 passed in 8.78 s; asked for this record to be brought up to date |
| — | main session | This record brought up to date; the ticket's files staged for the candidate | — |

The PM's first commit of this ticket was undone: only the candidate commits. No agent returned a question. I made the one-line edit myself instead of dispatching it, and checked it with a scratch test that reaches no simulator.

#### Open nits, for the candidate to accept or drop

1. **The control reads the tolerance it guards** (guardian). Fixed on the candidate's direction: each trade's test data states whether the price check must fail (decisions 8 and 11).
2. **The wallet status check cannot fire today** (guardian, engineer). `WalletStatus` has one member, so any other status fails model validation in the fixture first, also as a broken test. The ticket asks for the check, so it stays; it goes live when a second status joins the set.
3. **"fee" and "service fee" are both used** (qa-engineer). The field and the messages say "service fee"; `assert_fee_and_price`, `assert_doubled_fee_is_caught` and the test name say "fee", as the spec does for "the fee and price checks" and "the doubled-fee control". The API also returns a `processingFee`.
4. **A wrong acceptance window prints as `0:00:25`**, Python's form for a duration, not "25 s" (engineer).
5. **Three docstrings are shorter than ideal to fit one 100-character line**: `require_wallets_ready_to_trade` says "if they cannot trade", the control says "if `price_check_must_fail`", and `assert_quote_matches_request` says "matches the request" (engineer).
6. **pytest's short summary cannot fit a failure's message beside this test's 84-character name** at 80 columns; the full message is in the failure section and both reports (qa-engineer).

#### Rules proposed for `CODING_STANDARDS.md`

Not added, by the candidate's direction for this ticket.

- **Layout:** give the acceptance window a written home, for example "Response shapes, status values, quote lifecycle timings" for `models.py`. Today "Rules from the brief … are constants in `money.py`" can be read against decision 7.
- **Tests:** "A missed precondition raises `PreconditionError`, not `AssertionError`: a broken test, not a defect."
- **Tests:** "A control takes nothing from the check it guards." The guardian proposed it; the control now meets it (nit 1).

#### Notes for later tickets

- Ticket 06: `Quote.acceptance_expires_at` is a `datetime`, ready for the expiry deadline. `Wallet.precision` gives the unit for the funds boundary. `require_wallets_ready_to_trade` returns both wallets or reports a missed precondition.
- Ticket 09: call `assert_fee_and_price(quote, source_amount=..., target_precision=...)` per quote. On 987 TRX → ETH, 6 live quotes sat between 3% and 92% of the tolerance, on both sides of the expected amount.
- Ticket 12: the README should state the control's limit as decisions 9 and 11 do.

#### For the candidate

1. **The spec's sentence on the control has its clause.** `spec.md`, "Doubled-fee control", now requires the price check only where the fee moves the output amount by more than twice the tolerance, and says each trade states the expectation.
2. **Be ready to defend decision 9.** On 987 TRX → ETH the control guards the fee check only. The final run's quote is the worked example.
3. **A `cd` got past the hook, harmlessly.** Every unblocked call in the agents' transcripts was `cd <repo root> && …`, a move into the directory the agent was already in, which changes nothing. Every `cd` elsewhere, or later in a command, was blocked. Fed on stdin, `block-cd.py` exits 2 as it should.
