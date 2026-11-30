# 08: Smoke and contract

**What to build:** Quick checks that the supporting endpoints work, and a contract guard that fails when the simulator's OpenAPI spec changes.

**Blocked by:** 01

**Status:** done

- [x] `/echo` returns the token's expiry and the request body sent.
- [x] Wallet pagination returns the requested slices for offset and page-size combinations.
- [ ] `/health` returns 200 with uptime, database size and request count. **Dropped by the candidate's decision, 2026-11-30:** `/health` sometimes returns 500 when another worker creates an account at the same moment, and the suite runs in parallel.
- [x] A contract test compares the live spec with the OpenAPI snapshot committed in ticket 01 and names each difference when they differ.
- [x] The best-practices-guardian review passes, and the work lands as one commit.

## Comments

### Technical PM record, 2026-11-29

Reopened by the first follow-up at the end of this file and closed by the second. The first found that `GET /health` sometimes returns 500 while an account is being created, and that the health test failed on that 500 in two of the three full runs made by then. The second removed the health test on the candidate's decision. This record was written before both; where they changed a fact, the line says so.

As first written: the four tests are written and proven, the guardian's final verdict is PASS, and all nine scores are 5. The whole change is uncommitted, this record included; the commit is the candidate's to make.

A full run on the final tree, the first of four, ends `6 failed, 46 passed in 34.00s`, then `6 failed: known defects BUG-01, BUG-02, BUG-03, BUG-04, BUG-05, BUG-06. Unexpected failures: 0`. `tests/test_smoke.py` holds three tests with nine cases, and `tests/test_contract.py` holds one test. All ten cases pass. Since follow-up 2, `tests/test_smoke.py` holds two tests with eight cases.

The guardian reviewed the whole change once and returned CHANGES NEEDED with one blocking finding: a failed parse of `/init` printed part of the access token. It was fixed along with three nits, and a guardian check of the fix alone gave PASS. Open nits are listed below for the candidate; none was looped.

#### Scorecard

| Criterion | Score | Evidence |
|---|---|---|
| Correctness | 5 | Rescored 3 in the first follow-up and 5 in the second. Full run on the final tree: `6 failed, 46 passed in 34.00s`, every failure a known defect in `BUGS.md`. The ten new cases assert what a probe observed the same day. Run against a fake simulator with one defect at a time, the tests failed on 39 of 49 defects; the other ten are under Limits, and one of them, reordered keys, should pass. |
| Code quality | 5 | Guardian PASS on the fix after CHANGES NEEDED on the whole change, with no violation and no judgement call in its second report. All five commit-time checks pass. Each new name sits in the home the layout table gives it. |
| Testing principles | 5 | Rescored 4 in the first follow-up and 5 in the second. Precondition: the account holds the three wallets the pages are cut from. Outcomes: the token's expiry and the body, each page as whole wallets, a count that rises, the spec equal to the snapshot. Every expected value is an earlier response or the test's input: `/init`'s expiry, the unpaged wallet list, the first health read, the committed snapshot. Each test has a fresh account; the contract test needs none. What each test cannot catch is under Limits. |
| Approach | 5 | Rescored 4 in the first follow-up and 5 in the second. Each choice below has its reason. In code: one comment each on the echo body, the two-slice expected page, the count's `>`, the uptime's `>=`, the comparison as JSON text, the zone-less expiry and the hidden validation input. |
| Clean | 5 | Refigured in follow-up 2. Four test bodies for ten cases, in 75 lines. `_fresh_account_api` is deleted, its last caller inlined. One helper, `_canonical_json`, decides the contract verdict, compares each leaf and prints each value. |
| Fast | 5 | Refigured in follow-up 2. The ten cases add 28 calls and wait on nothing but them. Their bodies took 0.14 to 0.82 s in the full run, median 0.28 s. The two files alone run in about 3 s on four workers. |
| Reliable | 5 | Rescored 2 in the first follow-up and 5 in the second. Seven live runs of the ten cases gave the same result: the engineer's, the qa-engineer's five back to back, and the full run. The full run is the one on the final tree; the edits after the review changed no request and no assertion's meaning. No retries anywhere. On the fake, every defect failed the same cases on one worker and on four. |
| Easy to understand | 5 | Case IDs read as the page asked for, such as `page-size-past-the-last-wallet`. The echo and contract bodies are two and three lines. A contract failure reads `paths > /api/wallet > get > parameters > [1] > schema > default: snapshot has 10, live has 20`. |
| AI-native | 5 | Rescored 4 in the first follow-up and 5 in the second. Scored on what one ticket can show. A probe settled the facts before any test was written, and the tests were red before the framework code existed. The qa-engineer ran the tests against a fake simulator with 49 injected defects and listed what each test would still pass on. The guardian found a token leak that the probe, both agents and I had missed; it was proven offline before the fix and after. Reading `/health`'s uptime against ticket 07's record showed that its third outage was a restart that wiped the simulator's data (Found along the way). |

#### Guardian verdict

One review of the whole change, sorted into blocking findings and nits and asked to name, for each test, the broken behaviour that would still pass it. Then one check of the fix alone. Both verdicts are quoted in part; the table lists every finding.

```text
VERDICT: CHANGES NEEDED

One blocking finding: a failed parse of `/init` would print part of the access token in the reports. No test's purpose is defeated, and the contract assertion is sound: it cannot pass on a real difference or fail with an empty list. Tooling is clean.

No item defeats a test's purpose. All are limits to record.

Tooling
- `uv run ruff check`: `All checks passed!`
- `uv run ruff format --check`: `56 files already formatted`
- `uv run mypy`: `Success: no issues found in 26 source files`
```

```text
VERDICT: PASS

All five edits hold. Nothing blocks; two optional wording nits are at the end and need no further review.

Violations
- None in the lines in scope.

Judgement calls
- None.

Tooling
- Clean.
```

| Finding | Class | Outcome |
|---|---|---|
| 1. pydantic's `ValidationError` quotes its input, so a `/init` body without `expiry` printed the token's first characters (Tokens stay in memory). | Blocking | Fixed as the guardian wrote it: `Account` hides its input in validation errors. Proven offline before and after. |
| 2. `Echo.request_payload`; the suite's word is "body" (One word per concept). | Nit | Fixed: `request_body`, with the wire name as its alias. |
| 3. `read_text()` on the snapshot named no encoding. | Nit | Fixed: `encoding="utf-8"`. |
| 4. The count's comment hid what the check cannot show. | Nit | Fixed as the guardian wrote it. |
| 5. The contract failure's first line carries no count of differences. | Nit | Open (nit 1). |
| 6. `with_token(<account>.access_token)` appears twice in `tests/conftest.py`. | Nit | Left, as the guardian advised (open nit 2). |
| 7. `health` and `openapi_spec` have no verb, beside `get_wallet` and `get_quote`. | Nit | Left, as the guardian advised (open nit 3). |
| 8. A live spec whose root is not an object would print a line with no location. | Nit | Left, as the guardian advised (open nit 4). |
| 9. `list_wallets`' docstring omits that an unsent page size means the simulator's default of 10. | Nit | Left, as the guardian advised (open nit 5). |
| 10. Ticket 07's open nit 7 stays open: nothing ties the seven authentication cases to the snapshot's secured operations. | Nit | Out of scope (decision 25); an option for the candidate. |
| 11. Per test, the broken behaviour it would still pass on. | Limit | Recorded under Limits. The guardian judged that none defeats a test's purpose. |
| 12. Second check: the health test's new name dropped "authenticated", and its comment says "moves" where the name says "rises". | Nit | Open (nits 6 and 7); the guardian advised no re-review. |

