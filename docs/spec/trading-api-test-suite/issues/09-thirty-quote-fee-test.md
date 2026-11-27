# 09: Quote pricing: the 30-quote fee test and a target-amount trade

**What to build:** Two pricing tests. The first is quote-only: it proves the service fee is actually deducted on a low-value pair, where one quote's rounded price is too coarse to prove it, by applying the fee and price checks to 30 fresh 987 TRX → ETH quotes, none accepted. The second covers the API's other quoting mode: a trade created by naming the target amount, ETH for exactly 1000 TRX.

**Blocked by:** 02

**Status:** ready-for-agent

- [ ] The 30-quote test creates 30 quotes of 987 TRX → ETH on a fresh account and accepts none.
- [ ] For each quote it asserts the fee equals the source amount × 0.0001 and the output amount matches (source amount − fee) × price within the tolerance.
- [ ] A failure lists every failing quote, not only the first. The loop lives in a named helper, keeping the test body linear.
- [ ] Whether prices are rounded or truncated to 8 decimal places is confirmed, and whether the quote's other fee fields agree with its fee; both results are recorded for the README.
- [ ] The target-amount behaviour is reproduced five times by hand first: the quoted source amount, fee and price for ETH → 1000 TRX.
- [ ] The target-amount trade asserts that after settlement the target wallet gained exactly 1000 TRX and the source wallet lost exactly the quoted source amount; that the fee is the source amount × 0.0001 to the source currency's precision; and that the price is target units per source unit, as the glossary defines it.
- [ ] If the price check fails as discovery suggests, the inverted price becomes BUG-07 in the known-defect register, with its `known_bug` marker, steps to reproduce and impact.
- [ ] The target-amount findings are recorded for the README's minor issues and known defects.
- [ ] The best-practices-guardian review passes, and the work lands as one commit.
