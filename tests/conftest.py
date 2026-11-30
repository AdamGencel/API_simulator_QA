import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import allure
import pytest

from bvnk_api.api import TradingApi
from bvnk_api.config import Settings, load_settings
from bvnk_api.models import Account, Quote, Wallet

pytest_plugins = ["bvnk_api.known_defects"]

_OPENAPI_SNAPSHOT_PATH = Path(__file__).with_name("openapi.snapshot.json")


@pytest.fixture(scope="session")
def settings() -> Settings:
    return load_settings()


# Session scope gives one connection per xdist worker: a new one costs a TCP and a TLS handshake.
@pytest.fixture(scope="session")
def unauthenticated_api(settings: Settings) -> Iterator[TradingApi]:
    """A client with no token, whose connection every account's client in this worker shares."""
    with TradingApi(settings) as client:
        yield client


@pytest.fixture(autouse=True)
def stable_callable_parameters(request: pytest.FixtureRequest) -> None:
    """Show each callable parameter in Allure as the test's case ID instead of its address."""
    # Allure's history identity hashes parameter values; an address changes every run.
    callspec = getattr(request.node, "callspec", None)
    if callspec is None:
        return
    for name, value in callspec.params.items():
        if callable(value):
            allure.dynamic.parameter(name, callspec.id)


@pytest.fixture
def account(unauthenticated_api: TradingApi) -> Account:
    """A fresh account, the one `api` is authenticated as."""
    return unauthenticated_api.create_account()


@pytest.fixture
def api(unauthenticated_api: TradingApi, account: Account) -> TradingApi:
    """A trading API client authenticated as `account`."""
    return unauthenticated_api.with_token(account.access_token)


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
    return unauthenticated_api.with_token(unauthenticated_api.create_account().access_token)


@pytest.fixture
def other_account_wallets_before(other_account_api: TradingApi) -> dict[str, Wallet]:
    """The other account's wallets before the test acts, keyed by currency code."""
    return _wallets_by_currency(other_account_api)


@pytest.fixture
def other_account_quotes_before(other_account_api: TradingApi) -> list[Quote]:
    """The other account's quotes before the test acts."""
    return other_account_api.list_quotes()


@pytest.fixture
def openapi_snapshot() -> dict[str, Any]:
    """The simulator's OpenAPI spec as committed in `tests/openapi.snapshot.json`."""
    snapshot: dict[str, Any] = json.loads(_OPENAPI_SNAPSHOT_PATH.read_text(encoding="utf-8"))
    return snapshot


def _wallets_by_currency(api: TradingApi) -> dict[str, Wallet]:
    return {wallet.currency: wallet for wallet in api.list_wallets()}