After the review I renamed the health test, and the second check covered the rename.

#### Decisions

Follow-up 2 removed the health test. Decisions 10 to 12 and 20 describe code that is gone, and decision 16 now covers the spec alone.

The tests

1. **One probe settled the facts before any test was written**: 18 single calls on one fresh account (Evidence).
2. **The echo's expected expiry is `/init`'s**, an earlier response. `Account` and `Echo` both expose `token_expires_at` in UTC, so the test is one equality, exact to the second.
3. **The echo body is one constant with one of each JSON value kind**: a string, an integer, a boolean, a null, a nested object and a list.
4. **The echo body is compared with Python's `==`.** It is the most readable line and catches a dropped, added, reordered or stringified value. It cannot tell `true` from `1` (Limits).
5. **Pagination is one test over seven named `(offset, page_size)` cases.** The expected page is `all_wallets[offset:][:page_size]`, cut from the unpaged list the test reads first. A `None` bound is a parameter not sent.
6. **The seven cases are chosen so that each single fault fails at least two of them.** On the fake an ignored offset fails five, an ignored page size three, the two swapped six, and a page size read as an end index two.
7. **The pagination test requires three wallets** and raises `PreconditionError` otherwise. With fewer, an ignored page size would pass `first-wallet`.
8. **No case sends zero or a negative value.** The spec's README-only list keeps negative values for the README, and a zero page size is debatable behaviour.
9. **`page_size` is the suite's word**, as in the ticket. The wire name `max_count` appears in `api.py` and in one comment that cites the spec's default.
10. **The `Health` model enforces the shape at the API layer**, as `Quote` does a status: a 200 with a missing or malformed field fails there, naming the field and the value. The test body asserts what can be compared with an earlier response: the count rises across one authenticated request, and uptime does not go back.
11. **The count is asserted with `>` and uptime with `>=`.** The count is global and four workers raise it together; in the full run it rose by ten between the two reads. Uptime counts whole seconds, and both reads showed `0 days, 1 hours, 39 minutes, 2 seconds`.
12. **The health test is named for what it proves**, "a request count that rises". Its first name said it "counts an authenticated request", which the test cannot show on a shared counter.
13. **The contract verdict is equality of canonical JSON text; the walk only words the failure.** A bug in the walk can then never pass a changed spec. Text and not Python values, because Python calls `true` and `1` equal.
14. **Each difference is one line: where, and what differs.** An added or removed subtree is named once at its root. A list of scalars, such as `required`, is compared whole; any other list item by item.
15. **The live spec is fetched through the API layer**, so a spec that cannot be fetched fails the test: a 404 raises `ApiError`, and a body that is not JSON raises a decode error.
16. **`/health` and the spec are read with no token**, through `unauthenticated_api`. The snapshot marks both open, and the fake shows the health test fails if `/health` demands one. The contract test creates no account.

The framework

17. **`create_account()` returns an `Account`**, and a new `account` fixture is the account `api` authenticates as. The glossary's account has "its own access token"; the model adds the token's expiry.
18. **`Account` keeps the token out of its repr and out of validation errors.** The second is the guardian's blocking finding.
19. **`Echo` accepts only the zone-less time the simulator sends** and reads it as UTC. A time with a zone fails in the model naming the field, so a change of format shows as a failure.
20. **`Health` accepts singular unit words in the uptime and any unit word in the size.** Only `1 hours` and `MB` have been seen, and a restart or growth must not fail the check falsely.
21. **The contract assertion lives in `assertions.py`.** The layout table has no other home for it, and this ticket does not change the standards.

Process

22. **One guardian review, then a check of the fix alone** (PASS). The agents ran no guardian reviews of their own.
23. **I made the edits after the review myself**: the blocking fix, three nits and the rename. Each was checked by an offline proof, the commit-time checks and a rerun of the fake.
24. **The fake simulator is a scratch file, not part of the suite.** The spec says no test mocks the simulator; the fake only shows that the tests can fail.
25. **Ticket 07's open nit 7 is out of scope.** The contract test does not need the authentication cases tied to the snapshot's secured operations. It remains an option (For the candidate).
26. **No ADR and no `research-team` call.** Nothing here is hard to reverse.

#### Limits

What each test would still pass on, from the guardian's review and the qa-engineer's list. The guardian and the qa-engineer each judged that none defeats a test's purpose.

- **All four** (three since follow-up 2): any 2xx counts as success, because the API layer raises only on a non-2xx. "Returns 200" is asserted as "returns 2xx".
- **Echo:**
  - An expiry computed as 24 hours from now, or read from another token made in the same second. It passes whenever `/init` and `/echo` share a clock second, which is most runs; the rest go red. The fix is a token aged a second, which needs a wait (For the candidate).
  - `true` echoed as `1`, or `42` as `42.0`: Python holds them equal.
  - Bodies that are not objects, which the spec allows.
  - The other way: a correct expiry sent with a zone, such as `...Z`, would fail in the model.
- **Pagination:**
  - A stable order other than by ID. The spec states none.
  - A default page size other than 10 but at least 3, and any fault that needs more than three wallets to show.
  - A zero, negative or non-integer value.
  - A wrong unpaged list fails as a `PreconditionError`, so it is red but filed as a broken test.
- **Health** (the test was removed in follow-up 2):
  - A count that misses this test's own request while other workers' requests raise it, and a count that also counts `/health`, `/init` or a 401. On a shared global counter no assertion can separate these; run alone, the test catches the first.
  - A frozen uptime, or one that jumps. Only a falling one fails.
  - Any well-formed database size, such as `0 XB`. No expected value exists.
  - The count sent as a JSON string: pydantic reads `"2085"` as 2085 (open nit 8).
  - A simulator restart between the two reads would fail the test as an unexpected failure.
  - Found in the follow-up, and not a limit but a fault: a health read sometimes returns 500 while an account is being created, and the test failed on it in two of the three full runs so far.
- **Contract:**
  - The spec is the document, not the behaviour: an endpoint that changes while `/openapi.json` stays the same passes.
  - Differences JSON parsing erases: key order, whitespace, `0.0` against `0.00`.
  - The other way: a reordered `required` list, or `10` served as `10.0`, fails. Both are deliberate for an exact snapshot.
  - One parameter inserted at the head of a `parameters` list reads as every later index changed.

