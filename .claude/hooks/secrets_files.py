"""The one definition of a secrets file, shared by the project hooks."""

import re

_SECRETS_FILE = re.compile(r"(?:^|[/<=:])\.env(?:\.[\w.-]+)?\*?$")
_TEMPLATE = re.compile(r"\.env\.(?:example|sample|template)$")


def is_secrets_file(path: str) -> bool:
    """True for `.env`, `.env.local` and the like; false for templates such as `.env.example`."""
    return bool(_SECRETS_FILE.search(path)) and not _TEMPLATE.search(path)
