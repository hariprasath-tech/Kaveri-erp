"""
Role-based permission utilities for Kaveri Foods Inventory Management.
Enforces:
- Owner: Full access to all inventory, movements, adjustments, approvals, and valuation.
- Admin Desk: Manage warehouses, locations, receipts, issues, transfers, and initiate adjustments.
- Accountant: Read-only inventory and stock ledger; view stock valuation; approve stock adjustments.
- Production: Manage receipts, issues, transfers, batches, and initiate adjustments.
- Salesman: Read-only access to available stock quantities (without valuation or movement creation).
"""

from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied


def user_roles(user) -> set[str]:
    """Returns set of role group names for user."""
    if not user.is_authenticated:
        return set()
    return set(user.groups.values_list("name", flat=True))


def can_view_inventory(user) -> bool:
    """Checks whether user has general access to view inventory items and stock levels."""
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    roles = user_roles(user)
    allowed = {"owner", "admin_desk", "accountant", "production", "salesman"}
    return bool(roles & allowed)


def can_view_valuation(user) -> bool:
    """Checks whether user can view monetary stock valuation and unit costs."""
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    roles = user_roles(user)
    allowed = {"owner", "accountant", "admin_desk"}
    return bool(roles & allowed)


def can_manage_warehouse(user) -> bool:
    """Checks whether user can create, update, or deactivate warehouses and locations."""
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    roles = user_roles(user)
    allowed = {"owner", "admin_desk"}
    return bool(roles & allowed)


def can_create_movement(user, movement_type: str = "RECEIPT") -> bool:
    """Checks whether user can initiate or draft stock movements."""
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    roles = user_roles(user)
    # Salesman cannot move stock directly
    allowed = {"owner", "admin_desk", "production"}
    return bool(roles & allowed)


def can_approve_movement(user, movement_type: str = "RECEIPT") -> bool:
    """
    Checks whether user can approve / finalize stock movements.
    Adjustments strictly require Owner or Accountant approval for financial governance.
    """
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    roles = user_roles(user)
    if movement_type == "ADJUSTMENT":
        allowed = {"owner", "accountant"}
    else:
        allowed = {"owner", "admin_desk", "production"}
    return bool(roles & allowed)


def can_manage_opening_stock(user) -> bool:
    """Checks whether user can create or approve opening stock balances."""
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    roles = user_roles(user)
    allowed = {"owner", "admin_desk", "accountant"}
    return bool(roles & allowed)


def require_inventory_permission(permission_check_func, **perm_kwargs):
    """View decorator enforcing specific inventory authorization check."""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if not permission_check_func(request.user, **perm_kwargs):
                raise PermissionDenied("You do not have permission to perform this inventory operation.")
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator
