from decimal import Decimal

import pytest

from bvnk_api.api import TradingApi
from bvnk_api.assertions import assert_balance_changed, assert_other_wallets_unchanged
from bvnk_api.config import Settings
from bvnk_api.models import ACCEPTED_STATE, Wallet
from bvnk_api.settlement import wait_for_settlement


@pytest.mark.parametrize(
    ("source_currency", "target_currency", "source_amount"),
    [pytest.param("ETH", "TRX", Decimal("1"), id="1-ETH-to-TRX")],
)
def test_settled_trade_moves_only_its_two_wallets_by_the_quoted_amounts(
    api: TradingApi,
    settings: Settings,
    opening_wallets: dict[str, Wallet],
    source_currency: str,
    target_currency: str,
    source_amount: Decimal,
) -> None:
    source_before = opening_wallets[source_currency]
    target_before = opening_wallets[target_currency]
    quote = api.create_quote(
        source_currency=source_currency,
        target_currency=target_currency,
        source_wallet_id=source_before.id,
        target_wallet_id=target_before.id,
        source_amount=source_amount,
    )

    accepted_quote = api.accept_quote(quote.uuid)
    wait_for_settlement(api, quote.uuid, settings)

    source_after = api.get_wallet(source_before.id)
    target_after = api.get_wallet(target_before.id)
    wallets_after = api.list_wallets()
    assert accepted_quote.state == ACCEPTED_STATE
    assert_balance_changed(source_before, source_after, by=-source_amount)
    assert_balance_changed(target_before, target_after, by=quote.output_amount)
    assert_other_wallets_unchanged(
        opening_wallets.values(), wallets_after, traded=(source_before, target_before)
    )
