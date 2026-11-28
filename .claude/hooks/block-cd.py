"""PreToolUse hook on Bash: block `cd`, `pushd` and `popd`, which move later agents' folder."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hook_protocol import bash_command, read_tool_call  # noqa: E402
from shell_words import program_name, simple_commands  # noqa: E402

_DIRECTORY_CHANGERS = {"cd", "pushd", "popd"}


def main() -> int:
    command = bash_command(read_tool_call())
    if any(program_name(words) in _DIRECTORY_CHANGERS for words in simple_commands(command)):
        print(
            "Blocked: `cd`, `pushd` and `popd` move the session's working directory for every "
            "later agent. Use absolute paths instead, or a tool's own directory flag "
            "(`git -C <dir>`, `uv --directory <dir>`, `pytest --rootdir <dir>`).",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
