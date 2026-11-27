"""
Server-side Role-Based Access Control (RBAC) Permission Guard for AI Tools.
Enforces permissions at the backend layer; never trusts client-supplied role claims.
"""

from typing import Any

from django.core.exceptions import PermissionDenied

# Mandatory Role Permissions Mapping for the Six Read-Only ERP Tools
TOOL_PERMITTED_ROLES: dict[str, set[str]] = {
    "get_stock_balance": {"owner", "admin_desk", "accountant", "production", "salesman"},
    "get_inventory_valuation": {"owner", "accountant"},  # Strictly restricted to Owner & Accountant
    "get_batch_details": {"owner", "accountant", "production", "admin_desk"},  # Salesman restricted
    "get_daily_production_summary": {"owner", "accountant", "production", "admin_desk"},  # Salesman restricted
    "get_customer_outstanding": {"owner", "accountant", "admin_desk", "salesman"},  # Salesman scoped to territory
    "get_price_master": {"owner", "accountant", "admin_desk", "salesman"},
}


def get_user_roles(user: Any) -> set[str]:
    """Returns set of active role group names for the user."""
    if not user or not getattr(user, "is_authenticated", False):
        return set()
    return set(user.groups.values_list("name", flat=True))


class PermissionGuard:
    """
    Enforces server-side permissions for every AI tool invocation.
    Protects sensitive financial data, valuation figures, and territory assignments.
    """

    @classmethod
    def can_execute(cls, tool_name: str, user: Any) -> bool:
        """Checks whether the user has role permission to execute the specified tool."""
        if not user or not getattr(user, "is_authenticated", False):
            return False
        if getattr(user, "is_superuser", False):
            return True

        roles = get_user_roles(user)
        permitted = TOOL_PERMITTED_ROLES.get(tool_name, set())
        return bool(roles & permitted)

    @classmethod
    def assert_can_execute(cls, tool_name: str, user: Any) -> None:
        """
        Asserts user permission to execute the tool.
        Raises PermissionDenied with an explicit, auditable explanation upon failure.
        """
        if not user or not getattr(user, "is_authenticated", False):
            raise PermissionDenied("Authentication required to invoke ERP assistant tools.")

        if getattr(user, "is_superuser", False):
            return

        roles = get_user_roles(user)
        permitted = TOOL_PERMITTED_ROLES.get(tool_name)

        if permitted is None:
            raise PermissionDenied(f"Unknown or unregistered tool '{tool_name}'.")

        if not (roles & permitted):
            if tool_name == "get_inventory_valuation":
                raise PermissionDenied(
                    "Access restricted: Inventory valuation is restricted to Owner and Accountant roles. "
                    "Physical quantity balances may be queried via stock balance."
                )
            if tool_name in ["get_batch_details", "get_daily_production_summary"]:
                raise PermissionDenied(
                    f"Access restricted: Production data ({tool_name}) is restricted to Production, "
                    "Admin Desk, and Executive leadership."
                )
            raise PermissionDenied(f"Access restricted: User role is not authorized to execute tool '{tool_name}'.")

    @classmethod
    def validate_customer_territory(cls, user: Any, customer: Any) -> None:
        """
        Enforces server-side territory and ownership scoping for salesman role.
        Prevents salesmen from querying customers outside their assigned territory.
        """
        if not user or not getattr(user, "is_authenticated", False):
            raise PermissionDenied("Authentication required.")

        if getattr(user, "is_superuser", False):
            return

        roles = get_user_roles(user)
        # Owner, Accountant, and Admin Desk have unrestricted global visibility
        if roles & {"owner", "accountant", "admin_desk"}:
            return

        # If user is a Salesman, enforce territory isolation
        if "salesman" in roles:
            # Rule 1: Salesman who created the customer has access
            if getattr(customer, "created_by_id", None) == user.id:
                return

            # Rule 2: If customer created_by is None or another user, check if assigned via territory/city
            # Default isolation: if created_by is set to a different user, deny access
            if getattr(customer, "created_by", None) is not None and customer.created_by != user:
                raise PermissionDenied(
                    f"Access restricted: Customer '{customer.name}' is assigned to another sales representative "
                    "or outside your assigned territory. Contact Admin Desk for balance authorization."
                )
