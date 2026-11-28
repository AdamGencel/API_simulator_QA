import time

import allure

from bvnk_api.api import TradingApi
from bvnk_api.config import Settings
from bvnk_api.models import Quote, QuoteState


class SettlementError(AssertionError):
    """A trade that did not settle: a failed expectation, not a broken test."""


def wait_for_settlement(api: TradingApi, quote_uuid: str, settings: Settings) -> Quote:
    """Poll until the quote settles and return it; fail on any other final state or the timeout."""
    with allure.step(f"Wait for quote {quote_uuid} to settle"):
        quote = _poll_until_final(api, quote_uuid, settings)
        if not quote.is_settled:
            raise SettlementError(f"Quote {quote_uuid} reached {quote.state} instead of settling")
        return quote


def _poll_until_final(api: TradingApi, quote_uuid: str, settings: Settings) -> Quote:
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
        if elapsed >= settings.settlement_timeout_seconds:
            raise SettlementError(
                f"Quote {quote_uuid} did not reach a final state within "
                f"{settings.settlement_timeout_seconds} s; last state {quote.state}"
            )
        time.sleep(settings.poll_interval_seconds)  # noqa: TID251 the suite's one poll pause
