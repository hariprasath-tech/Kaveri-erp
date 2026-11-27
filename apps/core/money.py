"""
Core numeric and currency utilities.
Enforces Decimal-only arithmetic with ROUND_HALF_UP and explicit quantizing.
Strictly rejects float, bool, None, NaN, and Infinity.
"""

import decimal
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

# Explicit context with 28 digits precision and ROUND_HALF_UP
decimal.getcontext().prec = 28
decimal.getcontext().rounding = ROUND_HALF_UP

# Quantization Constants
MONEY = Decimal("0.01")  # Money (stored 2 dp)
RATE = Decimal("0.0001")  # Selling rates (4 dp)
QTY = Decimal("0.0001")  # Quantities in base units (4 dp)
UNITRATE = Decimal("0.00000001")  # Costs per base unit (8 dp)


def _to_decimal(val, quant_target: Decimal) -> Decimal:
    """
    Safely converts val to Decimal, strictly rejecting float, bool, None, NaN, and Infinity.
    Quantizes to quant_target using ROUND_HALF_UP.
    """
    # 1. Reject bool (since bool is a subclass of int in Python)
    if isinstance(val, bool):
        raise TypeError(f"Boolean value {val!r} is not allowed for numeric operations.")

    # 2. Reject None
    if val is None:
        raise TypeError("None is not allowed for numeric operations.")

    # 3. Reject float
    if isinstance(val, float):
        raise TypeError(
            f"Float value {val!r} is strictly forbidden in ERP accounting. Use Decimal or str."
        )

    # 4. Convert int, str, Decimal
    try:
        if isinstance(val, (int, str)):
            d = Decimal(str(val))
        elif isinstance(val, Decimal):
            d = val
        else:
            raise TypeError(f"Unsupported type {type(val)!r} for Decimal conversion.")
    except InvalidOperation as exc:
        raise ValueError(f"Invalid numeric string: {val!r}") from exc

    # 5. Reject NaN and Infinity
    if d.is_nan() or d.is_infinite():
        raise ValueError(f"Non-finite Decimal {d!r} is not allowed.")

    return d.quantize(quant_target, rounding=ROUND_HALF_UP)


def money(value) -> Decimal:
    """Quantize to 2 decimal places (MONEY: 0.01)."""
    return _to_decimal(value, MONEY)


def rate(value) -> Decimal:
    """Quantize to 4 decimal places (RATE: 0.0001)."""
    return _to_decimal(value, RATE)


def qty(value) -> Decimal:
    """Quantize to 4 decimal places (QTY: 0.0001)."""
    return _to_decimal(value, QTY)


def unit_rate(value) -> Decimal:
    """Quantize to 8 decimal places (UNITRATE: 0.00000001)."""
    return _to_decimal(value, UNITRATE)
