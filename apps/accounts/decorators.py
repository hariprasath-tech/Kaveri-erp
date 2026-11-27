"""
Role-based access control decorators and mixins.
Enforces that authenticated users belong to at least one of the allowed roles.
"""

from functools import wraps

from django.contrib.auth.mixins import AccessMixin
from django.core.exceptions import PermissionDenied


def role_required(*allowed_roles):
    """
    Decorator for views that checks whether a user has at least one of the specified roles.
    Superusers bypass role restrictions.
    Unauthenticated users are redirected to LOGIN_URL.
    Authenticated users lacking permissions receive HTTP 403 (PermissionDenied).
    """

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                from django.contrib.auth.views import redirect_to_login

                return redirect_to_login(request.get_full_path())

            if request.user.is_superuser:
                return view_func(request, *args, **kwargs)

            user_groups = set(request.user.groups.values_list("name", flat=True))
            if any(role in user_groups for role in allowed_roles):
                return view_func(request, *args, **kwargs)

            raise PermissionDenied(
                f"User '{request.user.username}' lacks required role from: {allowed_roles}"
            )

        return _wrapped_view

    return decorator


class RoleRequiredMixin(AccessMixin):
    """CBV Mixin that enforces role membership."""

    allowed_roles: tuple = ()

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()

        if request.user.is_superuser:
            return super().dispatch(request, *args, **kwargs)

        user_groups = set(request.user.groups.values_list("name", flat=True))
        if any(role in user_groups for role in self.allowed_roles):
            return super().dispatch(request, *args, **kwargs)

        raise PermissionDenied(
            f"User '{request.user.username}' lacks required role from: {self.allowed_roles}"
        )
