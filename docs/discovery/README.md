# Discovery

Exploratory probes run against the live simulator before any test was designed. They are a record of how the suite's expectations were found, not part of the suite: written fast, outside lint and type checks, and never run in CI. Each creates its own throwaway simulated accounts.

| Script | What it explored |
|---|---|
| `sim.py` | Shared helpers: one HTTP call, account setup, wallet balances, quote requests |
| `pass1.py` | Health, account setup, token expiry, `/echo`, wallets, one 1 ETH → TRX quote and its acceptance |
| `pass2.py` | The three required trades on one fresh account, polling until settlement and recording balance changes |
| `pass3.py` | Authentication, unknown and malformed IDs, pagination, quote validation, cross-account access, double accept, overspending, expiry |
| `pass4.py` | Follow-ups on suspicious results: negative, same-currency and sub-precision amounts, overlapping trades, accepting after funds are spent |

Run one with `python docs/discovery/pass1.py`. The findings, the six known defects among them, are recorded in the spec's Further Notes and in `BUGS.md`.
