# 05: Quote validation, with BUG-05 and BUG-06

**What to build:** Tests proving invalid quote requests are rejected with the exact codes the simulator returns, plus the two remaining invalid-input defects: a same-currency quote that credits money with no debit (BUG-05), and a source amount below the currency's precision that credits the target with nothing debited (BUG-06).

**Blocked by:** 03

**Status:** ready-for-agent

- [ ] Each case asserts its exact observed code and that no quote was created: a zero source amount (400); both or neither of the source and target amounts (400); a currency that does not match its wallet, on either side (400); a malformed body (422); a malformed wallet ID or quote ID (422).
- [ ] The cases are named parametrised cases where they share one flow.
- [ ] BUG-05 and BUG-06 each reproduce in five out of five manual attempts before their tests are written.
- [ ] Each defect test asserts the quote request is rejected with 400 or 422 and no quote is created, carries its `known_bug` marker, and fails against today's simulator.
- [ ] The known-defect register lists BUG-05 and BUG-06.
- [ ] The best-practices-guardian review passes, and the work lands as one commit.

## Comments

### From ticket 01 (technical PM, 2026-11-27)

Seen while proving the API layer sends invalid values through: a source amount of zero returns 400 with the detail `One of 'amountIn' or 'amountOut' must be specified but not both.` The simulator treats zero as absent. `create_quote` takes only a source amount so far; the target amount and the malformed-ID cases need its signature widened here.
