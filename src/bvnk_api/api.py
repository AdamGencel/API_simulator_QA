import copy
import json
import logging
from collections.abc import Mapping
from decimal import Decimal
from http.cookiejar import CookieJar, DefaultCookiePolicy
from types import TracebackType
from typing import Any, Self

import allure
import httpx

from bvnk_api.config import Settings
from bvnk_api.models import Account, Echo, Quote, Wallet

_INIT_PATH = "/init"
_WALLETS_PATH = "/api/wallet"
_QUOTES_PATH = "/api/v1/quote"
_ECHO_PATH = "/echo"
_OPENAPI_SPEC_PATH = "/openapi.json"
_AUTH_HEADER = "Authorization"
_ACCESS_TOKEN_FIELD = "access_token"
_MASK = "***"
_SECRET_HEADERS = frozenset({_AUTH_HEADER.lower()})
_SECRET_BODY_FIELDS = frozenset({_ACCESS_TOKEN_FIELD})
# The load balancer answers these itself when the backend drops out; allurerc.yaml mirrors them.
_SIMULATOR_UNAVAILABLE_STATUSES = frozenset({502, 503, 504})
# The simulator requires these quote fields; the suite only ever trades between its own wallets.
_QUOTE_REQUEST_DEFAULTS = {
    "useMaximum": False,
    "useMinimum": False,
    "reference": "trading-api-test-suite",
    "payInMethod": "wallet",
    "payOutMethod": "wallet",
}

logger = logging.getLogger(__name__)


class ApiError(Exception):
    """A non-2xx response; `body` is the raw response text, the message shows it masked."""

    def __init__(self, method: str, path: str, status: int, body: str) -> None:
        # One line: pytest and Allure show only the first, and allurerc.yaml matches its start.
        super().__init__(f"{method} {path} returned {status}: {_masked_body(body, indent=None)}")
        self.status = status
        self.body = body

    @property
    def is_server_error(self) -> bool:
        return self.status >= 500

    @property
    def is_simulator_unavailable(self) -> bool:
        return self.status in _SIMULATOR_UNAVAILABLE_STATUSES


