"""Read a PreToolUse tool call from stdin and answer it in the form the harness expects."""

import json
import sys
from typing import Any, Literal

Decision = Literal["ask", "deny"]


def read_tool_call() -> dict[str, Any]:
    tool_call: dict[str, Any] = json.load(sys.stdin)
    return tool_call


def tool_arguments(tool_call: dict[str, Any]) -> dict[str, Any]:
    arguments: dict[str, Any] = tool_call.get("tool_input", {})
    return arguments


def bash_command(tool_call: dict[str, Any]) -> str:
    return str(tool_arguments(tool_call).get("command", ""))


def print_decision(decision: Decision, reason: str, hook_name: str) -> None:
    """Ask about or deny the tool call, giving the reason and the hook's name."""
    output = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": f"{reason} (project hook: {hook_name})",
        }
    }
    print(json.dumps(output))
