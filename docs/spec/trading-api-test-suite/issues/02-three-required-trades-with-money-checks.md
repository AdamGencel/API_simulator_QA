# 02: The three required trades with all four money checks

**What to build:** All three trades the brief requires (1 ETH → TRX, 420 TRX → USDT, 987 TRX → ETH) run as one parametrised flow. Each trade checks its preconditions, checks the quote against the request, and after settlement proves the service fee, the balance changes, the price and that no other wallet moved.

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] The money rules live in one place: the 0.01% service fee rate from the brief, the expected fee, the expected output amount, and the price tolerance (source amount × 0.5e-8 plus half a unit of the target currency's precision).
- [ ] Named assertions state the values compared in their failure messages.
- [ ] Before trading, each test asserts both wallets exist, are active, and the source wallet holds enough; a miss is reported as a failed precondition, never as a defect.
- [ ] Before acceptance, each quote is checked against the request: currencies, wallets, source amount, pending status, and an acceptance window of 20 seconds.
- [ ] After settlement, each trade asserts: fee equals source amount × 0.0001 exactly; source and target balances changed by exactly the quoted amounts; output amount matches (source amount − fee) × price within the tolerance; no other wallet changed.
- [ ] After the money checks pass, each trade runs the doubled-fee control: the same fee and price checks on a copy of the live quote with its fee doubled must fail, and if they pass, the test fails saying the checks can no longer catch a wrong fee.
- [ ] The three trades are named parametrised cases (for example `1-ETH-to-TRX`) in one test, and all three pass against the live simulator.
- [ ] The best-practices-guardian review passes, and the work lands as one commit.

## Comments

### From ticket 01 (technical PM, 2026-11-27)

Ticket 01 left the trade test further along than this ticket assumes:

- `tests/test_trade_settlement.py` holds one parametrised test with the case `1-ETH-to-TRX`. The other two trades are two more `pytest.param` lines.
- It already asserts the accepted state, both balance changes (`assert_balance_changed`) and that no other wallet moved (`assert_other_wallets_unchanged`). The standards require the last of any test that moves balances, so it came forward from this ticket.
- Still to build here: the preconditions, the quote-against-request checks including the `PENDING/PENDING` state, the fee and price checks, and the doubled-fee control. `Quote` holds only `uuid`, `output_amount` and the two statuses; add the fields these checks read.