#### Found along the way

Ticket 07's third outage was a restart that wiped the simulator's data. `/health` reported an uptime of 57 minutes 56 seconds at 23:04:30 UTC, so the backend started at 22:06:34, six seconds after that outage's first 502 at 22:06:28. Wallet IDs had reached 2684 by then; the run saved at 22:56 saw IDs 721 to 864, and the probe's account got 865 to 867. Ticket 07's record says the simulator "kept its data through each one", which holds for the first two outages only.

A test in flight across such a restart would next see a 401 or a 404, because its token and wallets are gone; this is inferred from the wallet IDs, not observed. The run summary would count that as unexpected, not as simulator unavailable.

Since the follow-up, ticket 07's record and the spec's simulator facts say so.

#### Evidence

The health rows below, in the probe's table and the fake's, describe a test that follow-up 2 removed.

Probe (technical PM, one fresh account, 18 single calls, at 23:04 UTC).

| Request | Result |
|---|---|
| `GET /health`, no token | 200 `{"uptime":"0 days, 0 hours, 57 minutes, 56 seconds","approximate_db_size":"1.25 MB","total_authenticated_requests":2085}` |
| `GET /init` | `access_token` of 64 characters, `token_type` `bearer`, `expiry` 1796079870: epoch seconds, 24 hours ahead |
| `POST /echo` with a nested object | `auth_token_expiry_time` `2026-11-30 23:04:30`, the same instant in UTC; `request_payload` equal to the object sent |
| `GET /api/wallet` | Three wallets in ID order: ETH 865, TRX 866, USDT 867 |
| The same with `offset` and `max_count` as 0,1; 1,1; 1,2; 2,10; 3,1 | Wallets 865; 866; 866 and 867; 867; none. Each wallet equalled the unpaged list's |
| `max_count=0`; `offset=1` alone; `max_count=2` alone | None; 866 and 867; 865 and 866 |
| The request count, read after each step | 2085 before; 2085 after `/init`; 2086 after `/echo`; 2095 after nine wallet reads; 2095 after a 401 |
| `GET /openapi.json`, no token | 200, 14,718 bytes; equal to the snapshot, which is the same JSON with sorted keys and an indent of 2 |

Red first (qa-engineer), with the two test files written and no framework code changed:

- mypy: `Found 10 errors in 2 files`, each naming a missing name or signature: `require_wallet_count`, `Account`, `assert_spec_matches_snapshot`, `health`, `openapi_spec`, the `offset` and `page_size` arguments, and the two fields of the echo.
- One run of the two files: `ImportError: cannot import name 'require_wallet_count'` and `... 'assert_spec_matches_snapshot'` at collection, `2 errors in 0.73s`. No request was made.

Green (engineer), one live run of the two files: `10 passed in 3.52s`, then `0 failed. Unexpected failures: 0`.

Five live runs back to back (qa-engineer), the two files on four workers:

| Run | Result | Slowest call |
|---|---|---|
| 1 | `10 passed in 3.68s` | `/health`, 0.80 s |
| 2 | 10 passed; the terminal line was lost to an output filter, and the count was read from that run's HTML report | `/health`, 0.79 s |
| 3 | `10 passed in 2.67s` | `/health`, 0.57 s |
| 4 | `10 passed in 2.99s` | `/health`, 0.85 s |
| 5 | `10 passed in 2.67s` | `/health`, 0.65 s |

The fake simulator (qa-engineer; rerun by the technical PM on the final tree; no call to the real simulator). With no defect all ten cases pass, on one worker and on four. With one defect at a time, the failing cases were the same in both modes:

| Defect | Cases that failed |
|---|---|
| Echo: a fixed expiry; the expiry one hour off | echo |
| Echo: the expiry as ISO with `Z`; as an epoch integer | echo, in the model |
| Echo: an empty body; one key dropped; one key added; numbers as strings; the list reversed; the body as a JSON string | echo |
| Echo: `true` as `1`; integers as floats | none (Limits) |
| Echo: an expiry 24 hours from the echo; the latest token's expiry | none (Limits) |
| Pages: the offset ignored | 5 of 7 |
| Pages: the page size ignored | 3 |
| Pages: the two swapped whenever sent | 6, all but `second-wallet` |
| Pages: the offset counted from one; the offset plus one | 5 each |
| Pages: reverse order on paged reads only | 5 |
| Pages: the page size read as an end index | 2 |
| Pages: an account with two wallets | all 7, as `PreconditionError` |
| Pages: reverse order on every read | none (Limits) |
| Health: `{}`; any one field missing; an uptime of `banana`; a size with no unit; a negative count | health, in the model |
| Health: a frozen count; a count that falls; an uptime that goes back; `/health` demanding a token | health |
| Health: a frozen uptime; an uptime that jumps a day; the count as a string; a count of unauthenticated reads only | none (Limits) |
| Spec: a 404; `{}`; a body that is not JSON | contract |
| Spec: a changed default; an added path; a removed property; `false` as `0`; `10` as `10.0`; a reordered `required` | contract, each named |
| Spec: object keys reordered | none, correctly |

Failure lines from those runs:

- `PreconditionError: Test precondition not met: the account holds 2 wallets; the test needs 3`
- `AssertionError: assert 2000 > 2000`
- `uptime  Value error, expected an uptime such as '0 days, 0 hours, 57 minutes, 56 seconds' [type=value_error, input_value='banana', input_type=str]`
- `ApiError: GET /openapi.json returned 404: {"detail": "Not Found"}`
- `paths > /api/wallet > get > parameters > [0] > required: snapshot has false, live has 0`

Offline proof of the contract assertion (engineer, scratch script, on deep copies of the snapshot). An identical copy passes, and so does a copy with every object's keys reversed. A copy with eight changes at once fails with:

```text
The live OpenAPI spec differs from the snapshot:
components > schemas > AccountMethod > properties > display: only in the snapshot
components > schemas > AccountMethod > properties > id > exclusiveMinimum: snapshot has 0.0, live has 0
components > schemas > AccountMethod > required: snapshot has ["id","display"], live has ["id"]
info: only in the snapshot
paths > /api/v2/quote: only in the live spec
paths > /api/wallet > get > parameters > [0] > required: snapshot has false, live has 0
paths > /api/wallet > get > parameters > [1] > schema > default: snapshot has 10, live has 20
paths > /api/wallet > get > parameters > [2]: only in the live spec
```

Each of the eight changes alone also fails, with its own line.

Offline proof of the token fix (technical PM, scratch script, a made-up token). Before: `Field required [type=missing, input_value={'access_token': '3f9a2c1... 'token_type': 'bearer'}, input_type=dict]`. After: `Field required [type=missing]`, for an `expiry` missing or renamed, and the model still reports `frozen=True` and `extra='ignore'`.

