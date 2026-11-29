from collections.abc import Iterator

import pytest

from bvnk_api.api import TradingApi
from bvnk_api.config import Settings, load_settings
from bvnk_api.models import Quote, Wallet

pytest_plugins = ["bvnk_api.known_defects"]


@pytest.fixture(scope="session")
def settings() -> Settings:
    return load_settings()


# Session scope gives one connection per xdist worker: a new one costs a TCP and a TLS handshake.
@pytest.fixture(scope="session")
def unauthenticated_api(settings: Settings) -> Iterator[TradingApi]:
    """A client with no token, whose connection every account's client in this worker shares."""
    with TradingApi(settings) as client:
        yield client


@pytest.fixture
def api(unauthenticated_api: TradingApi) -> TradingApi:
    """A trading API client authenticated as a fresh account."""
    return _fresh_account_api(unauthenticated_api)


@pytest.fixture
def wallets_before(api: TradingApi) -> dict[str, Wallet]:
    """The wallets of `api`'s account before the test acts, keyed by currency code."""
    return _wallets_by_currency(api)


@pytest.fixture
def quotes_before(api: TradingApi) -> list[Quote]:
    """The quotes of `api`'s account before the test acts."""
    return api.list_quotes()


@pytest.fixture
def other_account_api(unauthenticated_api: TradingApi) -> TradingApi:
    """A trading API client authenticated as the other account, fresh and apart from `api`'s."""
    return _fresh_account_api(unauthenticated_api)


@pytest.fixture
def other_account_wallets_before(other_account_api: TradingApi) -> dict[str, Wallet]:
    """The other account's wallets before the test acts, keyed by currency code."""
    return _wallets_by_currency(other_account_api)


@pytest.fixture
def other_account_quotes_before(other_account_api: TradingApi) -> list[Quote]:
    """The other account's quotes before the test acts."""
    return other_account_api.list_quotes()


def _fresh_account_api(unauthenticated_api: TradingApi) -> TradingApi:
    return unauthenticated_api.with_token(unauthenticated_api.create_account())


def _wallets_by_currency(api: TradingApi) -> dict[str, Wallet]:
    return {wallet.currency: wallet for wallet in api.list_wallets()}
