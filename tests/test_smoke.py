import pytest

from bvnk_api.api import TradingApi
from bvnk_api.assertions import require_wallet_count
from bvnk_api.models import Account

# One of each JSON value kind, so an echo that drops or stringifies any of them fails.
_ECHO_BODY = {
    "text": "smoke",
    "number": 42,
    "flag": True,
    "nothing": None,
    "nested": {"key": "value"},
    "list": [1, "two", False],
}
_NEW_ACCOUNT_WALLET_COUNT = 3


def test_echo_returns_the_tokens_expiry_and_the_request_body(
    api: TradingApi, account: Account
) -> None:
    echo = api.echo(_ECHO_BODY)

    assert echo.token_expires_at == account.token_expires_at
    assert echo.request_body == _ECHO_BODY


@pytest.mark.parametrize(
    ("offset", "page_size"),
    [
        pytest.param(0, 1, id="first-wallet"),
        pytest.param(1, 1, id="second-wallet"),
        pytest.param(1, 2, id="last-two-wallets"),
        pytest.param(2, 10, id="page-size-past-the-last-wallet"),
        pytest.param(3, 1, id="offset-past-the-last-wallet"),
        pytest.param(1, None, id="offset-only"),
        pytest.param(None, 2, id="page-size-only"),
    ],
)
def test_wallet_list_returns_the_page_the_offset_and_page_size_select(
    api: TradingApi, offset: int | None, page_size: int | None
) -> None:
    all_wallets = api.list_wallets()
    require_wallet_count(all_wallets, _NEW_ACCOUNT_WALLET_COUNT)

    page = api.list_wallets(offset=offset, page_size=page_size)

    # A None bound leaves its end open, as the spec's defaults, offset 0 and max_count 10, do here.
    assert page == all_wallets[offset:][:page_size]
