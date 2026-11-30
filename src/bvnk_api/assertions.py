import json
import time
from collections.abc import Callable, Collection, Iterable, Mapping
from decimal import Decimal
from functools import partial
from itertools import chain
from operator import attrgetter
from typing import Any

from bvnk_api.api import ApiError, TradingApi
from bvnk_api.models import (
    ACCEPTANCE_WINDOW,
    EARLIEST_EXPIRY_AGE,
    PENDING_STATE,
    Quote,
    Wallet,
    WalletStatus,
)
from bvnk_api.money import (
    expected_output_amount,
    expected_service_fee,
    price_tolerance,
    rounding_tolerance,
    target_amount_price_tolerance,
)

_NO_WALLET = "(no wallet)"


class PreconditionError(Exception):
    """A state the test needs but did not get: a broken test, not a defect."""

    def __init__(self, reason: str) -> None:
        super().__init__(f"Test precondition not met: {reason}")


def require_wallet_count(wallets: Collection[Wallet], count: int) -> None:
    """Raise PreconditionError unless the account holds exactly `count` wallets."""
    __tracebackhide__ = True
    if len(wallets) != count:
        raise PreconditionError(f"the account holds {len(wallets)} wallets; the test needs {count}")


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
    _assert_quote_matches_request(
        quote, source, target, ("source amount", source_amount, quote.source_amount)
    )


