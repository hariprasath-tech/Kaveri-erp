"""
Core domain exceptions for Kaveri Foods ERP.
"""


class ERPError(Exception):
    """Base exception for all domain and business rule errors."""


class InsufficientStock(ERPError):
    """Raised when an issue or dispatch exceeds available stock."""

    def __init__(self, item_code, requested, available, shortage=None):
        self.item_code = item_code
        self.requested = requested
        self.available = available
        self.shortage = shortage or (requested - available)
        super().__init__(
            f"Insufficient stock for item {item_code}: requested {requested}, "
            f"available {available}, shortage {self.shortage}."
        )


class InvalidTransition(ERPError):
    """Raised when an invalid status transition is attempted on Order, Run, or Invoice."""

    def __init__(self, current_status, target_status, entity="Entity"):
        super().__init__(
            f"Cannot transition {entity} from {current_status} to {target_status}."
        )


class UnitMismatch(ERPError):
    """Raised when converting between incompatible physical dimensions."""


class ValidationError(ERPError):
    """Raised when input fails domain validation rules."""
