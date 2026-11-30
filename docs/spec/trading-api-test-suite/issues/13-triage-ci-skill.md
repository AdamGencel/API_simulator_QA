# 13: The `/triage-ci` skill

**What to build:** A Claude Code skill that, when asked why a CI run failed, downloads that run's agent-readable Allure output and classifies each failure as a known defect, a new failure or a flaky test, with its likely cause.

**Blocked by:** 10

**Status:** done

- [x] The skill fetches the latest run's Agent Mode artifact, or a named run's.
- [x] Each failure is classified as known defect (with bug ID), new failure, or flaky (from run history), with a likely cause drawn from the failure message and steps.
- [x] The skill is proven on a run that holds both the known defects and one deliberately seeded new failure, on a throwaway branch that is deleted afterwards. It must name the seeded failure as new and give its cause.
- [x] The skill's answer on that run is committed as its evidence.
- [x] The best-practices-guardian review passes, and the work lands as one commit.

## Comments

### Record, 2026-11-30 (main session, lean process)

The main session ran this ticket without the technical PM, by the candidate's choice: one guardian review and one check of its fixes, with no scorecard. At the candidate's request the branch also carries the README's first pass, for ticket 12. The README will be refreshed after ticket 11.

**What was built**

- `.claude/skills/triage-ci/SKILL.md`, the `/triage-ci [run-id]` skill. It runs in five steps:
  1. Pick the run.
  2. Fetch its Allure agent output, its summary line, the run history published on Pages, and the files the run changed.
  3. Classify each failure.
  4. Find each likely cause.
  5. Answer with counts checked against the summary line.
- `.claude/skills/triage-ci/example/answer.md`, the skill's answer on the seeded run, unedited.

**The proof**

- **The seed:** with the candidate's go-ahead ("Yes, you do it"), the main session cut a throwaway branch, `seed/triage-ci-proof`, from `main` in a separate worktree. In commit `ec7f7a9` it changed the `Echo` model to read the token's expiry one hour late. It then pushed the branch and started a full CI run by hand.
- **The run:** [46423700274](https://github.com/AdamGencel/API_simulator_QA/actions/runs/46423700274) ended `8 failed: known defects BUG-01, BUG-02, BUG-03, BUG-04, BUG-05, BUG-06, BUG-07. Unexpected failures: 1`.
- **The triage:** a fresh agent ran the skill with only the run ID and was told nothing about the seed. It found what the seed should produce:
  - the echo test as the one new failure, caused by the change in `models.py`, which shifts the expiry by one hour;
  - BUG-01 to BUG-07 as known defects;
  - no outages and no flaky tests;
  - counts that agree with the summary line.
- **Cleanup:** the local worktree and branch are removed. The guard-git hook blocks remote deletions, so the remote branch is the candidate's to delete: `git push origin --delete seed/triage-ci-proof`.

**Decisions**

1. **Four classes, not three.** A failure ended by a 502, 503 or 504 is "simulator unavailable" (ADR 0004). The spec's skill line says so, marked "Added in ticket 13".
2. **Flaky needs three proofs:**
   - the history shows the test both passing and failing;
   - an earlier failure carries the same message;
   - nothing relevant changed in this run.

   Allure's flaky flag counts status changes without their cause, so on its own it could file a regression as flaky.
3. **A run without test output is answered from its log:** a lint failure, an outage before any test, a cancelled run, or a failed history or render step.
4. **The seed lives on a throwaway branch,** so no seeded code ever reaches `main`. Its run used manual dispatch, which runs every test and never publishes off `main`.
5. **The triage ran in a fresh agent**, so the evidence shows what the skill does and not what the main session knew about the seed.

**Guardian verdict**

- **Review: CHANGES NEEDED.**
  - In the skill: the flaky rule could file a new failure as flaky.
  - In the README: six false claims.
    - the 30-quote test "cannot fail" on correct behaviour;
    - "no test fails" on the minor issues;
    - an outage "publishes nothing", which overstated it;
    - "every test creates an account";
    - guard-env blocks "any tool call";
    - "every CI run" uploads a report.

  All are fixed, along with most nits:
  - the bug-ID prefix;
  - the summary line's arithmetic;
  - runs without artifacts;
  - naming history runs by timestamp;
  - the missing minor issue on ignored fields;
  - the task summary moved under Assumptions;
  - BUG-03's invariant reworded.

  The spec's guard-env wording was also corrected.
- **Check of the fixes: CHANGES NEEDED, on one rule.** The README, the evidence answer, the spec and the records passed. The guardian confirmed the answer matches run 46423700274 claim for claim.
  - One blocking finding was left. The flaky rule's "both passing and failing" is also met by a single change from pass to fail, so a regression merged to `main` would be filed as flaky from its second run on.
  - It is fixed exactly as written. Flaky now needs a failure that came and went on its own: failing with this message, then passing again later. A test that has failed in every run since it last passed is a new failure.
  - Two nits were applied with it: the cause step now suspects the changes since the test's last passing run, and the history sentence is reworded.
  - No third check ran: the stop-review-loops rule applies, as in tickets 09 and 14.

### Throwaway branch deleted, 2026-11-30

The candidate deleted `seed/triage-ci-proof`, and `git ls-remote --heads origin` no longer lists it, so the last open criterion is ticked and the ticket is done.
