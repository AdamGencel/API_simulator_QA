from collections.abc import Callable
from decimal import Decimal

import pytest

from bvnk_api.api import TradingApi
from bvnk_api.assertions import (
    assert_account_unchanged,
    rejection_of,
    require_wallets_ready_to_trade,
)
from bvnk_api.models import Quote, Wallet

_SOURCE_CURRENCY = "ETH"
_TARGET_CURRENCY = "TRX"
_SOURCE_AMOUNT = Decimal("1")
# A real token's shape, held by no account, so only a lookup of the token can reject it.
_INVALID_TOKEN = "0" * 64


@pytest.mark.parametrize(
    "token",
    [
        pytest.param(None, id="no-token"),
        pytest.param(_INVALID_TOKEN, id="invalid-token"),
    ],
)
@pytest.mark.parametrize(
    "send_protected_request",
    # The operations the OpenAPI snapshot marks with bearer security.
    [
        pytest.param(lambda api, source, target, quote: api.list_wallets(), id="list-wallets"),
        pytest.param(
            lambda api, source, target, quote: api.get_wallet(source.id), id="read-wallet"
        ),
        pytest.param(lambda api, source, target, quote: api.list_quotes(), id="list-quotes"),
        pytest.param(
            lambda api, source, target, quote: api.create_quote_between_wallets(
                source, target, _SOURCE_AMOUNT
            ),
            id="request-quote",
        ),
        pytest.param(lambda api, source, target, quote: api.get_quote(quote.uuid), id="read-quote"),
        pytest.param(
            lambda api, source, target, quote: api.accept_quote(quote.uuid), id="accept-quote"
        ),
        pytest.param(lambda api, source, target, quote: api.echo({}), id="echo"),
    ],
)
def test_protected_request_without_a_valid_token_is_rejected_with_401_and_changes_nothing(
    api: TradingApi,
    wallets_before: dict[str, Wallet],
    send_protected_request: Callable[[TradingApi, Wallet, Wallet, Quote], object],
    token: str | None,
) -> None:
    source, target = require_wallets_ready_to_trade(
        wallets_before, _SOURCE_CURRENCY, _TARGET_CURRENCY, _SOURCE_AMOUNT
    )
    quote = api.create_quote_between_wallets(source, target, _SOURCE_AMOUNT)
    api_without_valid_token = api.with_token(token)

    rejection = rejection_of(
        lambda: send_protected_request(api_without_valid_token, source, target, quote)
    )

    assert rejection.status == 401
    assert_account_unchanged(api, [quote], wallets_before.values())
