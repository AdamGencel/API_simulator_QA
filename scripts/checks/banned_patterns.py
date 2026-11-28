"""Fail on banned patterns ruff cannot match: retry plugins in the lock file, xfail by name."""

import re
import sys

from repo_paths import REPO_ROOT

_BANNED_PATTERNS: list[tuple[tuple[str, ...], re.Pattern[str], str]] = [
    (
        ("uv.lock",),
        re.compile(r'^name = "(pytest-rerunfailures|pytest-retry|flaky)"$'),
        "retry plugin locked as a dependency: retries turn race-condition defects into green runs",
    ),
    (
        ("src/**/*.py", "tests/**/*.py"),
        re.compile(r"""["']xfail["']"""),
        "xfail applied by name: known-defect tests fail the run "
        "(docs/adr/0001-known-defects-fail-the-run.md)",
    ),
]


def violations() -> list[str]:
    found: list[str] = []
    for globs, pattern, message in _BANNED_PATTERNS:
        paths = sorted(path for glob in globs for path in REPO_ROOT.glob(glob))
        for path in paths:
            lines = path.read_text(encoding="utf-8").splitlines()
            for number, line in enumerate(lines, start=1):
                if pattern.search(line):
                    found.append(f"{path.relative_to(REPO_ROOT)}:{number}: {message}")
    return found


def main() -> int:
    found = violations()
    for violation in found:
        print(violation)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
