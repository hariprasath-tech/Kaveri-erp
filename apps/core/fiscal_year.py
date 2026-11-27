"""
Indian Financial Year calculation utilities.
Financial Year runs 1 April to 31 March (e.g. 1 April 2026 to 31 March 2027 is '2026-27').
"""

from datetime import date, datetime


def get_fiscal_year(d=None) -> str:
    """
    Returns the Indian financial year string (e.g. '2026-27') for a given date.
    If date is None, uses today's date.
    """
    if d is None:
        d = date.today()
    elif isinstance(d, datetime):
        d = d.date()
    elif isinstance(d, str):
        try:
            d = date.fromisoformat(d)
        except ValueError as exc:
            raise ValueError(
                f"Invalid date string format: {d!r}. Expected YYYY-MM-DD."
            ) from exc
    elif not isinstance(d, date):
        raise TypeError(f"Expected date, datetime or ISO string, got {type(d)!r}")

    year = d.year
    if d.month >= 4:
        # April to December
        start_year = year
        end_short = (year + 1) % 100
    else:
        # January to March belongs to previous calendar year's FY
        start_year = year - 1
        end_short = year % 100

    return f"{start_year}-{end_short:02d}"


def get_fiscal_year_bounds(fy_str: str) -> tuple[date, date]:
    """
    Takes a financial year string 'YYYY-YY' (e.g. '2026-27')
    and returns (start_date, end_date):
    start_date: 1 April of start_year
    end_date: 31 March of start_year + 1
    """
    parts = fy_str.strip().split("-")
    if len(parts) != 2 or len(parts[0]) != 4 or len(parts[1]) != 2:
        raise ValueError(
            f"Invalid fiscal year format: {fy_str!r}. Expected 'YYYY-YY' (e.g. '2026-27')."
        )

    try:
        start_year = int(parts[0])
        end_short = int(parts[1])
    except ValueError as exc:
        raise ValueError(
            f"Invalid numeric characters in fiscal year: {fy_str!r}"
        ) from exc

    if (start_year + 1) % 100 != end_short:
        raise ValueError(f"Mismatched year boundary in fiscal year: {fy_str!r}")

    start_date = date(start_year, 4, 1)
    end_date = date(start_year + 1, 3, 31)

    return start_date, end_date
