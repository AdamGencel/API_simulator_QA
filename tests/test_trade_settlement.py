from decimal import Decimal

import pytest

from bvnk_api.api import TradingApi
from bvnk_api.assertions import (
    assert_balance_changed,
    assert_doubled_fee_is_caught,
    assert_fee_and_price,
    assert_other_wallets_unchanged,
    assert_quote_matches_request,
    require_wallets_ready_to_trade,
)
from bvnk_api.config import Settings
from bvnk_api.models import ACCEPTED_STATE, Wallet
from bvnk_api.settlement import wait_for_settlement


@pytest.mark.parametrize(
    ("source_currency", "target_currency", "source_amount", "price_check_must_fail"),
    [
        pytest.param("ETH", "TRX", Decimal("1"), True, id="1-ETH-to-TRX"),
        pytest.param("TRX", "USDT", Decimal("420"), True, id="420-TRX-to-USDT"),
        # The fee moves the output by about 1.6 tolerances, under the 2 a doubled fee needs.
        pytest.param("TRX", "ETH", Decimal("987"), False, id="987-TRX-to-ETH"),
    ],
)
def test_accepted_trade_settles_at_the_correct_fee_and_price_moving_only_its_two_wallets(
    api: TradingApi,
    settings: Settings,
    wallets_before: dict[str, Wallet],
    source_currency: str,
    target_currency: str,
    source_amount: Decimal,
    price_check_must_fail: bool,
) -> None:
    source_before, target_before = require_wallets_ready_to_trade(
        wallets_before, source_currency, target_currency, source_amount
    )
    quote = api.create_quote(
        source_currency=source_currency,
        target_currency=target_currency,
        source_wallet_id=source_before.id,
        target_wallet_id=target_before.id,
        source_amount=source_amount,
    )
    assert_quote_matches_request(
        quote, source=source_before, target=target_before, source_amount=source_amount
    )

    accepted_quote = api.accept_quote(quote.uuid)
    wait_for_settlement(api, quote.uuid, settings)

    source_after = api.get_wallet(source_before.id)
    target_after = api.get_wallet(target_before.id)
    wallets_after = api.list_wallets()
    assert accepted_quote.state == ACCEPTED_STATE
    assert_fee_and_price(
        quote, source_amount=source_amount, target_precision=target_before.precision
    )
    assert_balance_changed(source_before, source_after, by=-source_amount)
    assert_balance_changed(target_before, target_after, by=quote.output_amount)
    assert_other_wallets_unchanged(
        wallets_before.values(), wallets_after, traded=(source_before, target_before)
    )
    assert_doubled_fee_is_caught(
        quote,
        source_amount=source_amount,
        target_precision=target_before.precision,
        price_check_must_fail=price_check_must_fail,
    )