Final tree, live (technical PM). This is the final tree of 29 November; follow-up 2's Evidence holds the tree as it stands:

- `uv run pre-commit run --all-files`: all five checks pass.
- `uv run pytest`, once, at 23:45:18 UTC: `6 failed, 46 passed in 34.00s`, then `6 failed: known defects BUG-01, BUG-02, BUG-03, BUG-04, BUG-05, BUG-06. Unexpected failures: 0`, exit code 1. No 5xx.
- Allure, that run: all ten new cases `passed`, bodies 0.14 to 0.82 s, median 0.28 s. The health test read a count of 2399, then 2409.
- Pull request mode, collected without running: `46/52 tests collected (6 deselected)`. That collection overwrote `reports/`; the figures above were read before it.

Simulator use for the whole ticket: the probe (18 calls), the engineer's one run of the two files (28 calls), the qa-engineer's five runs (140 calls) and one full run. The fake's runs and both guardian reviews made none. This is the count before the follow-up, which added 60 probe calls and the main session's runs.

#### How the agents did the work

| Dispatch | Agent | Work | Result |
|---|---|---|---|
| — | technical PM | The probe; the decisions the briefs carried | The table above |
| A | qa-engineer | The two test files, red | Ten mypy errors and two `ImportError`s, all for names not yet built |
| B | engineer | Three models, five API methods added or changed, two assertions, two fixtures; two offline proofs | `10 passed`; all checks pass; three points for me |
| C | qa-engineer | Readability; five runs; the fake simulator with 49 defects | Two comment edits; five identical runs; 39 defects caught; the list of what each test passes on |
| D | guardian | The whole change | CHANGES NEEDED: one blocking, nine nits, the limits |
| — | technical PM | The blocking fix, three nits and the rename; the token proof; the fake rerun | All checks pass; the same 39 defects caught |
| E | guardian | The fix only | PASS; two optional nits |
| — | technical PM | The gate | All checks pass; `6 failed, 46 passed in 34.00s` |

The agents returned no `QUESTION`. The engineer raised three points: the `==` gap in the echo test (decision 4), `Echo` rejecting a time with a zone (decision 19), and the line with no location (open nit 4). The qa-engineer's two edits in dispatch C: the echo body's comment said an echo that "converts" a value fails, which `==` cannot promise, and now says "drops or stringifies"; the slice comment now names the defaults it relies on. The block-cd hook stopped one command of the qa-engineer's that began with `cd`; it reran the command without it. Nothing was committed by any agent.

#### Open nits, for the candidate to accept or drop

1. **The contract failure's first line carries no count** (guardian). pytest's summary shows only that line. Its wording: `The live OpenAPI spec differs from the snapshot (3 differences):`.
2. **`with_token(<account>.access_token)` appears twice in `tests/conftest.py`** (guardian, who advised leaving it).
3. **`health()` and `openapi_spec()` sit beside `get_wallet()` and `get_quote()`** (guardian, who advised leaving them). Since follow-up 2 this is `openapi_spec()` alone.
4. **A live spec whose root is not an object** would print a first difference with no location and the whole snapshot (guardian, engineer).
5. **`list_wallets`' docstring** says "in ID order", which no test asserts, and omits that an unsent page size means the simulator's default of 10 (guardian).
6. **The health test's name dropped "authenticated"** (guardian's second check). Its wording: `test_health_reports_uptime_and_database_size_and_an_authenticated_request_count_that_rises`. Closed in follow-up 2: the test is removed.
7. **The count's comment says "moves"; the name says "rises"** (guardian's second check). Closed in follow-up 2: the test is removed.
8. **`Health.authenticated_requests` reads `"2085"` as 2085** (qa-engineer, guardian). `strict=True` on the field rejects it; `Wallet.id` is read the same lax way. Closed in follow-up 2: the model is removed.
9. **A 2xx body that is not JSON raises a bare `JSONDecodeError`** from `_request`, naming neither the endpoint nor the body (qa-engineer). It predates this ticket and still fails the test.
10. **`_UPTIME_PATTERN` is a compiled pattern and `_DATABASE_SIZE_PATTERN` a string** (qa-engineer). pydantic's `pattern` needs the string. Closed in follow-up 2: both are removed.
11. **The slice comment in the pagination test names `max_count`**, the wire name, where the suite's word is page size.

The open nits of tickets 03 to 07 are untouched.

#### Proposals for the spec and `CODING_STANDARDS.md`

Not made; both are the candidate's.

- **Spec, Models:** name `Account`, `Echo` and `Health` beside `Wallet` and `Quote`. Since follow-up 2: `Account` and `Echo`; `Health` is removed.
- **Spec, simulator facts:**
  - `/init`'s `expiry` is epoch seconds, and `/echo` renders the same instant in UTC with no zone.
  - A wallet page is the slice of the account's wallets, in ID order, that `offset` and `max_count` select.
  - `/health` needs no token; its count rises by one per authenticated request and not for `/init`, `/health` or a 401.
  - The simulator's third outage on 29 November was a restart that wiped its data. (Made in the follow-up, on the main session's instruction.)
- **Standards, Code, beside "Tokens stay in memory":** "A model whose input holds a token hides its input in validation errors."
- **Standards, Code:** "A text file is read and written with its encoding named." (guardian)
- **Standards, Tests:** "A failure's first line carries its finding or a count of them." (guardian)
- **Standards, Code:** "An API method's name starts with its verb." (guardian)

#### Notes for later tickets

- Ticket 10: a simulator restart wipes every account, so a run in flight across one would show 401s and 404s under `Unexpected failures`, beside any `Simulator unavailable` (inferred, not observed).
- Ticket 11 (51 tests since follow-up 2): the suite is 52 tests and 34 s on four workers. The ten new cases add 28 calls to ticket 07's count of about 385.
- Ticket 12 (superseded by follow-up 2's note): user stories 23, 54 and 55 map to the four test names here. For the README: negative pagination values are accepted and untested (the spec's README-only list); the health count's limit on a shared simulator; and how to refresh the snapshot. `python3 -m json.tool --sort-keys --indent 2` reproduces the snapshot's format byte for byte, checked offline on the snapshot itself.
- Ticket 13: a contract failure's message opens `The live OpenAPI spec differs from the snapshot:` and lists one difference per line, which `/triage-ci` can quote.
- Ticket 14: the test-drafting skill can read the snapshot through the `openapi_snapshot` fixture's path, `tests/openapi.snapshot.json`.

#### For the candidate

