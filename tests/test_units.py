"""
Unit tests for apps.core.units.
Verifies conversion within physical kinds and rejection of mismatched units.
"""

from decimal import Decimal

import pytest

from apps.core.errors import UnitMismatch
from apps.core.units import convert, packets_to_cartons


def test_weight_conversions():
    """Converts between kg and g accurately."""
    assert convert("1", "kg", "g") == Decimal("1000.0000")
    assert convert("1000", "g", "kg") == Decimal("1.0000")
    assert convert("40", "kg", "g") == Decimal("40000.0000")
    assert convert("120000", "g", "kg") == Decimal("120.0000")


def test_volume_conversions():
    """Converts between L and ml accurately."""
    assert convert("1", "l", "ml") == Decimal("1000.0000")
    assert convert("10500", "ml", "l") == Decimal("10.5000")
    assert convert("19.5", "l", "ml") == Decimal("19500.0000")


def test_count_conversions():
    """Count conversions for pieces, packets, pouches, and cartons."""
    assert convert("1", "carton", "packet") == Decimal("20.0000")
    assert convert("20", "packet", "carton") == Decimal("1.0000")
    assert convert("1", "pouch", "pc") == Decimal("1.0000")


def test_mismatched_dimension_rejection():
    """Converting between different dimensions (e.g. weight to volume) raises UnitMismatch."""
    with pytest.raises(
        UnitMismatch, match="Cannot convert between different physical dimensions"
    ):
        convert("1", "kg", "l")

    with pytest.raises(
        UnitMismatch, match="Cannot convert between different physical dimensions"
    ):
        convert("100", "g", "pc")


def test_unknown_unit_rejection():
    """Unknown units raise ValueError."""
    with pytest.raises(ValueError, match="Unknown source unit"):
        convert("10", "unknown_unit", "kg")
    with pytest.raises(ValueError, match="Unknown target unit"):
        convert("10", "kg", "unknown_unit")


def test_indivisible_carton_breakdown():
    """
    Authoritative carton packing rule:
    188 packets with 20/carton -> 9 full cartons, 8 remaining packets, 10 total cartons.
    """
    full, rem, total = packets_to_cartons(188, packets_per_carton=20)
    assert full == 9
    assert rem == 8
    assert total == 10

    # Exactly 200 packets -> exactly 10 full cartons, 0 remainder, 10 total
    full, rem, total = packets_to_cartons(200, packets_per_carton=20)
    assert full == 10
    assert rem == 0
    assert total == 10
