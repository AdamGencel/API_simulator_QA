import os
from dataclasses import dataclass

# The recruiter's email named this host; the brief's host returns 404 for every path.
_DEFAULT_BASE_URL = "https://qa-simulator.test.bvnk.com"
# Calls took a median 0.06 s and at most 0.21 s; this bound only stops a hung call stalling the run.
_DEFAULT_REQUEST_TIMEOUT_SECONDS = 10.0
# Three times the roughly 5 seconds the simulator takes to settle a trade.
_DEFAULT_SETTLEMENT_TIMEOUT_SECONDS = 15.0
_DEFAULT_POLL_INTERVAL_SECONDS = 0.5


@dataclass(frozen=True)
class Settings:
    base_url: str
    request_timeout_seconds: float
    settlement_timeout_seconds: float
    poll_interval_seconds: float


def load_settings() -> Settings:
    """BVNK_* environment settings, or the defaults; a non-numeric duration raises ValueError."""
    return Settings(
        base_url=os.environ.get("BVNK_BASE_URL", _DEFAULT_BASE_URL),
        request_timeout_seconds=_seconds_from_env(
            "BVNK_REQUEST_TIMEOUT_SECONDS", _DEFAULT_REQUEST_TIMEOUT_SECONDS
        ),
        settlement_timeout_seconds=_seconds_from_env(
            "BVNK_SETTLEMENT_TIMEOUT_SECONDS", _DEFAULT_SETTLEMENT_TIMEOUT_SECONDS
        ),
        poll_interval_seconds=_seconds_from_env(
            "BVNK_POLL_INTERVAL_SECONDS", _DEFAULT_POLL_INTERVAL_SECONDS
        ),
    )


def _seconds_from_env(variable: str, default: float) -> float:
    value = os.environ.get(variable)
    if value is None:
        return default
    try:
        return float(value)
    except ValueError:
        raise ValueError(f"{variable} must be a number of seconds, got {value!r}") from None