1. **Commit when ready.** Nothing is committed. Superseded in the first follow-up and restored by the second.
2. **Decide the echo test's same-second limit.** Repriced in the first follow-up; the fix that polls `/health` is dropped in the second, and the limit stays. The test cannot tell the token's expiry from one computed 24 hours from the echo, unless a clock second passes between `/init` and `/echo`. Closing it means waiting until the token is a second old, by polling `/health`'s uptime: about 2 s and four or five more calls. The qa-engineer and I would leave it as a recorded limit.
3. **Decide whether to correct ticket 07's record and the spec** for the restart that wiped the simulator's data. Decided and done in the follow-up.
4. **Ticket 07's open nit 7 is still an option**: a test that fails when the seven authentication cases and the snapshot's bearer-secured operations differ. The `openapi_snapshot` fixture now exists for it.
5. **Be ready for five questions.**
   - "Does the health test prove your request was counted?" Decision 12 and Limits. The test is removed; see follow-up 2.
   - "Why compare the spec as JSON text and not with `==`?" Decision 13.
   - "What would the contract test miss?" Limits.
   - "Would these tests catch a real fault?" The fake's table.
   - "How did a token nearly reach a report?" The guardian's first finding and the offline proof.

### Follow-up: `/health` sometimes returns 500 while an account is being created, 2026-11-30

Closed by follow-up 2, below: the candidate chose option 4, and the health test is removed. As written at the time: the ticket is not done. `GET /health` sometimes returns 500 while an account is being created: in 3 of 16 probe rounds that paired the two. The health test failed on that 500 in two of the three full runs so far. Neither trigger tried hits every time, and the session's permission check refused the probe that would have measured how often one does. So no known defect is filed and no code changed in this follow-up. What the suite does about it is the candidate's choice; the options are below.

The main session found the failure and relayed the candidate's authorisation for a bounded probe: under 100 calls, each probe stopping at its first 500. I made 60.

#### What was seen

- **Three full runs on the same code.** Mine: `6 failed, 46 passed in 34.00s`. The main session reported two more, each `7 failed, 45 passed` with `Unexpected failures: 1`; the second took 33.75 s and its output is kept. The extra failure was the health test at its first read: `ApiError: GET /health returned 500: Internal Server Error`.
- **Run alone, the health test passed**, as the main session reported (`1 passed in 1.37s`).
- **The 500 is the simulator's own answer**: the body is `Internal Server Error` and the header `server: uvicorn`. The load balancer's page is HTML.
- **The second failing run, read from its Allure results.** The failed read ran from 14.806 to 15.131 s into the run. Two `GET /init` calls from other workers ran from 14.811 to 15.130 and 15.131 s: 319 and 320 ms, against 133 to 193 ms for the seven other creations near them. The nearest settlement was two seconds earlier.
- **Health reads with no account creation beside them did not fail in 52 reads**: twelve in sequence and 40 over four connections, as the main session reported.

#### The probes

Each used its own connections, warmed with one call apiece, and stopped at its first 500. Times are UTC, from 23:59 on 29 November.

| # | Started | What a round sent | Rounds | Result | Calls |
|---|---|---|---|---|---|
| 1 | 23:59:05 | One health read and two account creations at the same instant | 1 | Health 500 after 695 ms. The creations returned 200 after 241 and 1053 ms | 6 |
| 2 | 23:59:16 | One health read and one account creation at the same instant | 1 | Health 500 after 188 ms. The creation returned 200 after 189 ms | 4 |
| 3 | 23:59:34 | Control: one health read and one authenticated wallet read at the same instant | 5 | No 500. The wallet read took 0.45 to 4.26 s, against 138 to 197 ms for the 14 wallet reads near the failure in the second failing run | 12 |
| 4 to 6 | 00:02:43 | As probe 2, three times | 12 | No 500. After each probe's first round, health took 295 to 394 ms, median 302, and the creation 133 to 211 ms | 30 |
| 7 | 00:04:32 | One health read while one connection creates accounts back to back | 2 | Round 1: no 500. Round 2: health 500 after 385 ms; the second creation, sent at 188 ms, returned 200 at 385 ms | 8 |
| 8 | not run | Health reads back to back beside account creation back to back, capped at 20 calls | none | Refused by the session's permission check. Nothing ran | 0 |

60 calls in all. The two triggers tried hit in 2 of 14 rounds, with both calls sent together, and in 1 of 2, with accounts created back to back: 3 of 16.

#### What the evidence says

- **The 500 goes with an account creation in flight**: 3 of 16 paired rounds, against 0 of 52 health reads with none beside them and 0 of 5 control rounds beside a wallet read.
- **Each of the four 500s whose timing is known had an account creation in flight.** Three were arranged by probes; the full run's was found. The first failing run's results were not kept. In three of the four, the 500 and a creation's 200 came back within a millisecond of each other: the second failing run, probe 2 and probe 7. Probe 1 is the exception.
- **Sending the two at the same instant mostly misses**: 2 hits in 14 rounds, both within 12 seconds of each other. The simulator was slow in that minute: probe 2's second warm-up, a 401 on a new connection, took 3.7 s against 0.40 to 0.53 s in probes 4 to 7.
- **A likely reading, not proven from outside:** the health read and the account creation conflict over a lock in the simulator's database, the read loses, and the creation finishes as the read fails.
- **Not known:**
  - How often a given trigger hits. Probe 8 was the measurement.
  - Whether a quote request or an acceptance beside a health read fails it too.
  - Whether the slow wallet reads of probe 3 were the health read's doing or other load on the simulator in that minute.

#### Why no known defect is filed

- **Spec check 2 asks for five reproductions before a defect gets its test.** Three were made on purpose; the two in full runs were not.
- **A known-defect test must fail on every run.** The two triggers tried hit in 2 of 14 rounds and 1 of 2, so a test needs many rounds to be sure of one hit, and the number cannot be chosen without the hit rate. A known-defect test that passes by chance reports a fixed defect.
- **The refused probe is that measurement.** A test that sent the same traffic on every run would work around the refusal, so I did not write one.
- **A test would need both calls in flight together.** Every timed 500 overlapped an account creation, which sequential calls cannot arrange. The spec asks for sequential accepts in BUG-01 and BUG-02, where the window is five seconds; here a test would use two threads. That is a decision to record when the test is written.
- **The bug ID is not settled.** The main session called it BUG-07. Tickets 09 and 12 already name BUG-07 for the inverted price, so whichever is filed second takes BUG-08 and those lines change. Settled in follow-up 2: the 500 gets no bug ID.

#### Options, for the candidate

1. **Measure, then file the defect with one health test.** Allow the refused probe, capped at 20 calls a run; a rate needs two or three runs. If account creation back to back fails a health read often enough, one known-defect test replaces the smoke health test: it reads `/health` while accounts are created back to back, up to a fixed number of reads, and asserts that every read answers with its three fields. It is red unless every read misses, and the measurement sets how many reads make that rare enough. It needs no retry and no lock, and it is the only place the suite reads `/health`. This is my pick.
2. **A bounded re-read in the smoke test, citing this follow-up.** About six lines. A run then fails only if every re-read meets the 500; how often is not known. It is a retry, so it changes spec lines 120 and 179 and the scorecard's "no retries anywhere", and the 500 has no test of its own.
3. **A cross-worker lock** held by each account creation and by the health reads. No retry. It needs a new dependency (`filelock`), makes account creation run one at a time, and covers neither anyone else's traffic on the simulator nor a trigger not yet seen.
4. **Remove the health test** and record the 500 as a finding without a test. No run reads `/health`, and criterion 3 is dropped.
5. **Leave it.** Two of the three full runs so far ended with one unexpected failure.

