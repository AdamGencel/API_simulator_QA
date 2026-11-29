from decimal import Decimal

import pytest

from bvnk_api.api import TradingApi
from bvnk_api.assertions import (
    assert_other_wallets_unchanged,
    assert_quote_request_rejected,
    require_wallets_ready_to_trade,
)
from bvnk_api.models import Wallet

# The simulator never rejects this request, so the spec accepts either code a valid fix returns.
_REJECTION_STATUSES = (400, 422)


@pytest.mark.known_bug("BUG-04")
def test_negative_source_amount_is_rejected_without_creating_a_quote(
    api: TradingApi, wallets_before: dict[str, Wallet]
) -> None:
    valid_source_amount = Decimal("1")
    source, target = require_wallets_ready_to_trade(
        wallets_before, "ETH", "TRX", valid_source_amount
    )
    quotes_before = api.list_quotes()

    assert_quote_request_rejected(
        lambda: api.create_quote(
            source_currency=source.currency,
            target_currency=target.currency,
            source_wallet_id=source.id,
            target_wallet_id=target.id,
            source_amount=-valid_source_amount,
        ),
        statuses=_REJECTION_STATUSES,
    )

    quotes_after = api.list_quotes()
    wallets_after = api.list_wallets()
    assert quotes_after == quotes_before
    assert_other_wallets_unchanged(wallets_before.values(), wallets_after, traded=())
