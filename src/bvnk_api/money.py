from decimal import Decimal

# 0.01%, the service fee rate the brief sets.
_SERVICE_FEE_RATE = Decimal("0.0001")
_PRICE_PRECISION = 8
# Rounding to a precision moves a value by at most half a unit of its last decimal place.
_HALF_UNIT = Decimal("0.5")


def expected_service_fee(source_amount: Decimal) -> Decimal:
    """Return the service fee the brief sets for the source amount."""
    return source_amount * _SERVICE_FEE_RATE


def expected_output_amount(
    source_amount: Decimal, *, service_fee: Decimal, price: Decimal
) -> Decimal:
    """Return the output amount the source amount buys after the service fee, at the price."""
    return (source_amount - service_fee) * price


def price_tolerance(source_amount: Decimal, *, target_precision: int) -> Decimal:
    """Return how far rounding of the price and the output amount may move the output amount."""
    price_rounding = _HALF_UNIT.scaleb(-_PRICE_PRECISION)
    output_rounding = _HALF_UNIT.scaleb(-target_precision)
    return source_amount * price_rounding + output_rounding
