"""
Role-based permission utilities for Kaveri Foods Master Data Management.
Enforces:
- Owner: Full access to all masters, pricing, GST, and audit logs.
- Admin Desk: Create and manage authorized masters, pricing, and GST.
- Accountant: Read-only for inventory masters; create and manage pricing and GST tax rules; read audit logs.
- Production: Read-only for products, categories, UOM.
- Salesman: Read-only for products, categories, UOM, and authorized customer records.
"""

from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied

MODULE_VIEW_ROLES = {
    "category": {"owner", "admin_desk", "accountant", "production", "salesman"},
    "uom": {"owner", "admin_desk", "accountant", "production", "salesman"},
    "product": {"owner", "admin_desk", "accountant", "production", "salesman"},
    "customer": {"owner", "admin_desk", "accountant", "salesman"},
    "supplier": {"owner", "admin_desk", "accountant"},
    "pricing": {"owner", "admin_desk", "accountant"},
    "gst": {"owner", "admin_desk", "accountant"},
    "audit": {"owner", "admin_desk", "accountant"},
}

MODULE_MANAGE_ROLES = {
    "category": {"owner", "admin_desk"},
    "uom": {"owner", "admin_desk"},
    "product": {"owner", "admin_desk"},
    "customer": {"owner", "admin_desk"},
    "supplier": {"owner", "admin_desk"},
    "pricing": {"owner", "admin_desk", "accountant"},
    "gst": {"owner", "admin_desk", "accountant"},
    "audit": set(),  # Audit logs are immutable and cannot be managed
}


def user_roles(user) -> set[str]:
    """Returns set of role group names for user."""
    if not user.is_authenticated:
        return set()
    return set(user.groups.values_list("name", flat=True))


def normalize_module(module: str) -> str:
    aliases = {
        "products": "product",
        "categories": "category",
        "customers": "customer",
        "suppliers": "supplier",
        "units": "uom",
    }
    return aliases.get(module.lower(), module.lower())


def can_view_master(user, module: str) -> bool:
    """Checks whether user can view records for the given master module."""
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    mod = normalize_module(module)
    allowed = MODULE_VIEW_ROLES.get(mod, set())
    return bool(user_roles(user) & allowed)


def can_view_sensitive_banking(user) -> bool:
    """Checks whether user has permission to view confidential banking details (bank account number, IFSC)."""
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return bool(user_roles(user) & {"owner", "accountant"})


def can_manage_master(user, module: str) -> bool:
    """Checks whether user can create, edit, or deactivate records for the given master module."""
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    mod = normalize_module(module)
    allowed = MODULE_MANAGE_ROLES.get(mod, set())
    return bool(user_roles(user) & allowed)


def require_master_view(module: str):
    """View decorator enforcing read access for master module."""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if not can_view_master(request.user, module):
                raise PermissionDenied(f"You do not have permission to view {module} records.")
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator


def require_master_manage(module: str):
    """View decorator enforcing write/management access for master module."""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if not can_manage_master(request.user, module):
                raise PermissionDenied(f"You do not have permission to manage {module} records.")
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator
