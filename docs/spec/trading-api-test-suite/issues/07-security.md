# 07: Security: authentication and account isolation

**What to build:** Tests proving every protected endpoint rejects a missing or invalid token, and that one account can neither read nor trade from another account's wallets and quotes.

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] Every protected endpoint returns 401 with no token and with an invalid token, as named parametrised cases.
- [ ] Another account's wallet and quote return 404, and accepting another account's quote returns 404.
- [ ] A wallet ID and a quote ID that exist for no account return 404, and accepting an unknown quote returns 404, so isolation is shown to be indistinguishable from absence.
- [ ] A quote request naming another account's wallet, as source or target, is rejected with 400.
- [ ] After each isolation case, the other account's balances are unchanged.
- [ ] The best-practices-guardian review passes, and the work lands as one commit.
