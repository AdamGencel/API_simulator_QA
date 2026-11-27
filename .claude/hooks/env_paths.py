"""The one definition of a secrets file, shared by the project hooks."""

import re

_ENV_FILE = re.compile(r"(?:^|[/<=:])\.env(?:\.[\w.-]+)?\*?$")
_TEMPLATE = re.compile(r"\.env\.(?:example|sample|template)$")


def is_env_file(path: str) -> bool:
    """True for `.env`, `.env.local`, `./.env` and the like; false for `.env.example`."""
    return bool(_ENV_FILE.search(path)) and not _TEMPLATE.search(path)
