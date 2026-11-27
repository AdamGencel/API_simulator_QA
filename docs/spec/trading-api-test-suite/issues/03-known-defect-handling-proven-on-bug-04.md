# 03: Known-defect handling, proven on BUG-04

**What to build:** The mechanism that makes a known defect visible and legible: a marker carrying the bug ID, failure messages and report labels that show it, a run summary separating known defects from unexpected failures, and a warning when a known defect starts passing. It is proven end to end on BUG-04, where a negative source amount is quoted and accepting it runs the trade in reverse.

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] BUG-04 reproduces in five out of five manual attempts before its test is written.
- [ ] A `known_bug` marker taking a bug ID is registered, and unknown markers are rejected.
- [ ] A failing known-defect test's message starts with its bug ID, and its Allure result carries the ID as a label.
- [ ] Allure categories put failures carrying a bug ID under product defects and every other failure under test defects, verified on a local report.
- [ ] Every run ends with one summary line, for example "1 failed: known defects BUG-04. Unexpected failures: 0".
- [ ] A known-defect test that passes is reported as a fixed defect whose marker should be removed.
- [ ] Deselecting known defects (the pull request mode) runs every other test.
- [ ] The BUG-04 test asserts the correct behaviour: the quote request is rejected with 400 or 422, and no quote is created. It fails against today's simulator.
- [ ] The known-defect register exists with BUG-04: its ID, steps to reproduce, and impact.
- [ ] The best-practices-guardian review passes, and the work lands as one commit.