Decided on 2026-11-30: option 4. Follow-up 2 records it.

#### The echo test's same-second limit

Still a recorded limit. The fix I priced polls `/health` until the token is a second old, and each health read is now another chance of the 500, so that fix would give the echo test the health test's fault. A fix that avoids `/health` exists at about the same price: request quotes until one's `dateCreated`, which the simulator stamps in whole seconds, is later than the token's creation second.

#### Scorecard, rescored

| Criterion | Was | Now | Evidence |
|---|---|---|---|
| Correctness | 5 | 3 | Two of the three full runs so far end with a failure that is no documented known defect. |
| Code quality | 5 | 5 | No code changed. The guardian's PASS on the code stands, and its review of this follow-up's documents is below. |
| Testing principles | 5 | 4 | The health test can fail in parallel: a read that overlaps another worker's account creation sometimes returns 500. |
| Approach | 5 | 4 | Reading `/health` beside three other workers was the wrong structure. When it fails is recorded, and why is a likely reading; its replacement is not chosen. |
| Clean | 5 | 5 | Unchanged. |
| Fast | 5 | 5 | Unchanged. |
| Reliable | 5 | 2 | Three full runs: one clean, two with `Unexpected failures: 1`. |
| Easy to understand | 5 | 5 | Unchanged. |
| AI-native | 5 | 4 | My gate was one full run, and the qa-engineer's five runs covered only the two new files, so the health test ran beside the suite's account creations once before I called the ticket done. The main session's two runs caught it. |

Five scores are below 5, so the ticket does not pass. Rescored again in follow-up 2.

#### Decisions

1. **Read the failing run before probing.** Its Allure results showed two account creations in flight with the failed read and no settlement near it, which chose the first probe. The first failing run's results had been overwritten.
2. **Start with the trigger the run showed, then the smallest one, then a control.** Probes 1 to 3 cost 22 calls.
3. **Count a miss as evidence.** Twelve rounds without a 500 showed that sending the two calls together is not a reliable trigger: 2 hits in 14 rounds. That led to probe 7.
4. **Stop at the refusal.** The permission check refused probe 8. I did not rephrase it, split it or send its traffic another way.
5. **File nothing.** The reasons are above. `BUGS.md`, the spec's defect table and the tests are unchanged.
6. **No further full run.** The code is as it was for the three runs above, and a fourth would only sample the same luck.
7. **The restart correction is made**, on the main session's instruction: one line reworded and one paragraph added in ticket 07's record, and one sentence reworded and two added in the spec's simulator facts.
8. **`Status: needs-info`**, and criteria 3 and 5 are unticked until the candidate chooses.

#### Guardian verdict

One review of this follow-up's three documents, asked to check each figure against the raw probe outputs and to name every conclusion stronger than its evidence. Then one check of the fix alone. Both verdicts are quoted in part; the table lists every finding.

```text
VERDICT: CHANGES NEEDED

The probe table, the call counts and the restart arithmetic match their sources, and nothing presents the 500 as a filed known defect. Ten findings block, chiefly a wrong score count, an unmarked "Commit when ready", a guardian section that does not exist, a BUG-07 collision with tickets 09 and 12, and wording that states as a rule what happened in 3 of 16 rounds.

Tooling
- `ruff check`: `All checks passed!`
- `ruff format --check`: `56 files already formatted`
- `mypy`: `Success: no issues found in 26 source files`
```

```text
VERDICT: PASS

All ten blocking fixes hold, the further fixes hold, and the fixes introduced no wrong figure. Every figure in the rewritten follow-up matches `probe_outputs.txt` and `t08_verify2.txt`. Six optional nits follow for the candidate's list; none needs a re-review.

Violations
- None in the lines in scope.

Tooling
- `uv run ruff check`: `All checks passed!`
- `uv run ruff format --check`: `56 files already formatted`
- `uv run mypy`: `Success: no issues found in 26 source files`
```

| Finding | Class | Outcome |
|---|---|---|
| 1. The record said four scores are below 5; the table lowers five. | Blocking | Fixed, in both places. |
| 2. "Commit when ready" stood unmarked in the first record. | Blocking | Fixed: marked as superseded. |
| 3. The rescored table promised a guardian section that did not exist. | Blocking | Fixed: this section. |
| 4. "BUG-07" collides with tickets 09 and 12, which name it for the inverted price. | Blocking | Fixed: the follow-up files under no ID and says why. |
| 5. The spec's "one to four seconds each" stood beside a third outage of at least six. | Blocking | Fixed in the spec and in ticket 07's correction. |
| 6. "320 ms each against a usual 135 to 195 ms". | Blocking | Fixed to the measured figures. |
| 7. A proposal said "each time with an account creation in flight". | Blocking | Fixed: "in each of the four whose timing is known". |
| 8. "Is not the trigger". | Blocking | Fixed: "is not a reliable trigger: 2 hits in 14 rounds". |
| 9. "20 to 40 calls" for a probe capped at 20. | Blocking | Fixed. |
| 10. Four statements gave as a rule what happened in some rounds or runs, among them this follow-up's first heading. | Blocking | Fixed to the counts. |
| 11. Eight more conclusions worded past their evidence, and nine nits on figures and wording. | Nit | Fixed with the blocking ones, as the guardian wrote them. |
| 12. Three figures come from the main session and are in neither source file. | Remark | Each now reads "as the main session reported". |
| 13. Second check: six wordings in this file and ticket 07. | Nit | Open (nits 12 to 17); the guardian advised no re-review. |

#### Open nits added

From the guardian's second check. None was applied in this follow-up, so its record matched what the guardian passed. Follow-up 2 fixed 12, 15, 16 and 17, and its removal of the health test made 13 and 14 moot.

12. **Ticket 07 still says the backend "drops out for one to four seconds"** 28 lines above its correction, and the correction says "This line first read" where "The line above first read" is meant.
13. **"Whichever is filed second takes BUG-08 and those lines change"** reads as if the lines change either way. They change only if the second one filed is the inverted price.
14. **"The ten-run stability check will meet the health failure"** is a forecast. "Is likely to, as two of the three full runs so far did" is what the evidence supports.
15. **"Against about 0.4 s"** for a warm-up call; the source gives 0.40 to 0.53 s in probes 4 to 7.
16. **"For wallet reads in the second failing run"**; the source is the 14 wallet reads near the failure.
17. **The first record's note for ticket 10 says a run across a restart "shows 401s and 404s"**, which this file and the spec now mark as inferred.

#### What changed in this follow-up

