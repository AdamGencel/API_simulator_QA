"""PreToolUse hook on Bash: gate pushes, deletions and commits that skip checks.

Deny: force-push, deleting a remote branch or a GitHub repo, DELETE calls to the
GitHub API, commits that skip the pre-commit checks, and commits or adds that
include a .env file.
Ask: any other push, and any file deletion (rm, git rm, git clean, find -delete).
"""

import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from env_paths import is_env_file  # noqa: E402
from shell_words import simple_commands  # noqa: E402

SHORT_FLAG_CLUSTER = re.compile(r"^-[A-Za-z]+$")
GIT_OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
COMMIT_OPTIONS_WITH_VALUE = {"-m", "--message", "-F", "--file", "-C", "--reuse-message", "-c",
                             "--reedit-message", "-t", "--template", "--author", "--date",
                             "--fixup", "--squash", "--trailer", "--cleanup"}
COMMIT_SHORT_FLAGS_WITH_VALUE = set("mFCct")


def git_subcommand(words: list[str]) -> tuple[str, list[str]]:
    rest = words[1:]
    while rest and rest[0].startswith("-"):
        rest = rest[2:] if rest[0] in GIT_OPTIONS_WITH_VALUE else rest[1:]
    return (rest[0], rest[1:]) if rest else ("", [])


def short_flags(args: list[str]) -> str:
    return "".join(a[1:] for a in args if SHORT_FLAG_CLUSTER.match(a))


def commit_options(args: list[str]) -> list[str]:
    """The commit's own options, without the values they take (such as the message)."""
    options, skip_next = [], False
    for arg in args:
        if skip_next:
            skip_next = False
            continue
        if arg in COMMIT_OPTIONS_WITH_VALUE:
            skip_next = True
        elif SHORT_FLAG_CLUSTER.match(arg):
            skip_next = arg[-1] in COMMIT_SHORT_FLAGS_WITH_VALUE
        options.append(arg)
    return options


def staged_or_tracked_env_files() -> list[str]:
    root = os.environ.get("CLAUDE_PROJECT_DIR", ".")
    found: list[str] = []
    for cmd in (["diff", "--cached", "--name-only"], ["ls-files"]):
        result = subprocess.run(["git", "-C", root, *cmd], capture_output=True, text=True)
        found += [f for f in result.stdout.splitlines() if is_env_file(f)]
    return found


def judge(words: list[str]) -> tuple[str, str] | None:
    program = os.path.basename(words[0])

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
    sub, args = git_subcommand(words)

    if sub == "push":
        if any(a in {"--force", "--force-with-lease", "--force-if-includes", "--delete", "--mirror"} for a in args) \
                or re.search(r"[fd]", short_flags(args)) or any(a.startswith(("+", ":")) for a in args):
            return "deny", "Force-pushes or deletes a remote branch."
        return "ask", "Pushes to the remote."
    if sub in {"rm", "clean"}:
        return "ask", "Deletes files from the repository."
    if sub == "add" and any(is_env_file(a) for a in args):
        return "deny", "Stages a .env file."
    if sub == "commit":
        options = commit_options(args)
        if "--no-verify" in options or "n" in short_flags(options):
            return "deny", "Skips the pre-commit checks (--no-verify)."
        env_files = staged_or_tracked_env_files()
        if env_files:
            return "deny", f"Would commit a .env file: {', '.join(env_files)}."
    return None


command = json.load(sys.stdin).get("tool_input", {}).get("command", "")
verdicts = [v for words in simple_commands(command) if (v := judge(words))]
if verdicts:
    decision, reason = next((v for v in verdicts if v[0] == "deny"), verdicts[0])
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": decision,
        "permissionDecisionReason": f"{reason} (project hook: guard-git)",
    }}))
