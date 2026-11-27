# 13: The `/triage-ci` skill

**What to build:** A Claude Code skill that, when asked why a CI run failed, downloads that run's agent-readable Allure output and classifies each failure as a known defect, a new failure or a flaky test, with its likely cause.

**Blocked by:** 10

**Status:** ready-for-agent

- [ ] The skill fetches the latest run's Agent Mode artifact, or a named run's.
- [ ] Each failure is classified as known defect (with bug ID), new failure, or flaky (from run history), with a likely cause drawn from the failure message and steps.
- [ ] The skill is proven on a run that holds both the known defects and one deliberately seeded new failure, on a throwaway branch that is deleted afterwards. It must name the seeded failure as new and give its cause.
- [ ] The skill's answer on that run is committed as its evidence.
- [ ] The best-practices-guardian review passes, and the work lands as one commit.