- `docs/spec/trading-api-test-suite/spec.md`: the simulator facts give each outage's length and say the third was a restart that wiped the simulator's data.
- `docs/spec/trading-api-test-suite/issues/07-security.md`: the same correction, beside the line it corrects.
- This file: status, two criteria unticked, the notes in the first record, and this follow-up.

No code, test, `BUGS.md` or standards file changed.

#### Notes for later tickets

Moot since follow-up 2, whose notes replace these.

- Tickets 09 and 12: both name BUG-07 for the inverted price. If the `/health` 500 is filed first, those lines change.
- Ticket 10: until the candidate chooses, a pull-request run can fail on the health test with nothing wrong in the change.
- Ticket 11: the ten-run stability check will meet the health failure. Choose before running it.

#### Proposals

Not made.

- **`.claude/agents/qa-engineer.md`, Flakiness:** "A test that reads state every account shares, such as `/health`, is run five times inside the full suite, not on its own files."
- **`.claude/agents/technical-pm.md`, Gate:** "When a ticket adds a test that reads shared state, the gate is two full runs."
- **Spec, simulator facts, once the candidate has chosen (made in follow-up 2, in fuller words):** "`GET /health` returned 500 five times on 29 and 30 November, with an account creation in flight in each of the four whose timing is known."
- **Standards, Comments (guardian):** "A record gives a count as a count: '3 of 16 rounds', not 'when' or 'about'."

#### For the candidate

1. **Choose one of the five options.** Option 1 needs you to allow the refused probe, or to run it yourself. Decided: option 4.
2. **Do not commit this ticket as done.** The health test failed in two of the three full runs so far. Superseded by follow-up 2.
3. **Consider telling BVNK**, with ticket 07's outages: a health endpoint that sometimes fails while accounts are created is a finding whether or not it gets a test.

### Follow-up 2: the health test is removed, 2026-11-30

The candidate decided, in their words: "Remove health test". The health test and the framework code only it called are gone, criterion 3 is dropped, and the `/health` 500 is recorded as a finding with no test. A full run on the final tree ends `6 failed, 45 passed in 36.54s`, then `6 failed: known defects BUG-01, BUG-02, BUG-03, BUG-04, BUG-05, BUG-06. Unexpected failures: 0`. The guardian's final verdict is PASS, all nine scores are 5, and the ticket is done. The whole change is uncommitted; the commit is the candidate's to make.

#### What changed

- `tests/test_smoke.py`: the health test is removed. Two tests with eight cases remain.
- `src/bvnk_api/api.py`: `TradingApi.health()` and its path constant are removed.
- `src/bvnk_api/models.py`: the `Health` model, `_parse_uptime`, the two patterns and the two imports only they used are removed.
- `docs/spec/trading-api-test-suite/spec.md`: the test list no longer names health under smoke; the simulator facts and the README-only list record the 500.
- `docs/spec/trading-api-test-suite/issues/07-security.md`: two wordings from the last guardian check.
- This file: criterion 3 marked dropped, the status, the marks on superseded lines, and this follow-up.

`BUGS.md`, the other tickets, `CODING_STANDARDS.md` and the glossary are unchanged.

#### Where the finding is recorded

- **The spec's simulator facts** hold the evidence: 3 of 16 probe rounds, none of 52 health reads with no account creation beside them, none of 5 rounds beside a wallet read, and the timing in the one failing full run whose calls were kept.
- **The spec's README-only list** names it in one line. Ticket 12's criterion on minor issues lists them by name and does not name this one; the note for ticket 12 below asks for it.
- **This file's first follow-up** holds the probes, round by round.
- **Criterion 3's line** gives the reason it was dropped.

#### Decisions

1. **The health test is removed with the code only it called**: `TradingApi.health()`, `_HEALTH_PATH`, the `Health` model, `_parse_uptime`, its two patterns and two imports. Nothing else called them.
2. **The 500 gets no entry in `BUGS.md` and no bug ID.** The glossary's known defect is "recorded with a bug ID and tested for the correct behaviour", and the register opens by saying each defect has a test. This finding has no test and no trigger that hits every time. An entry would also make the register disagree with the run summary, which names known defects from their failed tests, and with the spec, whose Solution and user story 6 count six defects, each with a test. The standards rule out the only test it could have: a known-defect test "fails until the bug is fixed", and one whose trigger hit in 3 of 16 rounds would pass on a miss. BUG-07 stays free for ticket 09's inverted price.
3. **The evidence goes in the spec's simulator facts**, as counts, and the README-only list points to it.
4. **The spec's test list no longer names health under smoke**, so the spec and the code agree.
5. **Criterion 3 stays unticked and is marked dropped**, with its reason on the line.
6. **The echo test's same-second limit stays a recorded limit.** The fix that polls `/health` is dropped, and no other fix is built.
7. **No test takes the health test's place**, by the candidate's decision.
8. **I made the removal myself.** It is deletions only, checked by the commit-time checks, a full run and the guardian.
9. **One full run**, as the gate allows. It met no outage.
10. **The six nits of the last guardian check are closed here**: four fixed, and two made moot by the removal.

#### Limits

- **`/health` is untested**: neither its report nor the 500. The contract test still fails if the spec's description of `/health` changes.
- **The 500's cause and rate are unknown.** The first follow-up's "Not known" list stands.

#### Evidence

- `uv run pre-commit run --all-files` on the final tree: all five checks pass.
- No Python file in `src/` or `tests/` mentions health or uptime; the snapshot still describes `/health`.
- `uv run pytest`, once, at 00:30:00 UTC: `6 failed, 45 passed in 36.54s`, then `6 failed: known defects BUG-01, BUG-02, BUG-03, BUG-04, BUG-05, BUG-06. Unexpected failures: 0`, exit code 1. No 5xx.
- Allure, that run: 51 tests and 415 calls, none to `/health`. The nine cases of this ticket `passed`, bodies 0.14 to 0.29 s, median 0.28 s.
- The 51 tests that remain gave the same result in all four full runs, three before the removal and one after: 6 known defects failed and 45 passed. Mine of 29 November had 46 passes with the health test. The main session's two, the first by its report, had the health test as their one extra failure.

Simulator use for this follow-up: the one full run. No probe.

#### Scorecard, rescored

