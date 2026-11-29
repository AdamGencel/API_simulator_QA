from collections.abc import Callable, Iterable
from dataclasses import dataclass
from decimal import Decimal

import pytest

from bvnk_api.api import ApiError, TradingApi
from bvnk_api.assertions import (
    assert_other_wallets_unchanged,
    assert_quote_request_rejected,
    require_wallets_ready_to_trade,
)
from bvnk_api.models import Quote, Wallet

# Known-defect requests are quoted today, so no code was observed: either code a fix returns passes.
_REJECTION_STATUSES = (400, 422)
_VALID_SOURCE_AMOUNT = Decimal("1")


@dataclass(frozen=True)
class _QuoteRequest:
    """1 ETH to TRX between the account's own wallets: a valid request until a case breaks it."""

    source_currency: str = "ETH"
    target_currency: str = "TRX"
    source_wallet_currency: str = "ETH"
    target_wallet_currency: str = "TRX"
    source_amount: Decimal | None = _VALID_SOURCE_AMOUNT
    target_amount: Decimal | None = None


@pytest.mark.parametrize(
    ("quote_request", "rejection_statuses"),
    [
        pytest.param(_QuoteRequest(source_amount=Decimal("0")), (400,), id="zero-source-amount"),
        pytest.param(
            _QuoteRequest(target_amount=Decimal("1000")),
            (400,),
            id="both-source-and-target-amounts",
        ),
        pytest.param(
            _QuoteRequest(source_amount=None), (400,), id="neither-source-nor-target-amount"
        ),
        pytest.param(
            _QuoteRequest(source_wallet_currency="USDT"),
            (400,),
            id="source-currency-does-not-match-its-wallet",
        ),
        pytest.param(
            _QuoteRequest(target_wallet_currency="USDT"),
            (400,),
            id="target-currency-does-not-match-its-wallet",
        ),
        pytest.param(
            _QuoteRequest(source_amount=Decimal("-1")),
            _REJECTION_STATUSES,
            id="negative-source-amount",
            marks=pytest.mark.known_bug("BUG-04"),
        ),
        pytest.param(
            _QuoteRequest(target_currency="ETH", target_wallet_currency="ETH"),
            _REJECTION_STATUSES,
            id="same-source-and-target-currency",
            marks=pytest.mark.known_bug("BUG-05"),
        ),
        pytest.param(
            # A tenth of ETH's smallest unit, as ETH has 8 decimal places.
            _QuoteRequest(source_amount=Decimal("0.000000001")),
            _REJECTION_STATUSES,
            id="source-amount-below-the-currency-precision",
            marks=pytest.mark.known_bug("BUG-06"),
        ),
    ],
)
def test_invalid_quote_request_is_rejected_without_creating_a_quote(
    api: TradingApi,
    wallets_before: dict[str, Wallet],
    quote_request: _QuoteRequest,
    rejection_statuses: tuple[int, ...],
) -> None:
    source_wallet, target_wallet = require_wallets_ready_to_trade(
        wallets_before,
        quote_request.source_wallet_currency,
        quote_request.target_wallet_currency,
        _VALID_SOURCE_AMOUNT,
    )
    quotes_before = api.list_quotes()

    assert_quote_request_rejected(
        lambda: api.create_quote(
            source_currency=quote_request.source_currency,
            target_currency=quote_request.target_currency,
            source_wallet_id=source_wallet.id,
            target_wallet_id=target_wallet.id,
            source_amount=quote_request.source_amount,
            target_amount=quote_request.target_amount,
        ),
        statuses=rejection_statuses,
    )

    _assert_account_unchanged(api, quotes_before, wallets_before.values())


@pytest.mark.parametrize(
    "send_malformed_request",
    [
        pytest.param(lambda api: api.create_quote_with_body({}), id="empty-quote-request-body"),
        pytest.param(lambda api: api.get_wallet("not-a-wallet-id"), id="malformed-wallet-ID"),
        pytest.param(lambda api: api.get_quote("not-a-quote-id"), id="malformed-quote-ID-on-read"),
        pytest.param(
            lambda api: api.accept_quote("not-a-quote-id"), id="malformed-quote-ID-on-accept"
        ),
    ],
)
def test_malformed_request_is_rejected_with_422_and_changes_nothing(
    api: TradingApi,
    wallets_before: dict[str, Wallet],
    send_malformed_request: Callable[[TradingApi], object],
) -> None:
    quotes_before = api.list_quotes()

    with pytest.raises(ApiError) as rejection:
        send_malformed_request(api)

    assert rejection.value.status == 422
    _assert_account_unchanged(api, quotes_before, wallets_before.values())


def _assert_account_unchanged(
    api: TradingApi, quotes_before: list[Quote], wallets_before: Iterable[Wallet]
) -> None:
    """Assert the account's quotes and wallet balances are what they were before the request."""
    assert api.list_quotes() == quotes_before
    assert_other_wallets_unchanged(wallets_before, api.list_wallets(), traded=())
