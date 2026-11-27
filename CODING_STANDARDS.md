# Coding standards

Tooling owns the mechanical rules: formatting, type hints on every signature, unused imports and variables, banned APIs (timed sleeps in tests, `xfail`, retry plugins), registered pytest markers, and a flat `tests/` folder. Its configuration lives in `pyproject.toml` and runs on every commit. This file holds what tooling cannot check.

## Layout

Each kind of knowledge has one home. A file in the wrong home is a violation.

| Knowledge | Home |
|---|---|
| Base URL, timeouts, poll interval | `src/bvnk_api/config.py` |
| Endpoint paths, auth header, request and response handling, `ApiError` | `src/bvnk_api/api.py` |
| Response shapes, status values | `src/bvnk_api/models.py` |
| Waiting for a trade to settle | `src/bvnk_api/settlement.py` |
| Service fee rate, expected amounts, price tolerance | `src/bvnk_api/money.py` |
| Reusable assertions | `src/bvnk_api/assertions.py` |
| Fixtures | `tests/conftest.py` |
| Known-defect marker, its failure prefix and Allure label, the run summary | `src/bvnk_api/known_defects.py`, a pytest plugin registered in `tests/conftest.py` |
| Snapshot of the simulator's OpenAPI spec | `tests/openapi.snapshot.json` |
| Known defects: ID, repro, impact | `BUGS.md` |
| Lint, format, type-check and pytest configuration | `pyproject.toml` |
| Commit-time checks | `.pre-commit-config.yaml` |
| Checks the linter cannot express, such as the flat `tests/` rule | `scripts/checks/` |
| Decisions and their reasons | `docs/adr/` |
| Exploratory probes, outside lint and tests | `docs/discovery/` |
| Agents, hooks and skills | `.claude/` |
| Tests | `tests/test_<behaviour area>.py`, one flat file per area, test data beside the test as named `pytest.param` cases |

## Code

- **Names reveal intent.** A reader learns what a function does or a variable holds from its name alone.
- **One job per function, one reason to change per module.**
- **Single source of truth.** Each piece of knowledge lives in one place: an endpoint path, the fee rate, a status value, a request shape. Extract on the second copy.
- **Build for the spec in front of you.** An abstraction appears when its second caller does.
- **Amounts are `Decimal`**, parsed from the API's strings and compared as numbers.
- **Models declare the fields tests read**, and ignore the rest.
- **Configuration has one home.** Base URL and timeouts come from the config module, overridable by environment. Rules from the brief, such as the fee rate, are constants in `money.py`, not configuration.
- **Tokens stay in memory.** Logs and reports show them masked.

## Comments

- **Default: none.** Code says what; names carry the meaning.
- **A comment says why, in one line.** It earns its place for a non-obvious reason, a domain rule the reader cannot infer, or a workaround that cites its bug ID.
- **Docstrings are one line**, on a helper or fixture whose name is not enough. A test's name is its documentation.
- **Git holds old code.** A function, fixture or helper nothing calls is deleted.

## Tests

- **One behaviour per test.** The name states the behaviour and the outcome: `test_expired_quote_cannot_be_accepted`.
- **Arrange, Act, Assert**, visible as three blocks.
- **Isolated.** Each test creates its own state through fixtures and passes alone, in any order, in parallel.
- **Tests read as business steps.** Setup lives in fixtures; URLs, headers and payload shapes live in `api.py`. Negative tests send their invalid values through `api.py` too.
- **Linear bodies.** Branching and loops belong in named helpers.
- **Parametrize one flow over many inputs.** Two test bodies with the same shape are duplicated code.
- **Wait on a condition.** Poll for the state with a timeout, even when time is what changes the state: an expiry test polls until the quote shows it expired.
- **Assert the business outcome**, beyond the status code: response schema, state transition, and the balances that should move and those that should stay.
- **Expected values come from the spec, the test's inputs, or an earlier response.** A value read from the response under assertion proves nothing. Where the spec is silent, as for most error codes, the exact behaviour observed in discovery is the contract.
- **Negative tests assert the specific error and that nothing changed.**
- **A test for a known bug asserts the correct behaviour and fails until the bug is fixed.** It carries `@pytest.mark.known_bug("BUG-n")`, and its failure message includes the bug ID. A fixed bug means deleting the marker.
- **Failures explain themselves.** A repeated check becomes a named assertion helper whose message carries the values compared.
