# 01: First required trade settles

**What to build:** The thinnest working suite: running the tests creates a fresh account, trades 1 ETH for TRX through the whole quote lifecycle, waits for settlement, and proves both wallet balances moved by exactly the quoted amounts. This ticket lays the shared layers every later ticket builds on, and confirms the reporting tools work together before anything depends on them.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] The first commit holds everything already in the repo, before any code: the setup documents, ADRs, discovery record, agents, hooks and the OpenAPI snapshot.
- [ ] The project installs with one `uv` command on Python 3.12, with dependencies locked.
- [ ] Tooling enforces every mechanical rule the coding standards hand to it: formatting; strict `mypy`, so every signature is typed; unused imports and variables; a banned-API rule on timed sleeps in tests, on `xfail` and on retry plugins (a short grep check where `ruff` cannot match); pytest's `--strict-markers`; and a check that `tests/` holds no subfolders. Each rule is shown to fail on a deliberate violation before it is trusted. The discovery record is excluded from these checks.
- [ ] A pre-commit hook runs the formatter, the linter, the type checker and the layout check on every commit, and a commit that fails any of them is rejected.
- [ ] Base URL, request timeout, settlement timeout and poll interval each come from configuration and can be overridden by an environment variable. The base URL defaults to the simulator host from the recruiter's email.
- [ ] The API layer has one method per endpoint the ticket needs (create account, list wallets, get wallet, create quote, get quote, accept quote). Any non-2xx response raises one error type carrying the status and body. It sends invalid values through without validating them, can be constructed without a token, masks tokens in logs, and attaches each request and response to the Allure report.
- [ ] Wallet and Quote models hold only the fields tests read, with `Decimal` amounts and statuses as the closed sets the spec lists (quote, payment and wallet status); extra fields are ignored. A status outside its set fails with an error naming the field and the value.
- [ ] The settlement wait polls every 0.5 seconds and stops on any final state. Success returns the quote; any other final state, or the timeout, fails with the last status seen. Each status change appears as an Allure step.
- [ ] Each test gets a fresh account through a fixture, and tests run in parallel with `pytest-xdist`.
- [ ] The 1 ETH → TRX test creates a quote, accepts it, waits for settlement, and asserts the source wallet fell by exactly the source amount and the target rose by exactly the output amount.
- [ ] Every run writes a self-contained `pytest-html` report.
- [ ] Allure Report 3 renders the results `allure-pytest` writes from a local run. If it cannot, stop and report before going further.
- [ ] `CLAUDE.md` lists the install, test, lint and type-check commands, and notes that the simulator is shared and must not be hammered.
- [ ] The best-practices-guardian review passes, and the work lands as one commit.
