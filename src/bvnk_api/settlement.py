import time
from datetime import UTC, datetime

import allure

from bvnk_api.api import TradingApi
from bvnk_api.config import Settings
from bvnk_api.models import Quote, QuoteState


# Not an AssertionError: known_defects.py files a marked test's failed assertions under its bug ID.
class SettlementError(Exception):
    """A wait that ended without the state awaited: a broken step, not a failed assertion."""


def wait_for_settlement(api: TradingApi, quote_uuid: str, settings: Settings) -> Quote:
    """Return the settled quote; raise SettlementError on any other final state or the timeout."""
    with allure.step(f"Wait for quote {quote_uuid} to settle"):
        quote = _poll_until_final(
            api, quote_uuid, settings, timeout_seconds=settings.settlement_timeout_seconds
        )
        return _require_awaited_state(quote, reached=quote.is_settled, awaited="settling")


def wait_for_expiry(api: TradingApi, quote: Quote, settings: Settings) -> Quote:
    """Return the expired quote; raise SettlementError on any other final state or the timeout."""
    with allure.step(f"Wait for quote {quote.uuid} to expire"):
        # The expiry is on the simulator's clock: skew against this machine's shifts the deadline.
        seconds_until_expiry = (quote.acceptance_expires_at - datetime.now(UTC)).total_seconds()
        final_quote = _poll_until_final(
            api,
            quote.uuid,
            settings,
            timeout_seconds=seconds_until_expiry + settings.settlement_timeout_seconds,
        )
        return _require_awaited_state(
            final_quote, reached=final_quote.is_expired, awaited="expiring"
        )


def wait_for_final_state(api: TradingApi, quote_uuid: str, settings: Settings) -> Quote:
    """Return the quote in whatever final state it reaches; raise SettlementError on the timeout."""
    with allure.step(f"Wait for quote {quote_uuid} to reach a final state"):
        return _poll_until_final(
            api, quote_uuid, settings, timeout_seconds=settings.settlement_timeout_seconds
        )


def _require_awaited_state(quote: Quote, *, reached: bool, awaited: str) -> Quote:
    if not reached:
        raise SettlementError(f"Quote {quote.uuid} reached {quote.state} instead of {awaited}")
    return quote


def _poll_until_final(
    api: TradingApi, quote_uuid: str, settings: Settings, *, timeout_seconds: float
) -> Quote:
    started = time.monotonic()
    last_state: QuoteState | None = None
    while True:
        quote = api.get_quote(quote_uuid)
        elapsed = time.monotonic() - started
        if quote.state != last_state:
            with allure.step(f"State {quote.state} after {elapsed:.1f} s"):
                pass
            last_state = quote.state
        if quote.is_final:
            return quote
        if elapsed >= timeout_seconds:
            raise SettlementError(
                f"Quote {quote_uuid} did not reach a final state within "
                f"{timeout_seconds:.1f} s; last state {quote.state}"
            )
        time.sleep(settings.poll_interval_seconds)  # noqa: TID251 the suite's one poll pause
