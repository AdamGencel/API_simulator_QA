# 10: CI and reports

**What to build:** One GitHub Actions workflow with two modes. Pull requests run lint, type checks and every test except known defects, and must pass. Pushes to `main`, a nightly schedule and manual triggers run everything, stay red while a known defect exists, and publish the Allure report to GitHub Pages with run history. Every run uploads the HTML report and Allure's agent-readable output.

**Blocked by:** 03, and a human step: the candidate creates the public GitHub repository and enables Pages.

**Status:** ready-for-agent

- [ ] Lint and type checks run first in both modes and stop the run on failure.
- [ ] Before any test, a `/health` check confirms the simulator is up. If it is not, the run stops with "simulator unavailable" and publishes nothing, so an outage never replaces the latest report with an all-red one.
- [ ] Pull request runs deselect known defects and fail on any other failure.
- [ ] Push, nightly and manual runs execute every test.
- [ ] Every run uploads the `pytest-html` report and Allure Agent Mode output as artifacts.
- [ ] Full runs publish the Allure report to Pages even when tests fail, and keep run history there for flaky-test detection.
- [ ] A known defect that starts passing is visible in the run.
- [ ] One run of each mode is observed on GitHub with the expected outcome.
- [ ] The best-practices-guardian review passes, and the work lands as one commit.
