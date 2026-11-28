"""PreToolUse hook: block a tool call that names a secrets file, judging Bash word by word."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hook_protocol import bash_command, print_decision, read_tool_call, tool_arguments  # noqa: E402
from secrets_files import is_secrets_file  # noqa: E402
from shell_words import all_words  # noqa: E402


def main() -> None:
    tool_call = read_tool_call()
    if tool_call.get("tool_name") == "Bash":
        candidates = all_words(bash_command(tool_call))
    else:
        arguments = tool_arguments(tool_call)
        candidates = [str(arguments.get(field, "")) for field in ("file_path", "path", "glob")]

    if any(is_secrets_file(candidate) for candidate in candidates):
        print_decision(
            "deny",
            "Names a secrets file. The variable names are in src/bvnk_api/config.py.",
            "guard-env",
        )


if __name__ == "__main__":
    main()
