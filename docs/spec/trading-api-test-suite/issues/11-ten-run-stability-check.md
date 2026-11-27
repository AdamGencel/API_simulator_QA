# 11: Ten-run stability check

**What to build:** Proof that the complete suite gives the same result every time when run in parallel against the shared simulator, before any results are written up.

**Blocked by:** 04, 05, 06, 07, 08, 09

**Status:** ready-for-agent

- [ ] The full suite runs ten times in parallel with four workers.
- [ ] All ten runs give identical results: the same tests pass, and the same known defects fail.
- [ ] Any test that varies between runs is investigated and fixed, never retried or hidden, and the ten runs are repeated.
- [ ] The final pass and fail counts and suite duration are recorded for the README.
- [ ] If fixes were needed, the best-practices-guardian review passes, and they land as one commit.
