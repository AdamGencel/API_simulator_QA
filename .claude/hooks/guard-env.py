"""PreToolUse hook: deny any tool call that reads a secrets file.

Read, Edit and Grep are judged by their path arguments; Bash by each command
word, so a file named in a command is caught and the same text inside a quoted
message is not.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from env_paths import is_env_file  # noqa: E402
from shell_words import all_words  # noqa: E402

payload = json.load(sys.stdin)
tool_input = payload.get("tool_input", {})
if payload.get("tool_name") == "Bash":
    candidates = all_words(tool_input.get("command", ""))
else:
    candidates = [str(tool_input.get(k, "")) for k in ("file_path", "path", "glob")]

if any(is_env_file(c) for c in candidates):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": "Reads a secrets file. "
        "Use .env.example for the variable names. (project hook: guard-env)",
    }}))
