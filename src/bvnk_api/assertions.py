import time
from collections.abc import Callable, Collection, Iterable, Mapping
from decimal import Decimal

from bvnk_api.api import ApiError, TradingApi
from bvnk_api.models import (
    ACCEPTANCE_WINDOW,
    EARLIEST_EXPIRY_AGE,
    PENDING_STATE,
    Quote,
    Wallet,
    WalletStatus,
)
from bvnk_api.money import expected_output_amount, expected_service_fee, price_tolerance

_NO_WALLET = "(no wallet)"


class PreconditionError(Exception):
    """A state the test needs but did not get: a broken test, not a defect."""

    def __init__(self, reason: str) -> None:
        super().__init__(f"Test precondition not met: {reason}")


def require_wallets_ready_to_trade(
    wallets: Mapping[str, Wallet],
    source_currency: str,
    target_currency: str,
    source_amount: Decimal,
) -> tuple[Wallet, Wallet]:
    """Return the source and target wallets, or raise PreconditionError if they cannot trade."""
    __tracebackhide__ = True
    source = _active_wallet(wallets, source_currency, role="source")
    target = _active_wallet(wallets, target_currency, role="target")
    if source.balance < source_amount:
        raise PreconditionError(
            f"source {_wallet_name(source.currency, source.id)} "
            f"holds {source.balance}, less than the {source_amount} needed"
        )
    return source, target


def assert_quote_matches_request(
    quote: Quote, *, source: Wallet, target: Wallet, source_amount: Decimal
) -> None:
    """Assert the quote matches the request, is pending and has the full acceptance window."""
    __tracebackhide__ = True
    comparisons: list[tuple[str, object, object]] = [
        ("source currency", source.currency, quote.source_currency),
        ("target currency", target.currency, quote.target_currency),
        ("source wallet ID", source.id, quote.source_wallet_id),
        ("target wallet ID", target.id, quote.target_wallet_id),
        ("source amount", source_amount, quote.source_amount),
        ("state", PENDING_STATE, quote.state),
        ("acceptance window", ACCEPTANCE_WINDOW, quote.acceptance_expires_at - quote.created_at),
    ]
    mismatches = [
        f"{field} is {actual}, expected {expected}"
        for field, expected, actual in comparisons
        if actual != expected
    ]
    if mismatches:
        raise AssertionError(
            f"Quote {quote.uuid} does not match the request: {'; '.join(mismatches)}"
        )


def assert_quote_lasted_its_window(quote_uuid: str, *, requested_at: float) -> None:
    """Assert the quote, read expired just now, expired no sooner than its window allows."""
    __tracebackhide__ = True
    # Timed from before the quote request: the age is overstated, so a correct expiry never fails.
    age_seconds = time.monotonic() - requested_at
    if age_seconds < EARLIEST_EXPIRY_AGE.total_seconds():
        raise AssertionError(
            f"Quote {quote_uuid} was first read expired {age_seconds:.2f} s after it was "
            f"requested, before {EARLIEST_EXPIRY_AGE.total_seconds():.0f} s, the earliest its "
            f"{ACCEPTANCE_WINDOW.total_seconds():.0f} s acceptance window can close"
        )


def assert_fee_and_price(quote: Quote, *, source_amount: Decimal, target_precision: int) -> None:
    """Assert the quote's service fee is exact and its output amount follows from fee and price."""
    __tracebackhide__ = True
    _assert_service_fee(quote, source_amount)
    _assert_price(quote, source_amount, target_precision)


def assert_doubled_fee_is_caught(
    quote: Quote, *, source_amount: Decimal, target_precision: int, price_check_must_fail: bool
) -> None:
    """Assert a doubled fee fails the fee check, and the price check if `price_check_must_fail`."""
    __tracebackhide__ = True
    doubled = quote.model_copy(update={"service_fee": quote.service_fee * 2})
    passing_checks: list[str] = []
    if not _fails(lambda: _assert_service_fee(doubled, source_amount)):
        passing_checks.append("fee check")
    if price_check_must_fail and not _fails(
        lambda: _assert_price(doubled, source_amount, target_precision)
    ):
        passing_checks.append("price check")
    if passing_checks:
        raise AssertionError(
            f"With quote {quote.uuid}'s service fee doubled from {quote.service_fee} to "
            f"{doubled.service_fee}, the {' and the '.join(passing_checks)} still passed "
            f"and can no longer catch a wrong fee"
        )


