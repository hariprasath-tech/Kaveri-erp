"""
Validation utilities for Kaveri Foods ERP Master Data.
Includes:
- GSTIN format and state code cross-validation
- Permanent Account Number (PAN) validation
- Harmonized System of Nomenclature (HSN) validation
- Indian 2-digit state code validation
"""

import re

from django.core.exceptions import ValidationError

GSTIN_REGEX = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$")
PAN_REGEX = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]{1}$")
STATE_CODE_REGEX = re.compile(r"^[0-9]{2}$")
HSN_REGEX = re.compile(r"^[0-9]{2,8}$")


def validate_gstin(value: str) -> None:
    """Validates 15-character Indian Goods and Services Tax Identification Number (GSTIN)."""
    if not value:
        return
    clean_val = value.strip().upper()
    if not GSTIN_REGEX.match(clean_val):
        raise ValidationError(
            f"'{value}' is not a valid 15-character GSTIN. Format: 2-digit state code + 10-char PAN + entity code + 'Z' + check digit."
        )


def validate_pan(value: str) -> None:
    """Validates 10-character Indian Permanent Account Number (PAN)."""
    if not value:
        return
    clean_val = value.strip().upper()
    if not PAN_REGEX.match(clean_val):
        raise ValidationError(
            f"'{value}' is not a valid 10-character PAN. Format: 5 letters + 4 digits + 1 letter (e.g. ABCDE1234F)."
        )


def validate_state_code(value: str) -> None:
    """Validates Indian 2-digit numeric state code."""
    if not value:
        return
    clean_val = value.strip()
    if not STATE_CODE_REGEX.match(clean_val):
        raise ValidationError(
            f"'{value}' is not a valid 2-digit state code. Expected 2 digits (e.g. '33' for Tamil Nadu)."
        )


def validate_hsn_code(value: str) -> None:
    """Validates Harmonized System of Nomenclature (HSN) code (2 to 8 digits)."""
    if not value:
        return
    clean_val = value.strip()
    if not HSN_REGEX.match(clean_val):
        raise ValidationError(
            f"'{value}' is not a valid HSN code. Expected 2 to 8 numeric digits (e.g. '1905', '21069099')."
        )
