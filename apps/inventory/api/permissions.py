"""
DRF permissions integrating with Kaveri Foods ERP Inventory role system.
"""

from rest_framework import permissions

from apps.inventory.permissions import (
    can_approve_movement,
    can_create_movement,
    can_manage_opening_stock,
    can_manage_warehouse,
    can_view_inventory,
)


class HasInventoryViewPermission(permissions.BasePermission):
    """Allows read-only access to authorized inventory roles."""

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        return can_view_inventory(request.user)


class HasWarehouseManagePermission(permissions.BasePermission):
    """Allows warehouse & location management to owner / admin_desk."""

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return can_view_inventory(request.user)
        return can_manage_warehouse(request.user)


class HasMovementManagePermission(permissions.BasePermission):
    """Allows movement operations to authorized roles."""

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return can_view_inventory(request.user)
        return can_create_movement(request.user)
