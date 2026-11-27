from collections.abc import Collection, Iterable
from decimal import Decimal

from bvnk_api.models import Wallet

_NO_WALLET = "(no wallet)"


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
        raise AssertionError(
            f"Wallets other than the traded {traded_names} moved: {'; '.join(moves)}"
        )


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
