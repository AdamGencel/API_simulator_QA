"""Split a Bash command into simple commands; quoted text stays whole, never read as a command."""

import os
import re
import shlex

_OPERATORS = ";&|()\n"
_OPERATOR_CHARACTER = f"[{re.escape(_OPERATORS)}]"
_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_PREFIXES = {
    "sudo",
    "command",
    "exec",
    "time",
    "nohup",
    "then",
    "do",
    "else",
    "elif",
    "if",
    "while",
    "until",
    "!",
    "{",
}


def _tokens(command: str) -> list[str]:
    lexer = shlex.shlex(command, posix=True, punctuation_chars=_OPERATORS)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    return list(lexer)


def simple_commands(command: str) -> list[list[str]]:
    """Each simple command's words, minus leading assignments, keywords and wrappers like `sudo`."""
    try:
        tokens = _tokens(command)
    except ValueError:
        tokens = re.split(rf"\s+|(?={_OPERATOR_CHARACTER})|(?<={_OPERATOR_CHARACTER})", command)
    commands: list[list[str]] = []
    current: list[str] = []
    for token in tokens + [";"]:
        if token and all(character in _OPERATORS for character in token):
            if current:
                commands.append(current)
            current = []
        elif token:
            current.append(token)
    for words in commands:
        while words and (_ASSIGNMENT.match(words[0]) or words[0] in _PREFIXES or words[0] == "$"):
            words.pop(0)
    return [words for words in commands if words]


def all_words(command: str) -> list[str]:
    return [word for words in simple_commands(command) for word in words]


def program_name(words: list[str]) -> str:
    return os.path.basename(words[0])
