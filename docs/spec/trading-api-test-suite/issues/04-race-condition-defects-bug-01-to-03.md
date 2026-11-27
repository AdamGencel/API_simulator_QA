# 04: Race-condition defects BUG-01 to BUG-03

**What to build:** Tests for the three defects where trades overlap before settlement: two trades from one wallet debit it once (BUG-01), two trades into one wallet lose a credit (BUG-02), and a quote accepted after its funds were spent elsewhere still settles, leaving a negative balance (BUG-03). Each asserts the correct behaviour and fails until BVNK fixes it.

**Blocked by:** 02, 03

**Status:** ready-for-agent

- [ ] Each defect reproduces in five out of five manual attempts before its test is written. Overlap comes from sequential accepts inside the settlement window, not threads.
- [ ] The check of whether a wallet's available balance drops at acceptance is done, and the result is recorded in the known-defect register.
- [ ] BUG-01 asserts the source wallet is debited by both source amounts.
- [ ] BUG-02 asserts the target wallet is credited with both output amounts.
- [ ] BUG-03 asserts no wallet balance goes negative, and balances move only if the trade settles successfully.
- [ ] Each test carries its `known_bug` marker, fails against today's simulator, and is listed in the known-defect register with steps to reproduce and impact.
- [ ] The best-practices-guardian review passes, and the work lands as one commit.
