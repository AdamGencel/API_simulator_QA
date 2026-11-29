from collections.abc import Callable
from decimal import Decimal

import pytest

from bvnk_api.api import TradingApi
from bvnk_api.assertions import (
    assert_account_unchanged,
    assert_quote_request_rejected,
    rejection_of,
    require_wallets_ready_to_trade,
)
from bvnk_api.models import Quote, Wallet

_SOURCE_CURRENCY = "ETH"
_TARGET_CURRENCY = "TRX"
_SOURCE_AMOUNT = Decimal("1")
# Wallet IDs are issued in sequence, three to an account, so no account holds one this large.
_UNKNOWN_WALLET_ID = 999_999_999
# Well formed, and the simulator's quote UUIDs are random, so no account holds this one.
_UNKNOWN_QUOTE_UUID = "00000000-0000-4000-8000-000000000000"


@pytest.mark.parametrize(
    "send_wallet_or_quote_request",
    [
        pytest.param(
            lambda api, wallet_id, quote_uuid: api.get_wallet(wallet_id), id="read-wallet"
        ),
        pytest.param(lambda api, wallet_id, quote_uuid: api.get_quote(quote_uuid), id="read-quote"),
        pytest.param(
            lambda api, wallet_id, quote_uuid: api.accept_quote(quote_uuid), id="accept-quote"
        ),
    ],
)
def test_other_accounts_wallet_or_quote_is_rejected_as_unknown_with_404_and_changes_nothing(
    api: TradingApi,
    wallets_before: dict[str, Wallet],
    quotes_before: list[Quote],
    other_account_api: TradingApi,
    other_account_wallets_before: dict[str, Wallet],
    send_wallet_or_quote_request: Callable[[TradingApi, int, str], object],
) -> None:
    other_source, other_target = require_wallets_ready_to_trade(
        other_account_wallets_before, _SOURCE_CURRENCY, _TARGET_CURRENCY, _SOURCE_AMOUNT
    )
    other_quote = other_account_api.create_quote_between_wallets(
        other_source, other_target, _SOURCE_AMOUNT
    )
    unknown_rejection = rejection_of(
        lambda: send_wallet_or_quote_request(api, _UNKNOWN_WALLET_ID, _UNKNOWN_QUOTE_UUID)
    )

    other_account_rejection = rejection_of(
        lambda: send_wallet_or_quote_request(api, other_source.id, other_quote.uuid)
    )

    assert unknown_rejection.status == 404
    assert other_account_rejection.status == unknown_rejection.status
    assert other_account_rejection.body == unknown_rejection.body
    assert_account_unchanged(
        other_account_api, [other_quote], other_account_wallets_before.values()
    )
    assert_account_unchanged(api, quotes_before, wallets_before.values())


@pytest.mark.parametrize(
    "pick_source_and_target",
    [
        pytest.param(
            lambda own_source, own_target, other_source, other_target: (other_source, own_target),
            id="other-accounts-source-wallet",
        ),
        pytest.param(
            lambda own_source, own_target, other_source, other_target: (own_source, other_target),
            id="other-accounts-target-wallet",
        ),
        pytest.param(
            lambda own_source, own_target, other_source, other_target: (other_source, other_target),
            id="other-accounts-source-and-target-wallets",
        ),
    ],
)
def test_quote_request_naming_the_other_accounts_wallet_is_rejected_with_400_and_changes_nothing(
    api: TradingApi,
    wallets_before: dict[str, Wallet],
    quotes_before: list[Quote],
    other_account_api: TradingApi,
    other_account_wallets_before: dict[str, Wallet],
    other_account_quotes_before: list[Quote],
    pick_source_and_target: Callable[[Wallet, Wallet, Wallet, Wallet], tuple[Wallet, Wallet]],
) -> None:
    own_source, own_target = require_wallets_ready_to_trade(
        wallets_before, _SOURCE_CURRENCY, _TARGET_CURRENCY, _SOURCE_AMOUNT
    )
    other_source, other_target = require_wallets_ready_to_trade(
        other_account_wallets_before, _SOURCE_CURRENCY, _TARGET_CURRENCY, _SOURCE_AMOUNT
    )
    source, target = pick_source_and_target(own_source, own_target, other_source, other_target)

    assert_quote_request_rejected(
        lambda: api.create_quote_between_wallets(source, target, _SOURCE_AMOUNT), statuses=(400,)
    )

    assert_account_unchanged(
        other_account_api, other_account_quotes_before, other_account_wallets_before.values()
    )
    assert_account_unchanged(api, quotes_before, wallets_before.values())
