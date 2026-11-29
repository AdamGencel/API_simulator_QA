# 03: Known-defect handling, proven on BUG-04

**What to build:** The mechanism that makes a known defect visible and legible: a marker carrying the bug ID, failure messages and report labels that show it, a run summary separating known defects from unexpected failures, and a warning when a known defect starts passing. It is proven end to end on BUG-04, where a negative source amount is quoted and accepting it runs the trade in reverse.

**Blocked by:** 01

**Status:** done

- [x] BUG-04 reproduces in five out of five manual attempts before its test is written.
- [x] A `known_bug` marker taking a bug ID is registered, and unknown markers are rejected.
- [x] A failing known-defect test's message starts with its bug ID, and its Allure result carries the ID as a label.
- [x] Allure categories put failures carrying a bug ID under product defects and every other failure under test defects, verified on a local report.
- [x] Every run ends with one summary line, for example "1 failed: known defects BUG-04. Unexpected failures: 0".
- [x] A known-defect test that passes is reported as a fixed defect whose marker should be removed.
- [x] Deselecting known defects (the pull request mode) runs every other test.
- [x] The BUG-04 test asserts the correct behaviour: the quote request is rejected with 400 or 422, and no quote is created. It fails against today's simulator.
- [x] The known-defect register exists with BUG-04: its ID, steps to reproduce, and impact.
- [x] The best-practices-guardian review passes, and the work lands as one commit.

## Comments

### Technical PM record, 2026-11-29

The ticket passes: every applicable score is 5, and the guardian's verdict is PASS with nothing blocking. A run now ends with the line `1 failed: known defects BUG-04. Unexpected failures: 0`. The one failure is `test_negative_source_amount_is_rejected_without_creating_a_quote`, which asserts the correct behaviour and fails with a message that carries its bug ID. The three required trades still pass.

The whole change is uncommitted. The last criterion's "lands as one commit" is the candidate's step; its box is ticked so that this file is true once the change lands.

#### Scorecard

| Criterion | Score | Evidence |
|---|---|---|
| Correctness | 5 | Full run: `1 failed, 3 passed in 11.31s`. The failure is BUG-04, reproduced 5 of 5 before its test was written and recorded in `BUGS.md`. The test fails on the 201 the simulator returns and names the quote it created. |
| Code quality | 5 | Guardian PASS, nothing blocking. Seven of its eight nits are fixed and verified; the eighth belongs to ticket 04. The plugin sits in the home the layout table already named. `allurerc.yaml` has no row yet (proposed below). |
| Testing principles | 5 | Precondition first (both wallets ready for 1 ETH, so only the sign is invalid). Outcome: the request is rejected, the account's quotes are unchanged, no wallet moved. Expected values: 400 or 422 from the spec; the quotes and wallets read before the request. Isolation: a fresh account. |
| Approach | 5 | Every choice below has its reason; the ones a reader meets in code carry it there: the classification rule and the mirror comment in `known_defects.py`, the two mypy lines in `pyproject.toml`, the pattern's source in `allurerc.yaml`. |
| Clean | 5 | One plugin of 122 lines, no state outside pytest's own. The bug ID prefix exists once in Python and once in the Allure config, and each names the other; the two files share no language. No dead code. |
| Fast | 5 | The BUG-04 test's body takes 0.31 to 0.43 s: two calls, and it stops at the quote request. No sleep. The full run takes 11.3 s on four workers, set by the trades' settlement. |
| Reliable | 5 | Five runs of the BUG-04 test: the same failure and the same summary line each time; only the quote's ID and its price-driven output amount differ. Four further runs agree. The scratch proofs give identical output on `-n 4` and `-n 0`. No retries. |
| Easy to understand | 5 | The verdict is the run's last line. The failure reads `AssertionError: BUG-04: The quote request created quote <uuid> with source amount -1.00000000 ETH and output amount -12593.335135 TRX; expected a rejection with 400 or 422`. The test body is 21 lines in three blocks. |
| AI-native | 5 | Scored on what one ticket can show. The categories decision came from reading Allure 3.33.0's source, which showed the default report ignores a `categories.json` in the results. The guardian found a path to an INTERNALERROR; the engineer reproduced it before fixing it. Every mechanism below has its output quoted. |

#### Guardian verdict

