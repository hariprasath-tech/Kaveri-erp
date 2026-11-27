"""
Unit tests for apps.core.fiscal_year.
Verifies Indian Financial Year boundaries (1 April - 31 March), leap years, and invalid inputs.
"""

from datetime import date

import pytest

from apps.core.fiscal_year import get_fiscal_year, get_fiscal_year_bounds


def test_fiscal_year_boundaries():
    """Tests 31 March and 1 April critical boundary dates."""
    # 31 March 2026 belongs to FY 2025-26
    assert get_fiscal_year(date(2026, 3, 31)) == "2025-26"

    # 1 April 2026 begins FY 2026-27
    assert get_fiscal_year(date(2026, 4, 1)) == "2026-27"

    # 31 March 2027 ends FY 2026-27
    assert get_fiscal_year(date(2027, 3, 31)) == "2026-27"

    # 1 April 2027 begins FY 2027-28
    assert get_fiscal_year(date(2027, 4, 1)) == "2027-28"


def test_fiscal_year_leap_year():
    """Leap day (29 Feb) belongs to the ongoing fiscal year."""
    assert get_fiscal_year(date(2028, 2, 29)) == "2027-28"
    assert get_fiscal_year(date(2024, 2, 29)) == "2023-24"


def test_fiscal_year_string_input():
    """Accepts ISO string dates."""
    assert get_fiscal_year("2026-11-21") == "2026-27"
    assert get_fiscal_year("2026-01-15") == "2025-26"


def test_fiscal_year_bounds():
    """Returns start and end dates for a financial year string."""
    start, end = get_fiscal_year_bounds("2026-27")
    assert start == date(2026, 4, 1)
    assert end == date(2027, 3, 31)


def test_invalid_fiscal_year_inputs():
    """Rejects invalid date types and malformed FY strings."""
    with pytest.raises(TypeError):
        get_fiscal_year(12345)

    with pytest.raises(ValueError):
        get_fiscal_year("invalid-date-string")

    with pytest.raises(ValueError):
        get_fiscal_year_bounds("2026-28")  # Mismatched year jump

    with pytest.raises(ValueError):
        get_fiscal_year_bounds("2026")
