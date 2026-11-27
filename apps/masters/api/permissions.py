"""
DRF permissions integrating with Kaveri Foods Master Data role system.
"""

from rest_framework import permissions

from apps.masters.permissions import can_manage_master, can_view_master


class HasMasterPermission(permissions.BasePermission):
    """
    Enforces Kaveri Foods ERP Master Data permissions across all modules:
    - Safe methods (GET, HEAD, OPTIONS): view permission for module.
    - Write methods (POST, PUT, PATCH, DELETE): manage permission for module.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        module = getattr(view, "module_name", "product")
        if request.method in permissions.SAFE_METHODS:
            return can_view_master(request.user, module)

        return can_manage_master(request.user, module)


# Backward compatibility alias
HasProductMasterPermission = HasMasterPermission
