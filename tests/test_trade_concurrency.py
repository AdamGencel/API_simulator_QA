import time
from collections.abc import Iterable
from datetime import timedelta
from decimal import Decimal

import pytest

from bvnk_api.api import ApiError, TradingApi
from bvnk_api.assertions import (
    PreconditionError,
    assert_balance_changed,
    assert_no_negative_balance,
    assert_other_wallets_unchanged,
    require_wallets_ready_to_trade,
)
from bvnk_api.config import Settings
from bvnk_api.models import ACCEPTANCE_WINDOW, ACCEPTED_STATE, Quote, Wallet
from bvnk_api.settlement import wait_for_final_state, wait_for_settlement

# The simulator never rejects this acceptance: its refusal statuses elsewhere, plus the usual 409.
_REJECTION_STATUSES = (400, 409, 412, 422)
# The simulator stamps quote times in whole seconds, so a quote may expire up to 1 s early.
_WHOLE_SECOND_TIMESTAMP_ROUNDING = timedelta(seconds=1)


@pytest.mark.known_bug("BUG-01")
def test_source_wallet_is_debited_by_both_source_amounts_when_two_trades_overlap(
    api: TradingApi, settings: Settings, wallets_before: dict[str, Wallet]
) -> None:
    # Different amounts, so a wrong final balance shows which debit was kept.
    first_source_amount, second_source_amount = Decimal("1"), Decimal("2")
    both_source_amounts = first_source_amount + second_source_amount
    source, first_target = require_wallets_ready_to_trade(
        wallets_before, "ETH", "TRX", both_source_amounts
    )
    _, second_target = require_wallets_ready_to_trade(
        wallets_before, "ETH", "USDT", second_source_amount
    )
    first_quote = _create_quote(api, source, first_target, first_source_amount)
    second_quote = _create_quote(api, source, second_target, second_source_amount)

    _settle_two_overlapping_trades(api, settings, first_quote.uuid, second_quote.uuid)

    source_after = api.get_wallet(source.id)
    assert_balance_changed(source, source_after, by=-both_source_amounts)


@pytest.mark.known_bug("BUG-02")
def test_target_wallet_is_credited_with_both_output_amounts_when_two_trades_overlap(
    api: TradingApi, settings: Settings, wallets_before: dict[str, Wallet]
) -> None:
    first_source_amount, second_source_amount = Decimal("1"), Decimal("100")
    first_source, target = require_wallets_ready_to_trade(
        wallets_before, "ETH", "TRX", first_source_amount
    )
    second_source, _ = require_wallets_ready_to_trade(
        wallets_before, "USDT", "TRX", second_source_amount
    )
    first_quote = _create_quote(api, first_source, target, first_source_amount)
    second_quote = _create_quote(api, second_source, target, second_source_amount)

    _settle_two_overlapping_trades(api, settings, first_quote.uuid, second_quote.uuid)

    target_after = api.get_wallet(target.id)
    assert_balance_changed(
        target, target_after, by=first_quote.output_amount + second_quote.output_amount
    )


@pytest.mark.known_bug("BUG-03")
def test_quote_accepted_after_its_funds_were_spent_does_not_settle_or_leave_a_negative_balance(
    api: TradingApi, settings: Settings, wallets_before: dict[str, Wallet]
) -> None:
    source_amount = Decimal("3")
    source, stale_target = require_wallets_ready_to_trade(
        wallets_before, "ETH", "USDT", source_amount
    )
    _, spending_target = require_wallets_ready_to_trade(wallets_before, "ETH", "TRX", source_amount)
    stale_quote_requested_at = time.monotonic()
    stale_quote = _create_quote(api, source, stale_target, source_amount)
    spending_quote = _create_quote(api, source, spending_target, source_amount)
    api.accept_quote(spending_quote.uuid)
    wait_for_settlement(api, spending_quote.uuid, settings)
    wallets_after_spending = api.list_wallets()
    _require_short_of_funds(wallets_after_spending, source, source_amount)

    stale_trade_settled = _accept_and_return_whether_settled(
        api, settings, stale_quote.uuid, requested_at=stale_quote_requested_at
    )

    wallets_after = api.list_wallets()
    assert_no_negative_balance(wallets_after)
    assert not stale_trade_settled, (
        f"quote {stale_quote.uuid} settled without the funds: source {source.currency} "
        f"wallet {source.id} held less than its source amount of {source_amount}"
    )
    assert_other_wallets_unchanged(wallets_after_spending, wallets_after, traded=())


def _create_quote(api: TradingApi, source: Wallet, target: Wallet, source_amount: Decimal) -> Quote:
    return api.create_quote(
        source_currency=source.currency,
        target_currency=target.currency,
        source_wallet_id=source.id,
        target_wallet_id=target.id,
        source_amount=source_amount,
    )


def _settle_two_overlapping_trades(
    api: TradingApi, settings: Settings, first_quote_uuid: str, second_quote_uuid: str
) -> None:
    """Accept both quotes and wait for both to settle; PreconditionError if they did not overlap."""
    api.accept_quote(first_quote_uuid)
    api.accept_quote(second_quote_uuid)
    first_quote_now = api.get_quote(first_quote_uuid)
    if first_quote_now.state != ACCEPTED_STATE:
        raise PreconditionError(
            f"quote {first_quote_uuid} was {first_quote_now.state}, not {ACCEPTED_STATE}, "
            f"once quote {second_quote_uuid} was accepted, so the two trades did not overlap"
        )
    wait_for_settlement(api, first_quote_uuid, settings)
    wait_for_settlement(api, second_quote_uuid, settings)


def _require_short_of_funds(
    wallets: Iterable[Wallet], source: Wallet, source_amount: Decimal
) -> None:
    """Raise PreconditionError unless the source wallet holds less than the source amount."""
    source_after_spending = next(wallet for wallet in wallets if wallet.id == source.id)
    if source_after_spending.balance >= source_amount:
        raise PreconditionError(
            f"source {source.currency} wallet {source.id} holds "
            f"{source_after_spending.balance} after the spending trade settled, "
            f"not less than the stale quote's {source_amount}"
        )


def _accept_and_return_whether_settled(
    api: TradingApi, settings: Settings, quote_uuid: str, *, requested_at: float
) -> bool:
    """Accept the quote; return whether it settled, False if rejected; PreconditionError if late."""
    try:
        api.accept_quote(quote_uuid)
    except ApiError as rejection:
        if rejection.status not in _REJECTION_STATUSES:
            raise
        _require_rejected_inside_acceptance_window(rejection, requested_at=requested_at)
        return False
    return wait_for_final_state(api, quote_uuid, settings).is_settled


def _require_rejected_inside_acceptance_window(rejection: ApiError, *, requested_at: float) -> None:
    """Raise PreconditionError if the rejection came too late to rule out the quote's expiry."""
    # Timed from before the quote request, so the age can only be overstated.
    age_seconds = time.monotonic() - requested_at
    earliest_expiry_age = ACCEPTANCE_WINDOW - _WHOLE_SECOND_TIMESTAMP_ROUNDING
    if age_seconds >= earliest_expiry_age.total_seconds():
        raise PreconditionError(
            f"the acceptance was rejected {age_seconds:.1f} s after the quote was requested, "
            f"not before {earliest_expiry_age.total_seconds():.0f} s, the earliest its "
            f"{ACCEPTANCE_WINDOW.total_seconds():.0f} s acceptance window can close "
            f"on whole-second timestamps, so the rejection may be the quote's expiry: {rejection}"
        )
