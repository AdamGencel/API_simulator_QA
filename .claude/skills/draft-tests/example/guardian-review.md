# The guardian's review of the draft

The `best-practices-guardian` agent reviewed `tests/test_quote_listing.py` as the skill generated it on 2026-11-30, the code now kept in `draft.md`. Its line numbers count from the code's first line, which is `draft.md` line 6. Its section on the draft is quoted below with only light edits to how it reads; its findings are unchanged. Its verdict on the whole change was CHANGES NEEDED. The corrected tests are in `tests/test_quote_listing.py`, and the table at the end shows what each finding changed.

## Blocking

- **:34, :59, :82-83. Rules: Linear bodies, Failures explain themselves.**
  - `{quote.uuid: quote for quote in api.list_quotes()}` is a loop in a test body.
  - That loop also collapses duplicates, so test 2 passes a listing that repeats a quote.
  - A bare list `==` appears three times.
  - Fix: add one helper to `assertions.py` and end every test with `assert_quotes_listed(quotes, [...])`. It ignores order, because discovery recorded none.
- **:11, :13, :28. Rule: One word per concept.**
  - In test 2, `other_target` is this account's USDT wallet. At :71 the same name is the other account's TRX wallet.
  - Fix: make both quotes ETH → TRX, for 1 and 2 ETH, from one `require_wallets_ready_to_trade(..., _SECOND_SOURCE_AMOUNT)`, and drop `_OTHER_TARGET_CURRENCY`.
  - This also stops the test picking the ETH wallet twice (Wallets are matched by ID).

## What each test would still pass on

1. A listing that always returns `[]`. Tests 2 to 4 catch it.
2. A listing that repeats a quote. This is the blocking finding above.
3. A listing that omits trades still in progress, or shows a new state only after a read by UUID. `wait_for_settlement` reads by UUID first. This limits the test without defeating it.
4. A listing that returns only the newest quote. Test 2 catches it.

## Nits

- Drop test 1. Test 2 with the helper proves it, and so does `assert_account_unchanged(api, [quote], …)` in `test_authentication.py`.
- Lines :39-44 re-check what POST returned, which equality with `first` already covers. Drop them, and drop "and pending" from the name.
- At :79-80, drop the `list[Quote]` annotations and the `Quote` import.

## What review changed

| Finding | In the corrected tests |
|---|---|
| Loop in the body; duplicates collapse; bare `==` | `assert_quotes_listed` in `src/bvnk_api/assertions.py` compares sorted lists, so a repeated quote fails. Every test ends with it. |
| `other_target` names two wallets | Both quotes are ETH → TRX, for 1 and 2 ETH, from one wallet pick. |
| Test 1 duplicates other proof | Dropped. |
| Re-checks of the POST response | Dropped; the test is renamed `test_quotes_an_account_created_are_listed_as_created`. |
| Needless annotations | Dropped, with the `Quote` import. |