def assert_quote_request_rejected(
    request: Callable[[], Quote], *, statuses: Collection[int]
) -> None:
    """Assert the quote request is rejected with one of `statuses`; a 5xx's ApiError propagates."""
    __tracebackhide__ = True
    quote = _quote_unless_rejected(request, statuses)
    if quote is not None:
        raise AssertionError(
            f"The quote request created quote {quote.uuid} with source amount "
            f"{quote.source_amount:f} {quote.source_currency} and output amount "
            f"{quote.output_amount:f} {quote.target_currency}; {_expected_rejection(statuses)}"
        )


def assert_acceptance_rejected(accept: Callable[[], Quote], *, statuses: Collection[int]) -> None:
    """Assert the acceptance is rejected with one of `statuses`; a 5xx's ApiError propagates."""
    __tracebackhide__ = True
    quote = _quote_unless_rejected(accept, statuses)
    if quote is not None:
        raise AssertionError(
            f"Accepting quote {quote.uuid} succeeded and left it {quote.state}; "
            f"{_expected_rejection(statuses)}"
        )


def rejection_of(call: Callable[[], object]) -> ApiError:
    """Return the 4xx ApiError the call raises; fail if it succeeds; a 5xx's ApiError propagates."""
    __tracebackhide__ = True
    try:
        result = call()
    except ApiError as error:
        if error.is_server_error:
            raise
        return error
    raise AssertionError(f"The call succeeded and returned {result!r}; expected a rejection")


def assert_account_unchanged(
    api: TradingApi, quotes_before: list[Quote], wallets_before: Iterable[Wallet]
) -> None:
    """Assert the account's quotes and wallet balances are what they were before the test acted."""
    __tracebackhide__ = True
    quotes_after = api.list_quotes()
    if quotes_after != quotes_before:
        raise AssertionError(
            f"The account's quotes changed from {_quotes_json(quotes_before)} "
            f"to {_quotes_json(quotes_after)}"
        )
    assert_other_wallets_unchanged(wallets_before, api.list_wallets(), traded=())


def assert_trade_moved_only_its_two_wallets(
    api: TradingApi,
    wallets_before: Iterable[Wallet],
    *,
    source: Wallet,
    target: Wallet,
    source_amount: Decimal,
    output_amount: Decimal,
) -> None:
    """Assert only the source and target wallets moved, by -`source_amount` and +`output_amount`."""
    __tracebackhide__ = True
    source_after = api.get_wallet(source.id)
    target_after = api.get_wallet(target.id)
    wallets_after = api.list_wallets()
    assert_balance_changed(source, source_after, by=-source_amount)
    assert_balance_changed(target, target_after, by=output_amount)
    assert_other_wallets_unchanged(wallets_before, wallets_after, traded=(source, target))


def assert_balance_changed(before: Wallet, after: Wallet, *, by: Decimal) -> None:
    """Assert the wallet's balance moved by exactly `by`, signed."""
    __tracebackhide__ = True
    actual_change = after.balance - before.balance
    if actual_change != by:
        raise AssertionError(
            f"{_balance_move(before.currency, before.id, before.balance, after.balance)}, "
            f"a change of {actual_change:+}; expected a change of {by:+}"
        )


def assert_other_wallets_unchanged(
    before: Iterable[Wallet], after: Iterable[Wallet], *, traded: Collection[Wallet]
) -> None:
    """Assert no wallet but the traded ones changed balance, disappeared or appeared."""
    __tracebackhide__ = True
    traded_ids = {wallet.id for wallet in traded}
    balances_before = _balances_outside(before, traded_ids)
    balances_after = _balances_outside(after, traded_ids)
    balance_pairs = {
        wallet_key: (
            balances_before.get(wallet_key, _NO_WALLET),
            balances_after.get(wallet_key, _NO_WALLET),
        )
        for wallet_key in sorted(balances_before.keys() | balances_after.keys())
    }
    moves = [
        _balance_move(currency, wallet_id, balance_before, balance_after)
        for (currency, wallet_id), (balance_before, balance_after) in balance_pairs.items()
        if balance_before != balance_after
    ]
    if moves:
        traded_names = ", ".join(_wallet_name(wallet.currency, wallet.id) for wallet in traded)
        other_wallets = f"Wallets other than the traded {traded_names}" if traded else "Wallets"
        raise AssertionError(f"{other_wallets} moved: {'; '.join(moves)}")


