# Known-defect tests fail the run instead of being marked xfail

Six tests assert behaviour the simulator gets wrong, and each of them fails until BVNK fixes the defect. pytest's `xfail(strict=True)` would keep the run green while still flagging a fix, but a payments test suite that reports green while trades can lose or create money hides the most important result it has. So known-defect tests carry a `known_bug` marker with a bug ID, fail normally, and the run summary separates them from unexpected failures so a new regression stays visible in a red run.

## Considered Options

- **`xfail(strict=True)`:** green run, self-alarming when a defect is fixed. Rejected: green while money is at risk.
- **A separate CI job for known defects:** rejected as normalisation of deviance; a job everyone knows is red is a job everyone ignores.