One review of the whole change, sorted into blocking findings and nits as the candidate asked. Nothing was blocking, so the reviewing stopped there. The fixes made afterwards were verified by rerunning the proofs, not by a second review. The verdict is quoted without its note on what it read and without its nits, which the table lists.

```text
VERDICT: PASS

No blocking finding. For markers applied by decorator I found no miscount, no mislabel and no `-n 4` / `-n 0` difference.

Blocking
- none

Tooling
- clean: `uv run pre-commit run --all-files` passed ruff format, ruff check, mypy, banned patterns and flat tests.
```

| Nit | Outcome |
|---|---|
| The report hook validated the marker a second time. A `known_bug` added after setup (`request.applymarker`) skipped the setup check: malformed, it aborted the run with an INTERNALERROR; valid, it got the prefix but no label. | Fixed: setup validates once and stores the ID on `item.stash`; the report hook reads it. Reproduced before the fix (INTERNALERROR on `-n 4` and `-n 0`); after it both late-marker tests end `2 failed. Unexpected failures: 2`, with no prefix and no label. |
| Every `AssertionError` in a marked test's body is filed under its bug ID, and `SettlementError` is one. | By design here (decision 3). Ticket 04 decides for its tests (Notes for later tickets). |
| Only `allurerc.yaml` said that its matcher depends on the plugin's exception type and prefix. | Fixed: one comment line where the plugin builds the failure. |
| The replacement failure was built with the traceback given twice. | Fixed: `pytest.ExceptionInfo.from_exception(failure)`. The traceback is byte-identical to before. |
| `_run_summary` took the reporter's whole mapping to read three entries. | Fixed: it takes the failed reports, the error count and the passed reports. |
| Names: `_BUG_ID` for a pattern, `k, v`, `named`. | Fixed: `_BUG_ID_PATTERN`, `name, value`, `known_defects_clause`. |
| With `traded=()`, `assert_other_wallets_unchanged` would read "Wallets other than the traded  moved". | Fixed: `Wallets moved: ...` when no wallet traded; unchanged otherwise. Both messages shown on hand-built wallets. |
| `_INVALID_QUOTE_REQUEST_STATUSES` reads as "invalid statuses". | Fixed: `_REJECTION_STATUSES`. |

The qa-engineer's own readability pass changed one name (`magnitude` to `valid_source_amount`) and left three matters of taste alone.

#### Decisions

The mechanism

1. **The plugin is `src/bvnk_api/known_defects.py`, registered in `tests/conftest.py`**, as the layout table says. It registers the marker itself, so the marker and its behaviour have one home. `--strict-markers` was already on.
2. **A `known_bug` marker takes exactly one ID of the form `BUG-<digits>`.** Anything else fails that test at setup: `The known_bug marker on <test> takes one bug ID of the form BUG-<digits>, got known_bug('bug4')`. The form is enforced because the Allure category matches on it; a free-form ID would be counted one way in the summary and another in the report.
3. **The known defect is a failed assertion in the test's body**: `AssertionError` or pytest's own `Failed`, exactly what Allure reports as `failed`. A marked test that errors any other way (a setup error, an `ApiError`, a `PreconditionError`, a timeout) is an unexpected failure. The spec says a failed precondition is never reported as a defect, and an outage must not hide behind a bug ID.
4. **The hook replaces the failure before pytest builds its report**, with `AssertionError("BUG-04: <original message>")` on the original traceback. pytest's terminal output, the HTML report and Allure all read that one object, so they cannot disagree. pytest's own unittest plugin replaces `call.excinfo` the same way. Nothing reaches into allure-pytest.
5. **The display reads `AssertionError: BUG-04: ...`.** pytest and Allure print the exception's type before any message. The message starts with the bug ID; making the printed line start with it would need an exception class named after the bug or an edit to Allure's result through its internals. I judged neither worth it (For the candidate, 1).
6. **The Allure label is named `known_bug`**, the marker's own name, with the bug ID as its value. Every marked test carries it whatever its outcome, so a fixed or broken one is still findable.
7. **The summary is the run's last line**, after pytest's own, printed by the xdist controller only. It reads pytest's own tally, so "N failed" always equals pytest's failed plus errors, collection errors included. The classification travels from worker to controller on the report's `user_properties`.
8. **A fixed defect is a marked test whose body passes.** Its ID joins the same line: `Fixed defects: BUG-02 (remove the known_bug marker)`. An ID that also failed as the known defect in the same run is not listed. The exit code does not change: ADR 0001 rejected strict `xfail`, and a passing test is a pass.
9. **Allure's categories live in `allurerc.yaml`.** Allure 3.33.0's default report takes categories only from its config file; it reads a `categories.json` in the results directory only for its Allure 2 and classic plugins (read in `@allurereport/reader` and `core-api`). Rules match first-wins, so "Product defects" (failed, message starting `AssertionError: BUG-<digits>: `) comes before "Test defects" (every other failed or broken result). YAML takes a comment and needs no Node import.
10. **Two mypy lines in `pyproject.toml`**, each with its reason: xdist ships hints without a `py.typed` file, and allure's `dynamic.label` has none.

