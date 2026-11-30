from decimal import Decimal

import pytest

from bvnk_api.api import TradingApi
from bvnk_api.assertions import (
    assert_fee_and_price_of_every_quote,
    assert_price_is_target_units_per_source_unit,
    assert_quote_matches_target_amount_request,
    assert_removed_and_doubled_fees_are_caught,
    assert_service_fee_to_source_precision,
    assert_trade_moved_only_its_two_wallets,
    require_wallets_ready_to_trade,
)
from bvnk_api.config import Settings
from bvnk_api.models import ACCEPTED_STATE, Quote, Wallet
from bvnk_api.settlement import wait_for_settlement

_LOW_VALUE_SOURCE_CURRENCY = "TRX"
_LOW_VALUE_TARGET_CURRENCY = "ETH"
_LOW_VALUE_SOURCE_AMOUNT = Decimal("987")
# Spec, Money rules: a half-rate fee failed 5 of 30 live quotes, so 30 catch it ~99.6% of the time.
_LOW_VALUE_QUOTE_COUNT = 30

_TARGET_AMOUNT_SOURCE_CURRENCY = "ETH"
_TARGET_AMOUNT_TARGET_CURRENCY = "TRX"
_TARGET_AMOUNT = Decimal("1000")
# The source amount is unknown until quoted; 1000 TRX cost 0.07957785 ETH in discovery.
_SOURCE_BALANCE_FOR_TARGET_AMOUNT = Decimal("1")


def test_service_fee_is_deducted_on_every_one_of_30_low_value_quotes(
    api: TradingApi, wallets_before: dict[str, Wallet]
) -> None:
    source, target = require_wallets_ready_to_trade(
        wallets_before,
        _LOW_VALUE_SOURCE_CURRENCY,
        _LOW_VALUE_TARGET_CURRENCY,
        _LOW_VALUE_SOURCE_AMOUNT,
    )

    quotes = _create_quotes(
        api, source, target, _LOW_VALUE_SOURCE_AMOUNT, count=_LOW_VALUE_QUOTE_COUNT
    )

    assert_fee_and_price_of_every_quote(
        quotes, source_amount=_LOW_VALUE_SOURCE_AMOUNT, target_precision=target.precision
    )
    assert_removed_and_doubled_fees_are_caught(
        quotes, source_amount=_LOW_VALUE_SOURCE_AMOUNT, target_precision=target.precision
    )


def test_target_amount_trade_settles_for_exactly_the_target_amount_at_the_correct_fee(
    api: TradingApi, settings: Settings, wallets_before: dict[str, Wallet]
) -> None:
    source_before, target_before = require_wallets_ready_to_trade(
        wallets_before,
        _TARGET_AMOUNT_SOURCE_CURRENCY,
        _TARGET_AMOUNT_TARGET_CURRENCY,
        _SOURCE_BALANCE_FOR_TARGET_AMOUNT,
    )
    quote = api.create_quote_between_wallets(
        source_before, target_before, target_amount=_TARGET_AMOUNT
    )
    assert_quote_matches_target_amount_request(
        quote, source=source_before, target=target_before, target_amount=_TARGET_AMOUNT
    )

    accepted_quote = api.accept_quote(quote.uuid)
    wait_for_settlement(api, quote.uuid, settings)

    assert accepted_quote.state == ACCEPTED_STATE
    assert_service_fee_to_source_precision(quote, source_precision=source_before.precision)
    assert_trade_moved_only_its_two_wallets(
        api,
        wallets_before.values(),
        source=source_before,
        target=target_before,
        source_amount=quote.source_amount,
        output_amount=_TARGET_AMOUNT,
    )


@pytest.mark.known_bug("BUG-07")
def test_target_amount_quote_price_is_target_units_per_source_unit(
    api: TradingApi, wallets_before: dict[str, Wallet]
) -> None:
    source, target = require_wallets_ready_to_trade(
        wallets_before,
        _TARGET_AMOUNT_SOURCE_CURRENCY,
        _TARGET_AMOUNT_TARGET_CURRENCY,
        _SOURCE_BALANCE_FOR_TARGET_AMOUNT,
    )

    quote = api.create_quote_between_wallets(source, target, target_amount=_TARGET_AMOUNT)

    assert_price_is_target_units_per_source_unit(
        quote,
        target_amount=_TARGET_AMOUNT,
        source_precision=source.precision,
        target_precision=target.precision,
    )


def _create_quotes(
    api: TradingApi, source: Wallet, target: Wallet, source_amount: Decimal, *, count: int
) -> list[Quote]:
    """Request `count` quotes of `source_amount` from source to target; accept none."""
    return [api.create_quote_between_wallets(source, target, source_amount) for _ in range(count)]
