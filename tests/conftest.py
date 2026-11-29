from collections.abc import Iterator

import pytest

from bvnk_api.api import TradingApi
from bvnk_api.config import Settings, load_settings
from bvnk_api.models import Quote, Wallet

pytest_plugins = ["bvnk_api.known_defects"]


@pytest.fixture(scope="session")
def settings() -> Settings:
    return load_settings()


@pytest.fixture
def api(settings: Settings) -> Iterator[TradingApi]:
    """A trading API client authenticated as a fresh account."""
    with TradingApi(settings) as unauthenticated_api:
        token = unauthenticated_api.create_account()
    with TradingApi(settings, token) as authenticated_api:
        yield authenticated_api


@pytest.fixture
def wallets_before(api: TradingApi) -> dict[str, Wallet]:
    """The fresh account's wallets before the test acts, keyed by currency code."""
    return {wallet.currency: wallet for wallet in api.list_wallets()}


@pytest.fixture
def quotes_before(api: TradingApi) -> list[Quote]:
    """The fresh account's quotes before the test acts."""
    return api.list_quotes()
