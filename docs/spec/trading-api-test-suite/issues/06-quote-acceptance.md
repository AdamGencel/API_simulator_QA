# 06: Quote acceptance

**What to build:** Tests proving the rules around accepting a quote: an expired quote cannot be accepted, a quote accepted twice moves money once, and a quote larger than the source balance is rejected.

**Blocked by:** 02

**Status:** done

- [x] Expiry: a quote left unaccepted is polled until it reports `EXPIRED/EXPIRED`, with the deadline set from its own acceptance expiry; accepting it is then rejected with 412, and no balance moves. The test carries the `slow` marker and uses the same wait as settlement, with no timed sleep.
- [x] Double accept: the second accept is rejected with 400, and after settlement the balances reflect exactly one trade.
- [x] Funds boundary: a quote for exactly the source wallet's balance is created (201); a quote for one unit of the currency's precision more is rejected with 412, and no balance moves.
- [x] The best-practices-guardian review passes, and the work lands as one commit.

## Comments

### From ticket 02 (technical PM, 2026-11-28)

Ticket 02 left three things this ticket can use:

- `Quote.acceptance_expires_at` is a `datetime`, so the expiry wait can set its deadline from it.
- `Wallet.precision` holds the currency's decimal places, which gives the one unit for the funds boundary.
- `require_wallets_ready_to_trade` returns the source and target wallets, or reports a missed precondition as a broken test.

### Technical PM record, 2026-11-29

The ticket passes: every applicable score is 5, and the guardian's final verdict is PASS. A run now ends `6 failed, 16 passed`, then `6 failed: known defects BUG-01, BUG-02, BUG-03, BUG-04, BUG-05, BUG-06. Unexpected failures: 0`. `tests/test_quote_acceptance.py` holds four tests in 90 lines, and all four pass. The candidate's follow-up at the end of this record closed open nit 2, early expiry.

The guardian reviewed the whole change once and returned CHANGES NEEDED with two blocking findings. Both were fixed, and a guardian check of the fix alone gave PASS. Open nits are listed below for the candidate; none was looped.

The whole change is uncommitted. The last criterion's "lands as one commit" is the candidate's step; its box is ticked so that this file is true once the change lands.

#### Scorecard

| Criterion | Score | Evidence |
|---|---|---|
| Correctness | 5 | Full run on the final tree: `6 failed, 16 passed in 35.80s`, every failure a known defect in `BUGS.md`. The four new tests assert the exact codes the probe observed the same day: 412, 400, 412. One limit, shared with every test since ticket 01: the API layer treats any 2xx as success, so the whole-balance quote's 201 is recorded in the report and not asserted (open nit 1). |
| Code quality | 5 | Guardian PASS on the fix after CHANGES NEEDED on the whole change, with no judgement call open in the final check. All five commit-time checks pass. Each new name sits in the home the layout table gives it. |
| Testing principles | 5 | Preconditions: both wallets active and funded; the quote read as `EXPIRED/EXPIRED` before the acceptance under test; the first acceptance made before the second. Outcomes: the exact code, then the account's quotes and balances. Expected values: the balance and precision from the wallet read, the output amount from the quote before acceptance, the expired quote as the wait returned it. Each test has a fresh account. What each test cannot catch is listed under Limits. |
| Approach | 5 | Each choice below has its reason. In code: the marker's description says what makes a test slow, and one comment in `wait_for_expiry` says why two clocks meet there. |
| Clean | 5 | The three existing test files lose 54 lines and gain 24. No helper exists twice: the local `_create_quote` and `_assert_account_unchanged` moved to shared homes, and the one block the first review found repeated became `assert_trade_moved_only_its_two_wallets`. One poll loop, one `try`/`except` for both rejection helpers. |
| Fast | 5 | The only waits are the simulator's: the 20-second acceptance window and the 5-second settlement. No new sleep and no new setting. The suite took 32.1 and 35.8 s on four workers, inside the 30 to 39 s it took before this ticket; the expiry test took 21.6 to 24.3 s across seven runs. |
| Reliable | 5 | Five runs of the file, one after another: `4 passed` each time. Two full runs: the same six known defects and the same summary line. The expiry wait had 12 to 14 s of its deadline to spare. No retries. |
| Easy to understand | 5 | Each body is three blocks. The expiry test's Arrange holds five statements and ends with the wait and its check; every other block holds one to three, such as `assert_acceptance_rejected(lambda: api.accept_quote(quote.uuid), statuses=(412,))` then `assert_account_unchanged(api, [expired_quote], wallets_before.values())`. A wrongly accepted quote would read `Accepting quote <uuid> succeeded and left it ACCEPTED/PROCESSING; expected a rejection with 412`. |
| AI-native | 5 | Scored on what one ticket can show. A 32-call probe settled the facts before any test was written. The tests were red before the framework code existed. The engineer proved offline the paths a green run cannot reach, the deadline among them. The guardian overruled my call that the repeated balance block was reuse, and named for each test the misbehaviour it would pass on. Each fix has its proof below. |

