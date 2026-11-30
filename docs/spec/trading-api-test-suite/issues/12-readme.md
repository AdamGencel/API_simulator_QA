# 12: README

**What to build:** A README a BVNK reviewer can read in under a minute and then go deeper, in the order the spec sets.

**Blocked by:** 10, 11, 13, 14

**Status:** ready-for-agent (first pass landed with ticket 13; refresh after ticket 11)

- [ ] Results come first: passed tests, known defects, a link to the latest report on Pages, and one sentence on why `main` is red.
- [ ] Three commands install and run the suite; running it needs no AI tool and no account.
- [ ] A table maps the brief's five required tests to test names.
- [ ] Known defects are summarised, linking to the known-defect register.
- [ ] The minor issues are listed: negative pagination values accepted; target-amount quotes on their own pricing path, with what ticket 09's target-amount trade found (and a pointer to BUG-07 if the inverted price became a known defect); no quote field showing the amount after the fee, prices displayed rounded but computed unrounded, and the debatable 412 and 400 codes.
- [ ] Assumptions are stated, including the host choice and why BUG-03 to BUG-06 assert invariants instead of status codes. The brief's PDF is not committed; the task is summarised in a few lines.
- [ ] Approach covers the tools, the structure and the testing principles applied, including the statistical limit of the 30-quote test.
- [ ] How AI was used covers the agents, the hooks, the two skills, the standards, the glossary and the spec, and states what was decided by hand. Each item links its evidence: a ticket's recorded scorecard and review, the `/triage-ci` answer, the drafting skill's example.
- [ ] The best-practices-guardian review passes, and the work lands as one commit.

## Comments

### First pass, 2026-11-30

At the candidate's request, `README.md` was written early and lands with ticket 13. Its run counts, its test count and its links to work on other branches are refreshed after the ten-run stability check in ticket 11. The criteria stay unticked until then.

