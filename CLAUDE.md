End-to-end pytest suite for a simulated slice of BVNK's currency-trading API.

## Coding standards

Read `CODING_STANDARDS.md` before writing or changing code or tests. Run the `best-practices-guardian` agent on every change before committing.

## Agent team

Run a ticket by dispatching the `technical-pm` agent with the ticket's path. It assigns work to `qa-engineer` (tests) and `engineer` (everything else), settles their questions, calls `research-team` for hard ones, gates each ticket on a 5/5 scorecard, and commits. A question only the candidate can answer comes back to the main session.

## Agent skills

- **Issue tracker**: issues and specs live as markdown files under `docs/spec/`. See `docs/agents/issue-tracker.md`; triage label strings are in `docs/agents/triage-labels.md`.
- **Domain docs**: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
