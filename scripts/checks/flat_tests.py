"""Fail if tests/ holds a subfolder: one flat file per behaviour area (CODING_STANDARDS.md)."""

import sys

from repo_paths import REPO_ROOT

TESTS_DIR = REPO_ROOT / "tests"
ALLOWED_DIRS = {"__pycache__"}


def main() -> int:
    subfolders = sorted(
        path for path in TESTS_DIR.iterdir() if path.is_dir() and path.name not in ALLOWED_DIRS
    )
    for folder in subfolders:
        print(f"{folder.relative_to(REPO_ROOT)}: tests/ must stay flat, with no subfolders")
    return 1 if subfolders else 0


if __name__ == "__main__":
    sys.exit(main())