| Criterion | Score | Evidence |
|---|---|---|
| Correctness | 5 | Full run on the final tree: `6 failed, 45 passed in 36.54s`, every failure a known defect in `BUGS.md`, `Unexpected failures: 0`. The nine cases that remain pass. Criterion 3 is dropped by the candidate's decision, and the 500 behind it is recorded with its counts. |
| Code quality | 5 | Guardian PASS on the fix after CHANGES NEEDED on the change: the removal was clean, and five lines of this record blocked. All five commit-time checks pass. |
| Testing principles | 5 | The three tests that remain keep their precondition and their expected values from earlier responses and inputs. None reads state that other accounts share. |
| Approach | 5 | The removal has its reason on criterion 3's line, in the spec's simulator facts and in the decisions above. Why the 500 is not in `BUGS.md` is decision 2. |
| Clean | 5 | Three test bodies for nine cases, in 61 lines. The method, the model, the parser, two patterns, a path constant and two imports went with the test, and nothing refers to them. |
| Fast | 5 | The nine cases make 24 calls, the earlier 28 less the health test's 4, and wait on nothing else. |
| Reliable | 5 | Four full runs, three before the removal and one after, gave the same result for the 51 tests that remain. No retries anywhere, and nothing in the suite reads `/health`. |
| Easy to understand | 5 | Names, case IDs and the contract failure's wording are as in the first record. The dropped criterion gives its reason in one line. |
| AI-native | 5 | My first gate missed the health failure and the main session's runs caught it. What followed is on record: the failing run read before any probe, 60 calls of the 100 allowed, a control, a stop at the permission check's refusal, nothing filed that could not be reproduced on demand, and guardian reviews that cut each claim back to its count. Two proposals below would have caught it at the gate. |

All nine are 5.

#### Guardian verdict

One review of this follow-up's change, code and documents, sorted into blocking findings and nits. Then one check of the fix alone. Both verdicts are quoted in part; the table lists every finding.

```text
VERDICT: CHANGES NEEDED

The code removal is clean: nothing dangling or unused, tooling passes, and no rule in `CODING_STANDARDS.md` or `GLOSSARY.md` is broken. Five places in ticket 08's record block under your definition; each is a one-line prose fix.

Violations
- None. No _Avoid_ word names a domain concept in the new text.

Nothing was weakened. None of the code the three tests use was touched or depended on what was removed.

Tooling
- `uv run ruff check`: `All checks passed!`
- `uv run ruff format --check`: `56 files already formatted`
- `uv run mypy`: `Success: no issues found in 26 source files`
```

```text
VERDICT: PASS

All five blocking fixes hold, the applied nits hold, and the fixes introduced no wrong figure or reference. Nothing blocks.

Violations
- None in the lines in scope.

Tooling
- `uv run ruff check`: `All checks passed!`
- `uv run ruff format --check`: `56 files already formatted`
- `uv run mypy`: `Success: no issues found in 26 source files`
```

| Finding | Class | Outcome |
|---|---|---|
| 1. Two references to "spec line 256", which the new spec bullet had moved. | Blocking | Fixed: both name the spec's README-only list. |
| 2. "No name in `src/` or `tests/` mentions health"; the snapshot does. | Blocking | Fixed: "No Python file", and the snapshot is named. |
| 3. Two lines said ticket 12's README carries the finding; its criterion does not name it. | Blocking | Fixed: the note for ticket 12 asks for it. |
| 4. Decision 2 cited a README that does not exist. | Blocking | Fixed: it cites the run summary and the spec. |
| 5. The first record's proposal still named `Health`. | Blocking | Fixed: marked. |
| 6. Six wordings, among them "the suite does not read `/health`" beside ticket 10's planned check, and unmarked counts in the first record. | Nit | Fixed with the blocking ones, as the guardian wrote them. |
| 7. Three wordings the guardian said to leave. | Nit | Open (nits 18 to 20). |
| 8. Whether decision 2's reason holds. | Answer | It holds on each ground: the glossary, the register's opening, the spec and tickets 09 and 12. The rule the guardian offered is added to the decision. |
| 9. Whether the removal weakened the three tests that remain. | Answer | No. Their limits are as the first record lists them. |
| 10. Second check: three wordings. | Nit | Open (nits 21 to 23); the guardian advised no re-review. |

#### Open nits, for the candidate to accept or drop

Still open from the first record: 1 (the contract failure's first line carries no count), 2 (`with_token` twice in `tests/conftest.py`), 3 (`openapi_spec()` has no verb), 4 (a live spec whose root is not an object), 5 (`list_wallets`' docstring), 9 (a 2xx body that is not JSON) and 11 (the slice comment names `max_count`).

Closed by the removal: 6, 7, 8 and 10, which were about the health test and its model.

Closed here from the first follow-up: 12, 15, 16 and 17 are fixed; 13 and 14 are moot.

Added in this follow-up, none applied, so the record matches what the guardian passed:

18. **The spec's "none of 52 health reads"** is the main session's figure and is in no file (guardian).
19. **The first record says "the first follow-up at the end of this file"**; it is no longer at the end (guardian).
20. **The first record says the echo and contract bodies are "two and three lines"**; they are three and two (guardian).
21. **Decision 2 says the spec's "Solution and user story 6 count six defects, each with a test"**; user story 56 is the one that says each has a test (guardian's second check).
22. **Decision 2's "one whose trigger hit in 3 of 16 rounds"** counts two triggers together (guardian's second check).
23. **The note for ticket 10** reads first as "before any test runs"; "its `/health` check comes before any worker creates an account" is clearer (guardian's second check).

#### Proposals

Not made; each is the candidate's.

- **`.claude/agents/qa-engineer.md`, Flakiness:** "A test that reads state every account shares is run five times inside the full suite, not on its own files."
- **`.claude/agents/technical-pm.md`, Gate:** "When a ticket adds a test that reads shared state, the gate is two full runs."
- **Spec, Models:** name `Account` and `Echo` beside `Wallet` and `Quote`.
- **Standards, beside "Tokens stay in memory":** "A model whose input holds a token hides its input in validation errors."
- **Standards (guardian's):** "A text file is read and written with its encoding named."; "A failure's first line carries its finding or a count of them."; "An API method's name starts with its verb."; "A record gives a count as a count: '3 of 16 rounds', not 'when' or 'about'."

#### Notes for later tickets

- Ticket 10: its check of `/health` before any test runs before a worker creates an account, so that run's own load cannot fail it; another run's account creations, or anyone else's, could. Decide whether that check reads a 500 as "simulator unavailable". `TradingApi.health()` is gone, so the check needs its own call.
- Ticket 11: the suite is 51 tests and about 415 calls, and took 36.54 s on four workers.
- Ticket 12: add the `/health` 500 to the README's minor issues, from the spec's README-only list; the ticket's criterion lists the minor issues by name and does not name it. User stories 23, 54 and 55 map to the three test names here. BUG-07 is still free for the inverted price.
- Ticket 14: the drafting skill should not draft a test that reads `/health`; the spec's simulator facts say why.

#### For the candidate

1. **Commit when ready.** Nothing is committed.
2. **Consider telling BVNK**, with ticket 07's outages: a health endpoint that sometimes fails while accounts are created is a finding, test or no test.
3. **The two gate proposals above** are what would have caught this before I called the ticket done.
4. **Be ready for three more questions.**
   - "Why is there no health test?" Criterion 3's line and the spec's simulator facts.
   - "Why is the 500 not in `BUGS.md`?" Decision 2.
   - "Why did you not just retry?" The first follow-up's option 2, and spec line 120.
