# 06: Quote acceptance

**What to build:** Tests proving the rules around accepting a quote: an expired quote cannot be accepted, a quote accepted twice moves money once, and a quote larger than the source balance is rejected.

**Blocked by:** 02

**Status:** ready-for-agent

- [ ] Expiry: a quote left unaccepted is polled until it reports `EXPIRED/EXPIRED`, with the deadline set from its own acceptance expiry; accepting it is then rejected with 412, and no balance moves. The test carries the `slow` marker and uses the same wait as settlement, with no timed sleep.
- [ ] Double accept: the second accept is rejected with 400, and after settlement the balances reflect exactly one trade.
- [ ] Funds boundary: a quote for exactly the source wallet's balance is created (201); a quote for one unit of the currency's precision more is rejected with 412, and no balance moves.
- [ ] The best-practices-guardian review passes, and the work lands as one commit.

## Comments

### From ticket 02 (technical PM, 2026-11-28)

Ticket 02 left three things this ticket can use:

- `Quote.acceptance_expires_at` is a `datetime`, so the expiry wait can set its deadline from it.
- `Wallet.precision` holds the currency's decimal places, which gives the one unit for the funds boundary.
- `require_wallets_ready_to_trade` returns the source and target wallets, or reports a missed precondition as a broken test.