#### Guardian verdict

One review of the whole change, sorted into blocking findings and nits as the candidate asked, then one check of the fix alone. Both verdicts are quoted in part; the table lists every finding.

```text
VERDICT: CHANGES NEEDED

Two written rules are broken; neither lets a test pass or fail wrongly. The only path to a false failure is the expiry wait on a runner whose clock runs about 14 s fast.

Tooling
- clean: `uv run pre-commit run --all-files`, all five checks passed.
```

```text
VERDICT: PASS

All three findings are fixed, the fixes break no rule in CODING_STANDARDS.md or GLOSSARY.md, and nothing in these hunks is blocking.

Violations
- None.

Judgement calls
- None.

Tooling
- `uv run pre-commit run --all-files`: clean.
```

| Finding | Class | Outcome |
|---|---|---|
| 1. The double-accept test's Assert block repeated the settlement test's three wallet reads and three balance assertions (Single source of truth). | Blocking | Fixed: `assert_trade_moved_only_its_two_wallets` in `assertions.py`, called by both tests. The second check confirmed the same reads and assertions in the same order. |
| 2. `_quote_unless_rejected`'s docstring omitted the re-raised 5xx. | Blocking | Fixed: "Return the quote; None on a `statuses` rejection; fail on other 4xx; re-raise a 5xx." |
| 3. The comment in `wait_for_expiry` carried a measurement taken once on one machine. | Nit | Fixed: the comment gives the reason and no figure. The second check offered a rewording (open nit 4). |
| 4. The API layer lets the ticket's "(201)" pass on any 2xx. | Nit | Open (nit 1), the candidate's call: it changes the API layer for every caller. |
| 5. `wait_for_expiry` has no row in the standards' layout table; the spec homes it in `settlement.py`. | Nit | No code change. A row is proposed below. |
| 6. Per test, the misbehaviour it would pass on. | Nit | Recorded under Limits. |

#### Decisions

The tests

