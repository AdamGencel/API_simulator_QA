# 14: The test-drafting skill

**What to build:** A Claude Code skill that drafts tests for a named endpoint from the committed OpenAPI snapshot, following the coding standards and glossary. It is proven on the one endpoint no other ticket tests, listing an account's quotes, so its output adds real coverage.

**Blocked by:** 08

**Status:** ready-for-agent

- [ ] The skill reads the OpenAPI snapshot, the coding standards and the glossary, and drafts tests for the endpoint it is given.
- [ ] It drafts tests for listing quotes. The draft as generated, the best-practices-guardian's review of it, and the corrected tests are all committed, so a reader sees what the skill produced and what review changed.
- [ ] The corrected tests pass against the simulator and join the suite.
- [ ] The best-practices-guardian review passes, and the work lands as one commit.
