"""PreToolUse hook: reject Bash commands that change directory.

A `cd` in one Bash call moves the session's working directory, and every agent
started afterwards begins in the wrong folder.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shell_words import simple_commands  # noqa: E402

DIRECTORY_CHANGERS = {"cd", "pushd", "popd"}

command = json.load(sys.stdin).get("tool_input", {}).get("command", "")
if any(os.path.basename(words[0]) in DIRECTORY_CHANGERS for words in simple_commands(command)):
    print(
        "Blocked: `cd` moves the session's working directory for every later agent. "
        "Use absolute paths instead, or a tool's own directory flag "
        "(`git -C <dir>`, `uv --directory <dir>`, `pytest --rootdir <dir>`).",
        file=sys.stderr,
    )
    sys.exit(2)