The test and the register

11. **BUG-04's test lives in `tests/test_quote_validation.py`**, the behaviour area ticket 05 fills.
12. **It asserts the correct behaviour and stops at the request.** Rejected with 400 or 422; the account's quotes as they were; no wallet moved. It does not accept the quote: accepting proves the impact, which the register documents.
13. **"No quote is created" is checked through the API.** `GET /api/v1/quote` lists the calling account's quotes (seen live: `[]` before, the one new quote after), so the API layer gained `list_quotes()`.
14. **`assert_quote_request_rejected` takes the request as a callable.** A context manager cannot see what the request returned, and `pytest.raises` alone says "DID NOT RAISE" with no values. A rejection with any other status also fails as the defect: the correct behaviour is 400 or 422.
15. **No `assert_no_quote_created` helper.** The qa-engineer proposed one; I replaced it with `assert quotes_after == quotes_before`. It has one caller and cannot fail today, and pytest's comparison shows both lists.
16. **The register holds, per defect: the test, steps to reproduce, expected, actual, impact.** Its claims are limited to what the five reproductions showed, and it says what was not checked.

Process

17. **No unit tests of the plugin in the repo.** The spec rules out tests of the suite's own modules; each behaviour was proven with scratch tests outside the repo (Evidence).
18. **No overdraft probe.** One more request would show whether a reverse trade can take more TRX than the wallet holds. The candidate limited simulator use to the five reproductions and the suite runs, so it was not made (For the candidate, 2).
19. **No ADR and no `research-team` call.** ADRs 0001 and 0002 already hold the hard-to-reverse decisions. The one unclear question, where Allure 3 reads categories, was settled from the installed source and a rendered report.

#### Evidence

BUG-04, five reproductions on fresh accounts, one after another (qa-engineer, 46 calls). Every request returned 201 with a `PENDING/PENDING` quote, every accept returned 200, and every trade reached `PAYMENT_OUT_PROCESSED/SUCCESS`.

| Attempt | Source amount | Service fee | Price | Output amount | ETH change | TRX change | USDT change |
|---|---|---|---|---|---|---|---|
| 1 | -1.00000000 | -0.0001 | 12289.47368421 | -12288.244737 | +1 | -12288.244737 | 0 |
| 2 | -1.00000000 | -0.0001 | 12405.40540541 | -12404.164865 | +1 | -12404.164865 | 0 |
| 3 | -1.00000000 | -0.0001 | 12648.64864865 | -12647.383784 | +1 | -12647.383784 | 0 |
| 4 | -1.00000000 | -0.0001 | 12594.59459459 | -12593.335135 | +1 | -12593.335135 | 0 |
| 5 | -1.00000000 | -0.0001 | 12567.56756757 | -12566.310811 | +1 | -12566.310811 | 0 |

Red first. The test failed collection before any framework code existed: `ImportError: cannot import name 'assert_no_quote_created' from 'bvnk_api.assertions'`; `pytest --markers` did not list `known_bug`; mypy reported `list_quotes` and the helpers missing.

Final tree, live (technical PM):