class TradingApi:
    """The simulator's trading API as one account, or with no token: a method per endpoint."""

    def __init__(self, settings: Settings) -> None:
        self._client = httpx.Client(
            base_url=settings.base_url,
            timeout=settings.request_timeout_seconds,
            # Accounts share this connection, so a cookie set for one must never reach another.
            cookies=CookieJar(DefaultCookiePolicy(allowed_domains=[])),
        )
        self._auth_headers: dict[str, str] = {}

    def with_token(self, token: str | None) -> Self:
        """Return a client sending `token`, or none, on this connection, which its opener closes."""
        client = copy.copy(self)
        client._auth_headers = {_AUTH_HEADER: f"Bearer {token}"} if token is not None else {}
        return client

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self._client.close()

    def create_account(self) -> Account:
        return Account.model_validate(self._request("GET", _INIT_PATH))

    def list_wallets(
        self, *, offset: int | None = None, page_size: int | None = None
    ) -> list[Wallet]:
        """Return the account's wallets in ID order, skipping `offset` and taking `page_size`."""
        page = {"offset": offset, "max_count": page_size}
        params = {name: value for name, value in page.items() if value is not None}
        return [
            Wallet.model_validate(wallet)
            for wallet in self._request("GET", _WALLETS_PATH, params=params)
        ]

    # Takes str too, so a negative test can send a malformed wallet ID.
    def get_wallet(self, wallet_id: int | str) -> Wallet:
        return Wallet.model_validate(self._request("GET", f"{_WALLETS_PATH}/{wallet_id}"))

    def create_quote(
        self,
        *,
        source_currency: str,
        target_currency: str,
        source_wallet_id: int,
        target_wallet_id: int,
        source_amount: Decimal | None = None,
        target_amount: Decimal | None = None,
    ) -> Quote:
        amounts = {"amountIn": source_amount, "amountOut": target_amount}
        body = {
            "from": source_currency,
            "to": target_currency,
            "fromWallet": source_wallet_id,
            "toWallet": target_wallet_id,
            # Fixed-point text: str() gives "1E-9" for small amounts and a float loses precision.
            **{name: format(amount, "f") for name, amount in amounts.items() if amount is not None},
            **_QUOTE_REQUEST_DEFAULTS,
        }
        return self.create_quote_with_body(body)

    def create_quote_between_wallets(
        self,
        source: Wallet,
        target: Wallet,
        source_amount: Decimal | None = None,
        *,
        target_amount: Decimal | None = None,
    ) -> Quote:
        return self.create_quote(
            source_currency=source.currency,
            target_currency=target.currency,
            source_wallet_id=source.id,
            target_wallet_id=target.id,
            source_amount=source_amount,
            target_amount=target_amount,
        )

    def create_quote_with_body(self, body: Mapping[str, object]) -> Quote:
        """Request a quote with `body` sent as given, so a test can send a malformed one."""
        return Quote.model_validate(self._request("POST", _QUOTES_PATH, dict(body)))

    def list_quotes(self) -> list[Quote]:
        return [Quote.model_validate(quote) for quote in self._request("GET", _QUOTES_PATH)]

    def get_quote(self, quote_uuid: str) -> Quote:
        return Quote.model_validate(self._request("GET", f"{_QUOTES_PATH}/{quote_uuid}"))

    def accept_quote(self, quote_uuid: str) -> Quote:
        return Quote.model_validate(self._request("PUT", f"{_QUOTES_PATH}/accept/{quote_uuid}"))

    def echo(self, body: Mapping[str, object]) -> Echo:
        return Echo.model_validate(self._request("POST", _ECHO_PATH, dict(body)))

    def openapi_spec(self) -> dict[str, Any]:
        """Return the simulator's live OpenAPI spec as parsed JSON."""
        spec: dict[str, Any] = self._request("GET", _OPENAPI_SPEC_PATH)
        return spec

    def _request(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        *,
        params: Mapping[str, int] | None = None,
    ) -> Any:
        """Send one call and return its parsed JSON; a non-2xx status raises ApiError."""
        # The step records that the call was answered; the test judges whether its status is right.
        with allure.step(f"{method} {path}"):
            response = self._client.request(
                method, path, params=params, json=body, headers=self._auth_headers
            )
            _record_call(method, path, response)
        if not response.is_success:
            raise ApiError(method, path, response.status_code, response.text)
        return response.json()


def _record_call(method: str, path: str, response: httpx.Response) -> None:
    """Log the call and attach its request and response to the Allure report, tokens masked."""
    recorded_request = _masked_request(response.request)
    recorded_body = _masked_body(response.text)
    recorded_response = f"{response.status_code} {response.reason_phrase}\n{recorded_body}"
    logger.info(
        "%s %s -> %s\n--- request\n%s\n--- response\n%s",
        method,
        path,
        response.status_code,
        recorded_request,
        recorded_response,
    )
    allure.attach(recorded_request, "request", allure.attachment_type.TEXT)
    allure.attach(recorded_response, "response", allure.attachment_type.TEXT)


def _masked_request(request: httpx.Request) -> str:
    headers = "\n".join(
        f"{name}: {_MASK if name.lower() in _SECRET_HEADERS else value}"
        for name, value in request.headers.items()
    )
    body = _masked_body(request.content.decode())
    return f"{request.method} {request.url}\n{headers}\n\n{body}"


def _masked_body(text: str, *, indent: int | None = 2) -> str:
    try:
        payload = json.loads(text)
    except ValueError:
        return text
    if isinstance(payload, dict):
        payload = {
            name: _MASK if name in _SECRET_BODY_FIELDS else value for name, value in payload.items()
        }
    return json.dumps(payload, indent=indent)
