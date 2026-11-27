End-to-end pytest suite for a simulated slice of BVNK's currency-trading API.

## Commands

| Task | Command |
|---|---|
| Install (Python 3.12, locked dependencies) | `uv sync` |
| Install the commit-time checks, once per clone | `uv run pre-commit install` |
| Test | `uv run pytest` |
| Lint | `uv run ruff check` and `uv run ruff format --check` |
| Type-check | `uv run mypy` |
| Every commit-time check at once, including the layout checks | `uv run pre-commit run --all-files` |
| Render the last run with Allure Report 3 | `npx --yes allure@3.33.0 generate reports/allure-results --output reports/allure-report --clean` |

`uv run pytest` runs on four parallel workers and writes `reports/report.html` and `reports/allure-results/` on every run.

The simulator is shared. Do not hammer it: run the suite only as often as a ticket or an agent's instructions call for, and keep exploratory calls to single requests.

## Coding standards

Read `CODING_STANDARDS.md` before writing or changing code or tests. Run the `best-practices-guardian` agent on every change before committing.

## Agent team

Run a ticket by dispatching the `technical-pm` agent with the ticket's path. It assigns work to `qa-engineer` (tests) and `engineer` (everything else), settles their questions, calls `research-team` for hard ones, gates each ticket on a 5/5 scorecard, and commits. A question only the candidate can answer comes back to the main session.

## Agent skills

- **Issue tracker**: issues and specs live as markdown files under `docs/spec/`. See `docs/agents/issue-tracker.md`; triage label strings are in `docs/agents/triage-labels.md`.
- **Domain docs**: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
