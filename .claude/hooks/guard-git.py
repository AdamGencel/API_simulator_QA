"""PreToolUse hook on Bash: gate pushes, deletions, staging and commits; deny the unsafe."""

from __future__ import annotations

import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hook_protocol import Decision, bash_command, print_decision, read_tool_call  # noqa: E402
from secrets_files import is_secrets_file  # noqa: E402
from shell_words import program_name, simple_commands  # noqa: E402

_SHORT_FLAG_CLUSTER = re.compile(r"^-[A-Za-z]+$")
_GIT_OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
_COMMIT_OPTIONS_WITH_VALUE = {
    "-m",
    "--message",
    "-F",
    "--file",
    "-C",
    "--reuse-message",
    "-c",
    "--reedit-message",
    "-t",
    "--template",
    "--author",
    "--date",
    "--fixup",
    "--squash",
    "--trailer",
    "--cleanup",
}
_COMMIT_SHORT_FLAGS_WITH_VALUE = set("mFCct")
_FORCE_OR_DELETE_PUSH_OPTIONS = {
    "--force",
    "--force-with-lease",
    "--force-if-includes",
    "--delete",
    "--mirror",
}


def git_subcommand(words: list[str]) -> tuple[str, list[str]]:
    rest = words[1:]
    while rest and rest[0].startswith("-"):
        rest = rest[2:] if rest[0] in _GIT_OPTIONS_WITH_VALUE else rest[1:]
    return (rest[0], rest[1:]) if rest else ("", [])


def short_flags(args: list[str]) -> str:
    return "".join(arg[1:] for arg in args if _SHORT_FLAG_CLUSTER.match(arg))


def commit_options(args: list[str]) -> list[str]:
    """The commit's own options, without the values they take (such as the message)."""
    options, skip_next = [], False
    for arg in args:
        if skip_next:
            skip_next = False
            continue
        if arg in _COMMIT_OPTIONS_WITH_VALUE:
            skip_next = True
        elif _SHORT_FLAG_CLUSTER.match(arg):
            skip_next = arg[-1] in _COMMIT_SHORT_FLAGS_WITH_VALUE
        options.append(arg)
    return options


def secrets_files_in_index(repo_root: str) -> list[str]:
    """Staged and tracked files alike; a file whose removal is staged has left the index."""
    result = subprocess.run(["git", "-C", repo_root, "ls-files"], capture_output=True, text=True)
    return [path for path in result.stdout.splitlines() if is_secrets_file(path)]


def judge(words: list[str], repo_root: str) -> tuple[Decision, str] | None:
    program = program_name(words)

    if program in {"rm", "rmdir", "unlink", "shred"}:
        return "ask", "Deletes files."
    if program == "find" and "-delete" in words:
        return "ask", "Deletes files."

    if program == "gh":
        if words[1:3] == ["repo", "delete"]:
            return "deny", "Deletes a GitHub repository."
        if "api" in words[1:2] and re.search(r"(-X|--method)\s*=?\s*DELETE", " ".join(words), re.I):
            return "deny", "Sends a DELETE request to the GitHub API."
        return None

    if program != "git":
        return None
    subcommand, args = git_subcommand(words)

    if subcommand == "push":
        if (
            any(arg in _FORCE_OR_DELETE_PUSH_OPTIONS for arg in args)
            or re.search(r"[fd]", short_flags(args))
            or any(arg.startswith(("+", ":")) for arg in args)
        ):
            return "deny", "Force-pushes or deletes a remote branch."
        return "ask", "Pushes to the remote."
    if subcommand in {"rm", "clean"}:
        return "ask", "Deletes files from the repository."
    if subcommand == "add" and any(is_secrets_file(arg) for arg in args):
        return "deny", "Stages a secrets file."
    if subcommand == "commit":
        options = commit_options(args)
        if "--no-verify" in options or "n" in short_flags(options):
            return "deny", "Skips the pre-commit checks (--no-verify)."
        secrets_files = secrets_files_in_index(repo_root)
        if secrets_files:
            return "deny", f"Would commit a secrets file: {', '.join(secrets_files)}."
    return None


def main() -> None:
    repo_root = os.environ.get("CLAUDE_PROJECT_DIR", ".")
    command = bash_command(read_tool_call())
    verdicts = [
        verdict for words in simple_commands(command) if (verdict := judge(words, repo_root))
    ]
    if verdicts:
        decision, reason = next(
            (verdict for verdict in verdicts if verdict[0] == "deny"), verdicts[0]
        )
        print_decision(decision, reason, "guard-git")


if __name__ == "__main__":
    main()