def assert_no_negative_balance(wallets: Iterable[Wallet]) -> None:
    """Assert no wallet's balance is below zero."""
    __tracebackhide__ = True
    negative_balances = [
        f"{_wallet_name(wallet.currency, wallet.id)} holds a negative balance of {wallet.balance}"
        for wallet in wallets
        if wallet.balance < 0
    ]
    if negative_balances:
        raise AssertionError("; ".join(negative_balances))


def _quote_unless_rejected(call: Callable[[], Quote], statuses: Collection[int]) -> Quote | None:
    """Return the quote; None on a `statuses` rejection; fail on other 4xx; re-raise a 5xx."""
    __tracebackhide__ = True
    try:
        return call()
    except ApiError as error:
        # A server error is no defect's symptom, so it stays an unexpected failure.
        if error.is_server_error:
            raise
        if error.status not in statuses:
            raise AssertionError(f"{error}; {_expected_rejection(statuses)}") from None
        return None


def _expected_rejection(statuses: Collection[int]) -> str:
    return f"expected a rejection with {' or '.join(map(str, sorted(statuses)))}"


def _quotes_json(quotes: Iterable[Quote]) -> str:
    return f"[{', '.join(quote.model_dump_json() for quote in quotes)}]"


def _balances_outside(
    wallets: Iterable[Wallet], traded_ids: Collection[int]
) -> dict[tuple[str, int], Decimal]:
    return {
        (wallet.currency, wallet.id): wallet.balance
        for wallet in wallets
        if wallet.id not in traded_ids
    }


def _balance_move(
    currency: str, wallet_id: int, before: Decimal | str, after: Decimal | str
) -> str:
    return f"{_wallet_name(currency, wallet_id)}: balance went from {before} to {after}"


def _wallet_name(currency: str, wallet_id: int) -> str:
    return f"{currency} wallet {wallet_id}"


def _active_wallet(wallets: Mapping[str, Wallet], currency: str, *, role: str) -> Wallet:
    __tracebackhide__ = True
    wallet = wallets.get(currency)
    if wallet is None:
        raise PreconditionError(
            f"no {role} {currency} wallet; the account holds "
            f"{', '.join(sorted(wallets)) or 'no wallets'}"
        )
    if wallet.status != WalletStatus.ACTIVE:
        raise PreconditionError(
            f"{role} {_wallet_name(wallet.currency, wallet.id)} "
            f"is {wallet.status}, not {WalletStatus.ACTIVE}"
        )
    return wallet


def _fails(check: Callable[[], None]) -> bool:
    try:
        check()
    except AssertionError:
        return True
    return False


def _assert_service_fee(quote: Quote, source_amount: Decimal) -> None:
    __tracebackhide__ = True
    expected = expected_service_fee(source_amount)
    if quote.service_fee != expected:
        raise AssertionError(
            f"Quote {quote.uuid} service fee is {quote.service_fee}, expected {expected:f} "
            f"for the source amount {source_amount}"
        )


def _assert_price(quote: Quote, source_amount: Decimal, target_precision: int) -> None:
    __tracebackhide__ = True
    expected = expected_output_amount(
        source_amount, service_fee=quote.service_fee, price=quote.price
    )
    difference = quote.output_amount - expected
    tolerance = price_tolerance(source_amount, target_precision=target_precision)
    if abs(difference) > tolerance:
        raise AssertionError(
            f"Quote {quote.uuid} output amount is {quote.output_amount}, expected {expected:f} "
            f"= ({source_amount} - {quote.service_fee}) x {quote.price}: "
            f"a difference of {difference:+f}, beyond the tolerance of {tolerance:f}"
        )
