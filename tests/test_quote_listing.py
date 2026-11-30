from decimal import Decimal

from bvnk_api.api import TradingApi
from bvnk_api.assertions import assert_quotes_listed, require_wallets_ready_to_trade
from bvnk_api.config import Settings
from bvnk_api.models import Wallet
from bvnk_api.settlement import wait_for_settlement

_SOURCE_CURRENCY = "ETH"
_TARGET_CURRENCY = "TRX"
_SOURCE_AMOUNT = Decimal("1")
_SECOND_SOURCE_AMOUNT = Decimal("2")


def test_quotes_an_account_created_are_listed_as_created(
    api: TradingApi, wallets_before: dict[str, Wallet]
) -> None:
    # Quotes reserve no funds, so the larger amount covers both.
    source, target = require_wallets_ready_to_trade(
        wallets_before, _SOURCE_CURRENCY, _TARGET_CURRENCY, _SECOND_SOURCE_AMOUNT
    )
    first_quote = api.create_quote_between_wallets(source, target, _SOURCE_AMOUNT)
    second_quote = api.create_quote_between_wallets(source, target, _SECOND_SOURCE_AMOUNT)

    listed = api.list_quotes()

    assert_quotes_listed(listed, [first_quote, second_quote])


def test_accepted_trade_is_listed_in_its_settled_state(
    api: TradingApi, settings: Settings, wallets_before: dict[str, Wallet]
) -> None:
    source, target = require_wallets_ready_to_trade(
        wallets_before, _SOURCE_CURRENCY, _TARGET_CURRENCY, _SOURCE_AMOUNT
    )
    quote = api.create_quote_between_wallets(source, target, _SOURCE_AMOUNT)
    api.accept_quote(quote.uuid)
    settled_quote = wait_for_settlement(api, quote.uuid, settings)

    listed = api.list_quotes()

    assert_quotes_listed(listed, [settled_quote])


def test_each_account_lists_only_its_own_quotes(
    api: TradingApi,
    wallets_before: dict[str, Wallet],
    other_account_api: TradingApi,
    other_account_wallets_before: dict[str, Wallet],
) -> None:
    source, target = require_wallets_ready_to_trade(
        wallets_before, _SOURCE_CURRENCY, _TARGET_CURRENCY, _SOURCE_AMOUNT
    )
    other_source, other_target = require_wallets_ready_to_trade(
        other_account_wallets_before, _SOURCE_CURRENCY, _TARGET_CURRENCY, _SOURCE_AMOUNT
    )
    own_quote = api.create_quote_between_wallets(source, target, _SOURCE_AMOUNT)
    other_account_quote = other_account_api.create_quote_between_wallets(
        other_source, other_target, _SOURCE_AMOUNT
    )

    listed = api.list_quotes()
    other_account_listed = other_account_api.list_quotes()

    assert_quotes_listed(listed, [own_quote])
    assert_quotes_listed(other_account_listed, [other_account_quote])