- `uv run pre-commit run --all-files`: all five checks pass.
- `uv run pytest`: `1 failed, 3 passed in 11.31s`, then the last line `1 failed: known defects BUG-04. Unexpected failures: 0`.
- The failure: `AssertionError: BUG-04: The quote request created quote ce3e9d1c-0d53-496d-a61d-f8e6e52f20a5 with source amount -1.00000000 ETH and output amount -12593.335135 TRX; expected a rejection with 400 or 422`.
- Its Allure result: status `failed`, label `known_bug=BUG-04`, the same message.
- The report rendered with the command in `CLAUDE.md`, which picks up `allurerc.yaml` unprompted: one category, "Product defects", holding that test.
- `uv run pytest -m "not known_bug"`: `3 passed in 8.53s`, last line `0 failed. Unexpected failures: 0`, exit code 0. Collected without running: `3/4 tests collected (1 deselected)`.
- `uv run pytest --markers` lists `@pytest.mark.known_bug(bug_id): the test asserts the correct behaviour for the known defect bug_id (BUG-<digits>, see BUGS.md) and fails until it is fixed`.

Five runs of the BUG-04 test, one after another (qa-engineer). Each ended `1 failed`, then `1 failed: known defects BUG-04. Unexpected failures: 0`. The fifth run's Allure result shows the calls made: `GET /init` and `GET /api/wallet` in the fixtures, then `GET /api/v1/quote` and `POST /api/v1/quote` in the test, which stops there.

| Run | Output amount in the message | Setup / call |
|---|---|---|
| 1 | -12404.164865 TRX | 2.05 s / 0.43 s |
| 2 | -12350.116216 TRX | 1.17 s / 0.34 s |
| 3 | -12593.335135 TRX | 1.01 s / 0.31 s |
| 4 | -12776.500000 TRX | 1.00 s / 0.36 s |
| 5 | -12419.810526 TRX | 0.94 s / 0.34 s |

The mechanism on scratch tests that call nothing, outside the repo (engineer). Output was identical on `-n 4` and `-n 0`, and again after the fix pass. The run's last two lines: `5 failed, 2 passed, 1 error`, then `6 failed: known defects BUG-01, BUG-04. Unexpected failures: 4. Fixed defects: BUG-02 (remove the known_bug marker)`.

| Scratch test | Message | Allure status | Label | Category |
|---|---|---|---|---|
| Marked, assertion fails | `AssertionError: BUG-04: quote was created` | failed | BUG-04 | Product defects |
| Marked, `pytest.raises` does not raise | `AssertionError: BUG-01: DID NOT RAISE ValueError` | failed | BUG-01 | Product defects |
| Marked, passes | none | passed | BUG-02 | none |
| Marked, `RuntimeError` in the body | `RuntimeError: simulator unreachable` | broken | BUG-03 | Test defects |
| Marked, fixture raises | `RuntimeError: fixture could not set up` | broken | BUG-05 | Test defects |
| Unmarked, assertion fails | `AssertionError: assert 'a' == 'b'` | failed | none | Test defects |
| Unmarked, `RuntimeError` | `RuntimeError: boom` | broken | none | Test defects |
| Plain pass | none | passed | none | none |

The categories come from the rendered scratch report's `widgets/categories.json`. It has two roots, and nothing sits in Allure's default "Product errors" or "Test errors".

Other scratch runs:

- An unregistered marker is rejected: ``'known_defect' not found in `markers` configuration option``.
- A marker with no argument, and one with `"bug4"`: `1 passed, 2 errors`, then `2 failed. Unexpected failures: 2`. Both land under Test defects.
- Only passing tests: `0 failed. Unexpected failures: 0`. A collection error: `1 failed. Unexpected failures: 1`.
- `-m "not known_bug"` on the scratch module: the three unmarked tests ran, the five marked ones were deselected, and the line read `2 failed. Unexpected failures: 2`.
- A known-defect failure keeps its traceback, ending at the test's failing line, with no "direct cause" or "During handling" line.
- The HTML report shows the same prefixed messages.

Simulator use for the whole ticket: the five reproductions (46 calls), seven runs of the BUG-04 test alone (four calls each), two full runs and one pull request mode run.

#### How the agents did the work