1. **A probe settled the facts before any test was written.** One fresh account, 32 calls through the suite's API layer (Evidence).
2. **Four tests, one file.** `test_expired_quote_cannot_be_accepted` is the standards' own example name. The funds boundary is two tests, because its two sides end differently and a branch would break "Linear bodies".
3. **Exact codes: 412, 400, 412.** The status only, not the detail: two of the three details are the bare phrases `Bad Request` and `Precondition Failed`.
4. **For expiry, "nothing changed" is one assertion.** The account's quotes must equal the expired quote exactly as the wait returned it, and every balance must be what it was before the quote existed. Balances move only at settlement, and a quote still in the final state `EXPIRED/EXPIRED` has no trade in flight, so the test does not wait five more seconds for a move that has nothing to poll for.
5. **For the double accept, the second acceptance is the Act.** The first sits in Arrange; a failed one raises `ApiError`. The trade then settles, and the balances must show one trade exactly.
6. **The boundary's amounts come from the wallet read.** The whole balance is `source.balance`; one unit is `Decimal(1).scaleb(-source.precision)`, named `one_unit_of_precision`. Both tests require 1 ETH, the file's ordinary amount, so the whole balance is a valid, non-zero source amount.
7. **Insufficient funds stays in the acceptance file**, as the spec's test list says, although the simulator checks funds when the quote is requested. Its amount is computed from the live balance, which the validation file's fixed cases cannot express.
8. **The whole-balance quote is proven by its contents**, not by a 201 (the qa-engineer's question; the guardian raised it too). `assert_quote_matches_request` checks the currencies, wallets, amount, `PENDING/PENDING` and the 20-second window. The API layer raises on any non-2xx, as the spec's module list says, so changing that is the candidate's decision.

The framework

9. **The expiry wait's deadline is the quote's own acceptance expiry plus the settlement timeout.** `wait_for_expiry` reads the wall clock once, turns `acceptance_expires_at` into seconds remaining, adds the settlement timeout, and hands the total to the poll loop. The loop still measures on the monotonic clock, so a clock step during the wait cannot move the deadline.
10. **Two clocks meet in that one subtraction.** A test machine more than the spare margin ahead of the simulator times out early as a `SettlementError`, a broken test and never a false pass. The clocks agreed within 1 s in the probe.
11. **One poll loop.** `_poll_until_final` takes the timeout to apply; `wait_for_settlement` and `wait_for_final_state` pass the settlement timeout and behave as before. The timeout message prints the timeout applied.
12. **`SettlementError` covers the expiry wait too.** Its docstring already reads "a wait that ended without the state awaited".
13. **`create_quote_between_wallets` joins the API layer.** The acceptance file would have been the second to define `_create_quote`. The method delegates to `create_quote`, so the request shape exists once, and the settlement test's five-keyword call uses it too. It is a second exception to "one method per endpoint", after ticket 05's raw body.
14. **`assert_acceptance_rejected` is the sibling of `assert_quote_request_rejected`.** Both call one private helper that holds the only `try`/`except`. The older helper's two messages are unchanged to the character.
15. **`assert_account_unchanged` moved to `assertions.py`**, as ticket 05 said it should when a second file needed it. pytest does not rewrite `assert` in that module, so it raises with both quote lists as JSON. It takes a `list`, because it compares by list equality.
16. **`quotes_before` is a fixture.** A third test would have opened with the same read; ticket 05's nit 8 named that as the moment.
17. **`assert_trade_moved_only_its_two_wallets` exists because the guardian was right.** I had briefed the double-accept test to reuse the three balance helpers and judged that reuse. The six lines were a second copy. The settlement test's reads now follow its two local assertions instead of preceding them; nothing waits or calls between.
18. **The `slow` marker is registered in `pyproject.toml`**, where pytest's configuration lives. Nothing deselects it.

Process

19. **One guardian review, then a check of the fix alone** (PASS). The second check's one nit was not looped.
20. **The agents ran no guardian reviews of their own**, to keep to one review and one check.
21. **No ADR and no `research-team` call.** Nothing here is hard to reverse, and the probe answered every open question.

#### Limits

What each test would pass on, from the guardian's review. None has a state to poll for, except the last two.

- **Expiry:** a rejected acceptance that still moved balances about 5 s later while the quote stayed `EXPIRED/EXPIRED`. Also a quote that expired from about 18.2 s onward: the 19 s bound is timed from before the request to the first expired read, so it gives away up to one poll interval and the request time.
- **Double accept:** a second settlement landing after the balance reads. The probe's balances were unchanged 15 s after settlement, once. Also a second quote record: the account's quote list is not compared.
- **Whole balance:** any 2xx (open nit 1).
- **One unit over:** a 412 raised for another reason. The whole-balance test shows the same request one unit lower is valid.

#### Evidence

The probe (technical PM, one fresh account, 32 calls).

| Request | Result |
|---|---|
| `GET /api/wallet` | ETH `3.70000` (precision 8), TRX `46500.00` (6), USDT `10400.00` (6). The response's `Date` header was within 1 s of the local clock. |
| Quote for exactly 3.70000 ETH → TRX | Created, `PENDING/PENDING`, source amount `3.70000000` |
| Quote for 3.70000001 ETH → TRX | 412, `Insufficient funds available in source wallet #1246.` |
| Quote for 46500.000001 TRX → USDT | 412, the same sentence for the TRX wallet |
| 100 USDT → ETH: first accept | 200, `ACCEPTED/PROCESSING` |
| Second accept, 0.2 s later | 400, `{"detail":"Bad Request"}`; the quote stayed `ACCEPTED/PROCESSING` and settled 5.3 s after acceptance |
| Third accept, after settlement | 400, the same body |
| Balances after settlement, and again 15 s later | USDT -100, ETH +0.03591874, the quoted output amount; TRX unchanged |
| 420 TRX → USDT, left unaccepted | Created at `18:44:39`, acceptance expiry `18:44:59`, both whole seconds in UTC. `PENDING/PENDING` 17.9 s after the request; `EXPIRED/EXPIRED` at 20.4 s, 1.2 s after the stated expiry |
| Accept the expired quote | 412, `{"detail":"Precondition Failed"}` |
| `GET` the quote, and list the quotes, afterwards | Each equal to the expired quote read before the acceptance; no balance moved |

Red first (qa-engineer), with the tests written and no framework code changed:

- mypy: `Found 15 errors in 4 files`, all `attr-defined`: `create_quote_between_wallets` 11 times, `assert_account_unchanged` twice, `assert_acceptance_rejected` and `wait_for_expiry` once each.
- One run of the file: `ImportError: cannot import name 'assert_acceptance_rejected' from 'bvnk_api.assertions'` at collection. No request was made.

Green (engineer), one full run before the guardian's fix: `6 failed, 16 passed in 32.08s`, then the summary line above. The expiry test took 21.61 s.

Five runs of the file, one after another (qa-engineer): `4 passed` in 26.69, 24.90, 23.87, 25.63 and 24.14 s. The expiry test took 24.34, 22.34, 21.73, 22.84 and 22.00 s.

Final tree, live (technical PM):

- `uv run pre-commit run --all-files`: all five checks pass.
- `uv run pytest`: `6 failed, 16 passed in 35.80s`, then `6 failed: known defects BUG-01, BUG-02, BUG-03, BUG-04, BUG-05, BUG-06. Unexpected failures: 0`.
- Allure, the expiry test: passed in 22.2 s with the tag `slow`. Its steps: `POST /api/v1/quote`; `Wait for quote <uuid> to expire` holding `State PENDING/PENDING after 0.2 s`, `State EXPIRED/EXPIRED after 21.4 s` and 31 polls; the rejected `PUT`; `GET /api/v1/quote`; `GET /api/wallet`.
- Allure, the double-accept test: passed in 7.6 s. Two `PUT`s, the second rejected; `State ACCEPTED/PROCESSING after 0.2 s`, `State PAYMENT_OUT_PROCESSED/SUCCESS after 5.4 s`; then the two wallet reads and the wallet list.
- The 1 ETH → TRX trade makes the same three reads after settlement as before the change.
- Pull request mode, collected without running: `16/22 tests collected (6 deselected)`. `-m slow`: `1/22 tests collected`.

The deadline: `EXPIRED/EXPIRED` was first read 20.8 to 21.4 s after polling began in three runs. The timeout applied was the 19 to 20 s left to the stated expiry plus 15 s, so 12 to 14 s were spare.

Offline proofs, scratch scripts outside the repo, on a stub API (engineer):

- `wait_for_expiry` returns once the quote reads `EXPIRED/EXPIRED`. A quote that settles raises `Quote q-1 reached PAYMENT_OUT_PROCESSED/SUCCESS instead of expiring`.
- The deadline: with the acceptance expiry 1.0 s away and a settlement timeout of 1.0 s, the wait raised after 2.03 s, `did not reach a final state within 2.0 s; last state PENDING/PENDING`. With the expiry 0.5 s past, it raised after 0.54 s.
- `wait_for_settlement` still raised 1.10 s after polling began on a 1.0 s timeout, and `Quote q-1 reached EXPIRED/EXPIRED instead of settling` is unchanged.
- `assert_acceptance_rejected`: passes on a 412; a 400 gives `PUT /api/v1/quote/accept/q-1 returned 400: {"error": "stub"}; expected a rejection with 412`; a 503 propagates as `ApiError`; a success gives `Accepting quote q-1 succeeded and left it ACCEPTED/PROCESSING; expected a rejection with 412`.
- `assert_account_unchanged`: passes when nothing changed; fails with both quote lists when a quote appeared or changed state; fails with `Wallets moved: ETH wallet 1: balance went from 10 to 9` when a balance moved.
- `assert_quote_request_rejected`: both messages as they were.
- `assert_trade_moved_only_its_two_wallets`: reads `get_wallet(1), get_wallet(2), list_wallets()`; passes on one trade; a doubled debit gives `ETH wallet 1: balance went from 10 to 7.0, a change of -3.0; expected a change of -1.5`; a doubled credit and a moved third wallet fail likewise.

Simulator use for the whole ticket: the probe (32 calls), five runs of the file (about 60 calls each) and two full runs.

#### How the agents did the work

| Dispatch | Agent | Work | Result |
|---|---|---|---|
| — | technical PM | The probe; decisions 1 to 16 and 18 | The table above |
| A | qa-engineer | The four tests, red; three test files moved to the shared names | 15 mypy errors, all for names not yet built; `ImportError` at collection |
| B | engineer | The wait, the API method, two assertion helpers, the fixture, the marker; the offline proof | `6 failed, 16 passed`; all checks pass |
| C | qa-engineer | Readability, then five runs | One edit, `one_unit_of_precision`; `4 passed` five times; one question |
| D | guardian | The whole change | CHANGES NEEDED: two blocking, three nits, the limits |
| E | engineer | The shared balance helper, the docstring, the comment | Checks pass; offline proof of four cases |
| F | qa-engineer | Both call sites moved to the helper | Checks pass |
| G | guardian | The fix only | PASS; one nit |
| — | technical PM | The gate | All checks pass; `6 failed, 16 passed in 35.80s` |

The qa-engineer returned one question, the 201; decision 8 answers it. The qa-engineer also judged the unchecked first acceptance sufficient: were it to do nothing, the second would succeed and fail the test by name. Nothing was committed by any agent.

#### Open nits, for the candidate to accept or drop

1. **No test asserts a 201** (qa-engineer, guardian). The API layer could pin each endpoint's documented success status and raise on any other; that changes it for every caller and narrows "any non-2xx response raises".
2. **Closed: the expiry test would pass on a quote that expired early** (guardian). The candidate judged it a correctness gap and chose the lower bound; see the follow-up at the end of this record. Proving a quote is still accepted late in its window would need a second slow test.
3. **`SettlementError` is raised by an expiry wait** (qa-engineer). `WaitError` would fit both; four earlier ticket records cite the present name.
4. **The comment in `wait_for_expiry`**, "skew against this machine's shifts the deadline", reads at first as a noun phrase (guardian's second check). Its version: `# The expiry is on the simulator's clock; skew against the local clock shifts the deadline.`
5. **`assert_account_unchanged` prints two JSON lists**, so a changed field must be found by eye (engineer). A per-field difference costs about 15 lines.
6. **The timeout message prints one decimal place**, so a timeout of 0.25 s would read `0.2 s` (engineer).
7. **`_require_awaited_state(quote, *, reached, awaited)` takes a flag and a word** to build one message for two waits (technical PM). Two three-line checks would be plainer and two lines longer.
8. **The double-accept test does not compare the account's quote list** (guardian). One line would: the list must equal the settled quote alone.
9. **The two funds tests require 1 ETH and trade another amount** (qa-engineer). The validation file does the same.
10. **Three more expected rejections show as `broken` steps in Allure**, and the expiry test writes 31 poll steps with their attachments. Ticket 05's nit 3 is the same point; ticket 10 decides it.

The open nits of tickets 03 to 05 are untouched.

#### Rules proposed for `CODING_STANDARDS.md`

Not added, by the candidate's direction for this ticket.

- **Layout:** the `settlement.py` row to read "Waiting for a quote's final state, settled or expired". (guardian)
- **Comments:** "A comment's measurement names where and how often it was taken." (guardian)
- **Code:** "An assertion helper in `src/` raises with the values compared; pytest rewrites `assert` only in tests and plugins."
- **Tests:** "A created resource is asserted by its documented status, not any 2xx." (guardian) Only if open nit 1 is accepted.

#### Notes for later tickets

- Ticket 07: `assert_acceptance_rejected(lambda: ..., statuses=(404,))` fits another account accepting a quote, and `assert_account_unchanged` with `quotes_before` fits "nothing changed". `_quote_unless_rejected` takes a call that returns a quote; a rejected wallet read needs it widened.
- Ticket 09: `create_quote_between_wallets` takes a source amount only. A target-amount quote still goes through `create_quote`.
- Ticket 10: the suite is 22 tests and took 32 to 36 s on four workers; the expiry test sets a floor of about 22 s. The `slow` marker exists and nothing deselects it. Decide open nit 10 before the report is published.
- Ticket 11: the expiry wait depends on the runner's clock; a clock 12 to 14 s ahead of the simulator's would break it.
- Ticket 12: user stories 47 to 49 map to the four test names here. Minor issue for the README: a quote read `PENDING/PENDING` for 1.2 s after its stated acceptance expiry, because quote timestamps are whole seconds.

#### For the candidate

1. **Decide open nit 1, the 201.** I recommend leaving the API layer as the spec describes it and saying in the README that success is any 2xx. Be ready for "where do you assert 201?".
2. **Open nit 2, early expiry: done.** The candidate chose the lower bound; see the follow-up below.
3. **Decision 13 adds a second quote method beyond "one method per endpoint".** A clause in the spec's API layer paragraph could name both.
4. **Decision 7:** the funds boundary tests a quote request, yet sits in the acceptance file as the spec lists it. Moving it to the validation file is a rename of two tests.
5. **Commit the change yourself.** Nothing is committed.

### Follow-up: early expiry (candidate, 2026-11-29)

The candidate judged open nit 2 a correctness gap, not a nit. Spec story 47 says the expiry test exists so that the 20-second rule is verified, yet the test passed on a quote that expired after 2 s.

What changed:

- `models.py`: `EARLIEST_EXPIRY_AGE`, the acceptance window less 1 s for whole-second timestamps. It replaces the BUG-03 test's local `_WHOLE_SECOND_TIMESTAMP_ROUNDING`, so the margin has one source. The BUG-03 guard keeps the same bound, comparison and message.
- `assertions.py`: `assert_quote_lasted_its_window(quote_uuid, *, requested_at)` fails when the quote is first read expired less than 19 s after it was requested.
- `test_expired_quote_cannot_be_accepted` reads the monotonic clock just before the quote request and calls the check straight after the wait. Both lines end the Arrange block.

The age runs from before the request to after the first expired read, so it is always overstated and a correct expiry cannot fail. What still passes is under Limits.

Guardian, one check of the fix: CHANGES NEEDED, two blocking findings. The test body had a fourth block, and the helper took a `Quote` but read only its `uuid`. Both were fixed as written, along with its nit 1: the message says "first read expired" and prints two decimals. The confirmation check returned `VERDICT: PASS`, with no violations and no judgement calls. Its other nit stays open: the BUG-03 guard and the new check repeat the comment, the age line and the message ending. Extract them when a third caller appears.

Evidence:

- `uv run pre-commit run --all-files`: all five checks pass.
- Offline: a 2.0 s age raises. An 18.96 s age raises `Quote probe was first read expired 18.96 s after it was requested, before 19 s, the earliest its 20 s acceptance window can close`. A 19.5 s age passes.
- One full run, before the guardian's two fixes: `6 failed, 16 passed in 33.66s`, then `6 failed: known defects BUG-01, BUG-02, BUG-03, BUG-04, BUG-05, BUG-06. Unexpected failures: 0`.
- The acceptance file after the fixes: `4 passed in 24.44s`.

Nothing is committed.
