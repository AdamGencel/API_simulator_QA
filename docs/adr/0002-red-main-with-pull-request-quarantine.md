# Main stays red; pull requests quarantine known defects

The author of a pull request cannot fix defects in BVNK's simulator, so pull request runs deselect `known_bug` tests and must pass: they gate only on regressions the change could cause. Pushes to `main`, a nightly schedule and manual runs execute every test, so `main` stays red while any known defect exists, and the Allure report published from those runs is the one the README links. A known defect that starts passing is flagged so its marker is removed rather than left quarantined forever.

## Consequences

A red `main` is the intended state while defects exist. The README explains it in one sentence, and the run summary names every failure as a known defect, simulator unavailable or unexpected.
