# Coding standards

Tooling owns the mechanical rules: formatting, type hints on every signature, unused imports and variables, banned APIs (timed sleeps in tests, `xfail`, retry plugins), registered pytest markers, and a flat `tests/` folder. Its configuration lives in `pyproject.toml` and runs on every commit. This file holds what tooling cannot check.

## Layout

Each kind of knowledge has one home. A file in the wrong home is a violation.

| Knowledge | Home |
|---|---|
| Base URL, timeouts, poll interval | `src/bvnk_api/config.py` |
| Endpoint paths, auth header, request and response handling, `ApiError` | `src/bvnk_api/api.py` |
| Response shapes, status values, quote states and the acceptance window | `src/bvnk_api/models.py` |
| Waiting for a quote's final state, settled or expired | `src/bvnk_api/settlement.py` |
| Service fee rate, expected amounts, price tolerance | `src/bvnk_api/money.py` |
| Reusable assertions and precondition checks | `src/bvnk_api/assertions.py` |
| Fixtures | `tests/conftest.py` |
| Known-defect marker, its failure prefix and Allure label, the run summary | `src/bvnk_api/known_defects.py`, a pytest plugin registered in `tests/conftest.py` |
| Snapshot of the simulator's OpenAPI spec | `tests/openapi.snapshot.json` |
| Known defects: ID, repro, impact | `BUGS.md` |
| Vocabulary | `GLOSSARY.md` |
| Dependencies, and lint, format, type-check and pytest configuration | `pyproject.toml`, with versions locked in `uv.lock` |
| Commit-time checks | `.pre-commit-config.yaml` |
| Checks the linter cannot express, such as the flat `tests/` rule | `scripts/checks/` |
| CI: its two modes and what a run publishes | `.github/workflows/ci.yml` |
| Entry points CI runs | `scripts/ci/` |
| Allure report configuration: categories, run history, plugins | `allurerc.yaml` |
| Results, how to run, assumptions and approach, for a reviewer | `README.md` |
| Decisions and their reasons | `docs/adr/` |
| The spec and its tickets, each finished ticket with the record of its build | `docs/spec/` |
| Exploratory probes, outside lint and tests | `docs/discovery/` |
| Agent instructions: the commit rule, commands, and where tickets and domain docs live | `CLAUDE.md`, `docs/agents/` |
| Agents, hooks and skills, with each skill's evidence in its `example/` folder | `.claude/` |
| Tests | `tests/test_<behaviour area>.py`, one flat file per area, test data beside the test as named `pytest.param` cases |

## Code

- **Names reveal intent.** A reader learns what a function does or a variable holds from its name alone.
- **One word per concept.** Code and messages name one thing one way, whether or not the glossary lists it.
- **Module-private constants start with an underscore.**
- **One job per function, one reason to change per module.**
- **A parameter asks only for what the function reads.** A helper that uses a mapping's values takes the values, not the mapping. `Settings` is the exception.
- **Single source of truth.** Each piece of knowledge lives in one place: an endpoint path, the fee rate, a status value, a request shape. Extract on the second copy.
- **Build for the spec in front of you.** An abstraction appears when its second caller does.
- **Amounts are `Decimal`**, parsed from the API's strings and compared as numbers.
- **Models declare the fields tests read**, and ignore the rest.
- **Wallets are matched by ID.** A test picks each wallet by currency once, then refers to it by ID.
- **Configuration has one home.** Base URL and timeouts come from the config module, overridable by environment. Rules from the brief, such as the fee rate, are constants in `money.py`, not configuration.
- **Configuration arrives as an argument.** Only `config.py` and entry points read the environment; any other function receives the setting it needs, or the `Settings` holding it, as a parameter.
- **Importing a module has no side effects.** A module defines names; fixtures and entry points set up global state, and a script's work runs in `main()` behind `if __name__ == "__main__":`.
- **Tokens stay in memory.** Logs and reports show them masked.

## Comments

- **Default: none.** Code says what; names carry the meaning.
- **A comment says why, in one line.** It earns its place for a non-obvious reason, a domain rule the reader cannot infer, or a workaround that cites its bug ID.
- **A comment's figures match their source.** A measurement is named as what it is, such as a median or a maximum.
- **Docstrings are one line**, on a helper or fixture whose name is not enough. A test's name is its documentation.
- **A docstring names every effect a caller sees**: what it returns, raises and changes. One that cannot fit one line marks a function with two jobs.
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
- **Assert the Act's response.** A discarded response from the call under test is an unchecked step; a helper that fails on any other outcome is the check.
- **Expected values come from the spec, the test's inputs, or an earlier response.** A value read from the response under assertion proves nothing. Where the spec is silent, as for most error codes, the exact behaviour observed in discovery is the contract.
- **Negative tests assert the specific error and that nothing changed.**
- **A test for a known bug asserts the correct behaviour and fails until the bug is fixed.** It carries `@pytest.mark.known_bug("BUG-n")`, and its failure message includes the bug ID. A fixed bug means deleting the marker.
- **Failures explain themselves.** A repeated check becomes a named assertion helper whose message carries the values compared.

## Hooks

- **Hooks run on Python 3.9**, the `python3` of a stock Mac. Every standard-library call they make exists in 3.9. Ruff's py39 target catches newer syntax, not newer standard-library calls.
- **A hook blocks only what its reason names**, and lets through the alternative its reason offers.

## Instructions

- **Instructions agree.** A rule added to `CLAUDE.md`, this file or an agent file is checked against the others, the spec and the tickets, and any conflict is settled before the rule lands.
