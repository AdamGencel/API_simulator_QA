# 08: Smoke and contract

**What to build:** Quick checks that the supporting endpoints work, and a contract guard that fails when the simulator's OpenAPI spec changes.

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] `/echo` returns the token's expiry and the request body sent.
- [ ] Wallet pagination returns the requested slices for offset and page-size combinations.
- [ ] `/health` returns 200 with uptime, database size and request count.
- [ ] A contract test compares the live spec with the OpenAPI snapshot committed in ticket 01 and names each difference when they differ.
- [ ] The best-practices-guardian review passes, and the work lands as one commit.
