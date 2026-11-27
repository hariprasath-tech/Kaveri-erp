"""
Unit tests for apps.core.money.
Verifies Decimal-only arithmetic, ROUND_HALF_UP rounding, and strict rejection of float, bool, None, NaN, and Infinity.
"""

from decimal import Decimal

import pytest

from apps.core.money import money, qty, rate, unit_rate


def test_money_quantizing_and_rounding():
    """Money quantizes to 2 decimal places using ROUND_HALF_UP."""
    assert money("10.50") == Decimal("10.50")
    assert money("10.505") == Decimal("10.51")
    assert money("10.504") == Decimal("10.50")
    assert money("0") == Decimal("0.00")
    assert money(100) == Decimal("100.00")
    assert money(Decimal("7875.00")) == Decimal("7875.00")


def test_rate_quantizing():
    """Selling rate quantizes to 4 decimal places."""
    assert rate("50.00") == Decimal("50.0000")
    assert rate("50.12345") == Decimal("50.1235")
    assert rate("48.5000") == Decimal("48.5000")


def test_qty_quantizing():
    """Quantity quantizes to 4 decimal places in base units."""
    assert qty("120.00") == Decimal("120.0000")
    assert qty("19.5") == Decimal("19.5000")
    assert qty("188") == Decimal("188.0000")


def test_unit_rate_precision():
    """Unit rate requires 8 decimal places for exact weighted average cost."""
    # Benchmark flour weighted average: 43.125 / kg = 0.043125 per gram
    ur = unit_rate("0.043125")
    assert ur == Decimal("0.04312500")
    assert str(ur) == "0.04312500"


def test_strict_rejection_of_float():
    """Float is strictly forbidden and must raise TypeError."""
    with pytest.raises(TypeError, match="Float value .* is strictly forbidden"):
        money(10.50)
    with pytest.raises(TypeError, match="Float value .* is strictly forbidden"):
        rate(50.0)
    with pytest.raises(TypeError, match="Float value .* is strictly forbidden"):
        qty(120.5)
    with pytest.raises(TypeError, match="Float value .* is strictly forbidden"):
        unit_rate(0.043125)


def test_strict_rejection_of_bool():
    """Bool must raise TypeError (not silently treated as int 1/0)."""
    with pytest.raises(TypeError, match="Boolean value"):
        money(True)
    with pytest.raises(TypeError, match="Boolean value"):
        money(False)


def test_strict_rejection_of_none():
    """None must raise TypeError."""
    with pytest.raises(TypeError, match="None is not allowed"):
        money(None)
    with pytest.raises(TypeError, match="None is not allowed"):
        qty(None)


def test_strict_rejection_of_nan_and_infinity():
    """NaN and Infinity must raise ValueError."""
    with pytest.raises(ValueError, match="Non-finite Decimal"):
        money(Decimal("NaN"))
    with pytest.raises(ValueError, match="Non-finite Decimal"):
        money(Decimal("Infinity"))
    with pytest.raises(ValueError, match="Non-finite Decimal"):
        money(Decimal("-Infinity"))


def test_invalid_string():
    """Invalid string raises ValueError."""
    with pytest.raises(ValueError, match="Invalid numeric string"):
        money("not-a-number")
