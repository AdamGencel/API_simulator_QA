# 11: Ten-run stability check

**What to build:** Proof that the complete suite gives the same result every time when run in parallel against the shared simulator, before any results are written up.

**Blocked by:** 04, 05, 06, 07, 08, 09

**Status:** ready-for-agent

- [ ] The full suite runs ten times in parallel with four workers.
- [ ] All ten runs give identical results: the same tests pass, and the same known defects fail.
- [ ] Any test that varies between runs is investigated and fixed, never retried or hidden, and the ten runs are repeated.
- [ ] The final pass and fail counts and suite duration are recorded for the README.
- [ ] If fixes were needed, the best-practices-guardian review passes, and they land as one commit.

## Comments

### From ticket 10 (technical PM, 2026-11-30)

- **One open decision moves here, by the candidate's choice:** whether a test ended by a timeout or a connection error counts as `Simulator unavailable`. Today only a 502, 503 or 504 does, so a run that ends in timeouts would publish, as unexpected failures (ticket 10's open nit 1; ADR 0004, Consequences). Counting it changes `known_defects.py`, the run summary's wording, `allurerc.yaml`'s category and the spec, and needs a full run. The candidate decides it before this ticket is done; ticket 10 recommends counting it.
- Full runs on `main` take turns, and each adds one entry to a history that keeps 30. Decide whether the ten runs go locally or through CI (ticket 10, Notes for later tickets).
