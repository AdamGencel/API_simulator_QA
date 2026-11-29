import time
from decimal import Decimal

import pytest

from bvnk_api.api import TradingApi
from bvnk_api.assertions import (
    assert_acceptance_rejected,
    assert_account_unchanged,
    assert_quote_lasted_its_window,
    assert_quote_matches_request,
    assert_quote_request_rejected,
    assert_trade_moved_only_its_two_wallets,
    require_wallets_ready_to_trade,
)
from bvnk_api.config import Settings
from bvnk_api.models import Quote, Wallet
from bvnk_api.settlement import wait_for_expiry, wait_for_settlement

_SOURCE_CURRENCY = "ETH"
_TARGET_CURRENCY = "TRX"
_SOURCE_AMOUNT = Decimal("1")


@pytest.mark.slow
def test_expired_quote_cannot_be_accepted(
    api: TradingApi, settings: Settings, wallets_before: dict[str, Wallet]
) -> None:
    source, target = require_wallets_ready_to_trade(
        wallets_before, _SOURCE_CURRENCY, _TARGET_CURRENCY, _SOURCE_AMOUNT
    )
    requested_at = time.monotonic()
    quote = api.create_quote_between_wallets(source, target, _SOURCE_AMOUNT)
    expired_quote = wait_for_expiry(api, quote, settings)
    assert_quote_lasted_its_window(quote.uuid, requested_at=requested_at)

    assert_acceptance_rejected(lambda: api.accept_quote(quote.uuid), statuses=(412,))

    assert_account_unchanged(api, [expired_quote], wallets_before.values())


def test_second_acceptance_is_rejected_and_the_quote_settles_as_one_trade(
    api: TradingApi, settings: Settings, wallets_before: dict[str, Wallet]
) -> None:
    source, target = require_wallets_ready_to_trade(
        wallets_before, _SOURCE_CURRENCY, _TARGET_CURRENCY, _SOURCE_AMOUNT
    )
    quote = api.create_quote_between_wallets(source, target, _SOURCE_AMOUNT)
    api.accept_quote(quote.uuid)

    assert_acceptance_rejected(lambda: api.accept_quote(quote.uuid), statuses=(400,))
    wait_for_settlement(api, quote.uuid, settings)

    assert_trade_moved_only_its_two_wallets(
        api,
        wallets_before.values(),
        source=source,
        target=target,
        source_amount=_SOURCE_AMOUNT,
        output_amount=quote.output_amount,
    )


def test_quote_for_the_whole_source_balance_is_created(
    api: TradingApi, wallets_before: dict[str, Wallet]
) -> None:
    source, target = require_wallets_ready_to_trade(
        wallets_before, _SOURCE_CURRENCY, _TARGET_CURRENCY, _SOURCE_AMOUNT
    )

    quote = api.create_quote_between_wallets(source, target, source.balance)

    assert_quote_matches_request(quote, source=source, target=target, source_amount=source.balance)


def test_quote_for_one_unit_over_the_source_balance_is_rejected_with_412_and_changes_nothing(
    api: TradingApi, wallets_before: dict[str, Wallet], quotes_before: list[Quote]
) -> None:
    source, target = require_wallets_ready_to_trade(
        wallets_before, _SOURCE_CURRENCY, _TARGET_CURRENCY, _SOURCE_AMOUNT
    )
    one_unit_of_precision = Decimal(1).scaleb(-source.precision)
    one_unit_over_the_balance = source.balance + one_unit_of_precision

    assert_quote_request_rejected(
        lambda: api.create_quote_between_wallets(source, target, one_unit_over_the_balance),
        statuses=(412,),
    )

    assert_account_unchanged(api, quotes_before, wallets_before.values())