| Dispatch | Agent | Work | Result |
|---|---|---|---|
| A | qa-engineer | Five reproductions; `BUGS.md`; the failing test | 5 of 5; red on the missing helper, marker and method |
| — | technical PM | Replaced `assert_no_quote_created` with a plain assertion (decision 15) | ruff clean |
| B | engineer | `list_quotes()`, `assert_quote_request_rejected`, the plugin, `allurerc.yaml`, one `CLAUDE.md` row; nine proofs | BUG-04 test fails as the defect; full run `1 failed, 3 passed in 8.51s`; all checks pass |
| C | qa-engineer | Five runs; reports read; readability; the register's Impact paragraph | Identical five times; one rename |
| — | technical PM | One sentence in the register's Impact corrected: the request names ETH as the source, it does not "ask to pay 1 ETH" | — |
| D | guardian | The whole change | PASS; nothing blocking; eight nits |
| E | engineer | Fix pass: six changes in `known_defects.py` and `assertions.py`; proofs rerun offline | Late markers no longer abort the run; every earlier output identical |
| — | technical PM | Renamed `_REJECTION_STATUSES`; gate on the final tree | All checks pass; `1 failed, 3 passed in 11.31s`; pull request mode `3 passed in 8.53s` |

No agent returned a question. The engineer departed from the brief twice and said so: it changed `pyproject.toml` (decision 10), and it kept no run state of its own, reading pytest's tally instead (decision 7). I accepted both. Nothing was committed by any agent.

#### Open nits, for the candidate to accept or drop

1. **A settlement timeout in a marked test would read as its known defect**, because `SettlementError` is an `AssertionError` (guardian). No marked test waits for settlement yet; ticket 04's will.
2. **The summary line also prints where no test ran to an end**: after `--collect-only`, and after a pytest internal error, where it can read `0 failed. Unexpected failures: 0` under the INTERNALERROR text (engineer). The exit code is still 3. The one known path to it is fixed. A guard on the exit status would close it.
3. **Two `known_bug` markers on one test: the closest wins, silently** (engineer).
4. **`untyped_calls_exclude = ["allure_commons"]` is wider than the one call that needs it.** An inline ignore on that line would be narrower; the config line keeps the reason beside the other mypy settings.
5. **A marked test that fails through `pytest.fail(..., pytrace=False)` shows a full traceback**, because the replacement is an `AssertionError` (engineer).
6. **`assert_other_wallets_unchanged(..., traded=())` reads oddly as a call** when no wallet traded (qa-engineer). Its message is now right.

#### Rules proposed for `CODING_STANDARDS.md`

Not added, by the candidate's direction for this ticket.

- **Layout:** `| Allure report configuration, including the defect categories | allurerc.yaml |`.
- **Tests:** extend the known-bug rule: "Only a failed assertion in the test's body counts as the known defect; any other error is an unexpected failure."
- **Code:** "Mirrored knowledge names its mirror. Two files that must repeat a pattern they cannot share each carry a one-line comment naming the other." (guardian)
- **Code:** "A pytest hook outside a test's phases never raises. Setup validates; report and session hooks read the stored result." (guardian)

#### Notes for later tickets

- Ticket 04: decide whether a `SettlementError` in a BUG-01 to BUG-03 test should count as the known defect (open nit 1). Add each defect to `BUGS.md` in ID order, in BUG-04's shape.
- Ticket 05: `assert_quote_request_rejected(request, statuses=...)` and `api.list_quotes()` are ready. BUG-04's test can join a parametrised flow: a `known_bug` on a `pytest.param` is the closest marker and wins. The comment over `_REJECTION_STATUSES` says "this request" and wants a plural then.
- Ticket 10: the pull request mode is `uv run pytest -m "not known_bug"`. On four workers pytest's final line omits the deselected count. `allurerc.yaml` is read from the repo root with no flag. A fixed defect shows as `Fixed defects:` in the run's last line, which a workflow step can match. Allure 3 also has a known-issues file (`resolutions.knownIssuesPath`); I did not evaluate it.
- Ticket 12: the README can quote the summary line as it stands.
- Ticket 13: a known defect is a result with a `known_bug` label whose message starts `AssertionError: BUG-n: `.

#### For the candidate

1. **Be ready to defend decision 5.** The printed line is `AssertionError: BUG-04: ...`, not `BUG-04: ...`. The criterion says the message starts with the bug ID, and the exception's message does.
2. **One probe would sharpen BUG-04's impact.** A request for, say, −10 ETH into TRX on a fresh account costs about 125,000 TRX against the 46,500 it holds. Whether that trade settles would show whether the defect can overdraw a wallet. The register says this was not checked.
3. **Be ready to defend decision 3 against the spec's wording.** "Every other failure" under test defects includes a new assertion failure in an unmarked test, which may be a new simulator defect. The category means "not yet triaged", and the spec could say so in one clause.
4. **Commit the change yourself.** Nothing is committed.
