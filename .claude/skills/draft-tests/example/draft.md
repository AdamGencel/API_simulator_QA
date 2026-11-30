# Draft as generated

The `draft-tests` skill wrote this file, `tests/test_quote_listing.py`, on 2026-11-30, run by a fresh agent with the argument `GET /api/v1/quote`. It is kept unedited, so a reader can compare it with the corrected tests in `tests/test_quote_listing.py` and the review in `guardian-review.md` beside it.

```python
from decimal import Decimal

from bvnk_api.api import TradingApi
from bvnk_api.assertions import assert_quote_matches_request, require_wallets_ready_to_trade
from bvnk_api.config import Settings
from bvnk_api.models import Quote, Wallet
from bvnk_api.settlement import wait_for_settlement

_SOURCE_CURRENCY = "ETH"
_TARGET_CURRENCY = "TRX"
_OTHER_TARGET_CURRENCY = "USDT"
_SOURCE_AMOUNT = Decimal("1")
_OTHER_SOURCE_AMOUNT = Decimal("2")


def test_new_account_lists_no_quotes(api: TradingApi) -> None:
    quotes = api.list_quotes()

    assert quotes == []


def test_quotes_an_account_created_are_listed_as_created_and_pending(
    api: TradingApi, wallets_before: dict[str, Wallet]
) -> None:
    source, target = require_wallets_ready_to_trade(
        wallets_before, _SOURCE_CURRENCY, _TARGET_CURRENCY, _SOURCE_AMOUNT
    )
    _, other_target = require_wallets_ready_to_trade(
        wallets_before, _SOURCE_CURRENCY, _OTHER_TARGET_CURRENCY, _OTHER_SOURCE_AMOUNT
    )
    first = api.create_quote_between_wallets(source, target, _SOURCE_AMOUNT)
    second = api.create_quote_between_wallets(source, other_target, _OTHER_SOURCE_AMOUNT)

    listed = {quote.uuid: quote for quote in api.list_quotes()}

    assert listed.keys() == {first.uuid, second.uuid}
    assert listed[first.uuid] == first
    assert listed[second.uuid] == second
    assert_quote_matches_request(
        listed[first.uuid], source=source, target=target, source_amount=_SOURCE_AMOUNT
    )
    assert_quote_matches_request(
        listed[second.uuid], source=source, target=other_target, source_amount=_OTHER_SOURCE_AMOUNT
    )


def test_accepted_trade_is_listed_in_its_settled_state(
    api: TradingApi, settings: Settings, wallets_before: dict[str, Wallet]
) -> None:
    source, target = require_wallets_ready_to_trade(
        wallets_before, _SOURCE_CURRENCY, _TARGET_CURRENCY, _SOURCE_AMOUNT
    )
    quote = api.create_quote_between_wallets(source, target, _SOURCE_AMOUNT)
    api.accept_quote(quote.uuid)
    settled_quote = wait_for_settlement(api, quote.uuid, settings)

    quotes = api.list_quotes()

    assert quotes == [settled_quote]


def test_each_account_lists_only_its_own_quotes(
    api: TradingApi,
    wallets_before: dict[str, Wallet],
    other_account_api: TradingApi,
    other_account_wallets_before: dict[str, Wallet],
) -> None:
    source, target = require_wallets_ready_to_trade(
        wallets_before, _SOURCE_CURRENCY, _TARGET_CURRENCY, _SOURCE_AMOUNT
    )
    other_source, other_target = require_wallets_ready_to_trade(
        other_account_wallets_before, _SOURCE_CURRENCY, _TARGET_CURRENCY, _SOURCE_AMOUNT
    )
    own_quote = api.create_quote_between_wallets(source, target, _SOURCE_AMOUNT)
    other_account_quote = other_account_api.create_quote_between_wallets(
        other_source, other_target, _SOURCE_AMOUNT
    )

    own_quotes: list[Quote] = api.list_quotes()
    other_account_quotes: list[Quote] = other_account_api.list_quotes()

    assert own_quotes == [own_quote]
    assert other_account_quotes == [other_account_quote]
```