def assert_quote_matches_target_amount_request(
    quote: Quote, *, source: Wallet, target: Wallet, target_amount: Decimal
) -> None:
    """Assert the quote matches the target-amount request, is pending and has the full window."""
    __tracebackhide__ = True
    _assert_quote_matches_request(
        quote, source, target, ("output amount", target_amount, quote.output_amount)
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
    _assert_output_amount_at_price(quote, source_amount, target_precision)


def assert_fee_and_price_of_every_quote(
    quotes: Iterable[Quote], *, source_amount: Decimal, target_precision: int
) -> None:
    """Assert every quote passes the fee and price checks; the failure lists every failed check."""
    __tracebackhide__ = True
    failures_per_quote = [
        _failures(
            partial(_assert_service_fee, quote, source_amount),
            partial(_assert_output_amount_at_price, quote, source_amount, target_precision),
        )
        for quote in quotes
    ]
    failed_quotes = [failures for failures in failures_per_quote if failures]
    if failed_quotes:
        heading = (
            f"{len(failed_quotes)} of {len(failures_per_quote)} quotes "
            f"failed the fee and price checks:"
        )
        raise AssertionError("\n".join([heading, *chain.from_iterable(failed_quotes)]))


def assert_service_fee_to_source_precision(quote: Quote, *, source_precision: int) -> None:
    """Assert the service fee is the expected fee for the source amount, to the source precision."""
    __tracebackhide__ = True
    expected = expected_service_fee(quote.source_amount)
    difference = quote.service_fee - expected
    tolerance = rounding_tolerance(source_precision)
    if abs(difference) > tolerance:
        raise AssertionError(
            f"Quote {quote.uuid} service fee is {quote.service_fee}, expected {expected:f} "
            f"for the source amount {quote.source_amount}: a difference of {difference:+f}, "
            f"beyond the tolerance of {tolerance:f}"
        )


def assert_price_is_target_units_per_source_unit(
    quote: Quote, *, target_amount: Decimal, source_precision: int, target_precision: int
) -> None:
    """Assert the source amount less the service fee buys the target amount at the price."""
    __tracebackhide__ = True
    _assert_price(
        quote,
        source_amount=quote.source_amount,
        amount_name="target amount",
        amount=target_amount,
        tolerance=target_amount_price_tolerance(
            quote.source_amount,
            quote.price,
            source_precision=source_precision,
            target_precision=target_precision,
        ),
    )


def assert_doubled_fee_is_caught(
    quote: Quote, *, source_amount: Decimal, target_precision: int, price_check_must_fail: bool
) -> None:
    """Assert a doubled fee fails the fee check, and the price check if `price_check_must_fail`."""
    __tracebackhide__ = True
    doubled = _with_doubled_fee(quote)
    passing_checks: list[str] = []
    if not _fails(lambda: _assert_service_fee(doubled, source_amount)):
        passing_checks.append("fee check")
    if price_check_must_fail and not _price_check_fails(doubled, source_amount, target_precision):
        passing_checks.append("price check")
    if passing_checks:
        raise AssertionError(
            f"With quote {quote.uuid}'s service fee doubled from {quote.service_fee} to "
            f"{doubled.service_fee}, the {' and the '.join(passing_checks)} still passed "
            f"and can no longer catch a wrong fee"
        )


def assert_removed_and_doubled_fees_are_caught(
    quotes: Collection[Quote], *, source_amount: Decimal, target_precision: int
) -> None:
    """Assert a fee removed and a fee doubled each fail the price check on at least one quote."""
    __tracebackhide__ = True
    wrong_fee_copies = (("removed", _with_removed_fee), ("doubled", _with_doubled_fee))
    uncaught = [
        wrong_fee
        for wrong_fee, copy_of in wrong_fee_copies
        if not any(
            _price_check_fails(copy_of(quote), source_amount, target_precision) for quote in quotes
        )
    ]
    if uncaught:
        raise AssertionError(
            f"With each service fee {' or '.join(uncaught)}, the price check still passed on all "
            f"{len(quotes)} quotes (distinct prices: {len({quote.price for quote in quotes})}) "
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


def assert_quotes_listed(listed: Collection[Quote], expected: Collection[Quote]) -> None:
    """Assert the listing holds each expected quote once, unchanged, in any order."""
    __tracebackhide__ = True
    if sorted(listed, key=attrgetter("uuid")) != sorted(expected, key=attrgetter("uuid")):
        raise AssertionError(f"Listed {_quotes_json(listed)}; expected {_quotes_json(expected)}")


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


def assert_spec_matches_snapshot(live_spec: dict[str, Any], snapshot: dict[str, Any]) -> None:
    """Assert the live OpenAPI spec equals the snapshot; the failure names each difference."""
    __tracebackhide__ = True
    # Compared as JSON text, so `true` and `1`, or `0.0` and `0`, differ as they do on the wire.
    if _canonical_json(live_spec) != _canonical_json(snapshot):
        differences = _json_differences(snapshot, live_spec, location=())
        raise AssertionError(
            "\n".join(["The live OpenAPI spec differs from the snapshot:", *differences])
        )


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


def _with_doubled_fee(quote: Quote) -> Quote:
    return quote.model_copy(update={"service_fee": quote.service_fee * 2})


def _with_removed_fee(quote: Quote) -> Quote:
    return quote.model_copy(update={"service_fee": Decimal(0)})


def _price_check_fails(quote: Quote, source_amount: Decimal, target_precision: int) -> bool:
    return _fails(partial(_assert_output_amount_at_price, quote, source_amount, target_precision))


def _fails(check: Callable[[], None]) -> bool:
    return bool(_failures(check))


def _failures(*checks: Callable[[], None]) -> list[str]:
    """Run every check and return the message of each that raised AssertionError."""
    failures: list[str] = []
    for check in checks:
        try:
            check()
        except AssertionError as failure:
            failures.append(str(failure))
    return failures


def _assert_quote_matches_request(
    quote: Quote,
    source: Wallet,
    target: Wallet,
    amount_comparison: tuple[str, Decimal, Decimal],
) -> None:
    """Assert currencies, wallets, state and window, and the (name, expected, actual) amount."""
    __tracebackhide__ = True
    comparisons: list[tuple[str, object, object]] = [
        ("source currency", source.currency, quote.source_currency),
        ("target currency", target.currency, quote.target_currency),
        ("source wallet ID", source.id, quote.source_wallet_id),
        ("target wallet ID", target.id, quote.target_wallet_id),
        amount_comparison,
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


def _assert_service_fee(quote: Quote, source_amount: Decimal) -> None:
    __tracebackhide__ = True
    expected = expected_service_fee(source_amount)
    if quote.service_fee != expected:
        raise AssertionError(
            f"Quote {quote.uuid} service fee is {quote.service_fee}, expected {expected:f} "
            f"for the source amount {source_amount}"
        )


def _assert_output_amount_at_price(
    quote: Quote, source_amount: Decimal, target_precision: int
) -> None:
    __tracebackhide__ = True
    _assert_price(
        quote,
        source_amount=source_amount,
        amount_name="output amount",
        amount=quote.output_amount,
        tolerance=price_tolerance(source_amount, target_precision=target_precision),
    )


def _assert_price(
    quote: Quote, *, source_amount: Decimal, amount_name: str, amount: Decimal, tolerance: Decimal
) -> None:
    """Assert `amount` is (source amount - service fee) x price within `tolerance`."""
    __tracebackhide__ = True
    expected = expected_output_amount(
        source_amount, service_fee=quote.service_fee, price=quote.price
    )
    difference = amount - expected
    if abs(difference) > tolerance:
        raise AssertionError(
            f"Quote {quote.uuid} {amount_name} is {amount}, expected {expected:f} "
            f"= ({source_amount} - {quote.service_fee}) x {quote.price}: "
            f"a difference of {difference:+f}, beyond the tolerance of {tolerance:f}"
        )


def _json_differences(snapshot: Any, live: Any, location: tuple[str, ...]) -> list[str]:
    """Return one line per difference between the snapshot's and the live value at `location`."""
    if isinstance(snapshot, dict) and isinstance(live, dict):
        return _member_differences(snapshot, live, sorted(snapshot.keys() | live.keys()), location)
    if _is_compared_item_by_item(snapshot) and _is_compared_item_by_item(live):
        snapshot_items, live_items = _indexed(snapshot), _indexed(live)
        labels = list({**snapshot_items, **live_items})
        return _member_differences(snapshot_items, live_items, labels, location)
    if _canonical_json(snapshot) == _canonical_json(live):
        return []
    return [
        _located(
            location,
            f"snapshot has {_canonical_json(snapshot)}, live has {_canonical_json(live)}",
        )
    ]


def _member_differences(
    snapshot: Mapping[str, Any],
    live: Mapping[str, Any],
    labels: Iterable[str],
    location: tuple[str, ...],
) -> list[str]:
    """Return the differences under each label; a member on one side only is one line."""
    differences: list[str] = []
    for label in labels:
        member_location = (*location, label)
        if label not in live:
            differences.append(_located(member_location, "only in the snapshot"))
        elif label not in snapshot:
            differences.append(_located(member_location, "only in the live spec"))
        else:
            differences.extend(_json_differences(snapshot[label], live[label], member_location))
    return differences


def _is_compared_item_by_item(value: Any) -> bool:
    """Whether `value` is a list holding an object or a list; scalar lists compare whole."""
    return isinstance(value, list) and any(isinstance(item, (dict, list)) for item in value)


def _indexed(items: list[Any]) -> dict[str, Any]:
    return {f"[{index}]": item for index, item in enumerate(items)}


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def _located(location: tuple[str, ...], difference: str) -> str:
    return f"{' > '.join(location)}: {difference}"
