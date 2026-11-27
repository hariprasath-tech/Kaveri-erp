"""
User Directory, Role Permissions & Access Control Views for Kaveri Foods ERP.
F3.2 Batch 6 Implementation (Zero Database Mutation / Preview Contract Mode).
"""

from django.shortcuts import render

from apps.accounts.decorators import role_required
from apps.core import fixtures


@role_required("owner", "admin_desk")
def user_list(request):
    """User account directory with roles, authentication status, and last login."""
    users = fixtures.get_users_directory_preview()
    q = request.GET.get("q", "").strip().lower()
    role_filter = request.GET.get("role", "").strip()

    if q:
        users = [
            u for u in users
            if q in u["username"].lower() or q in u["full_name"].lower() or q in u["email"].lower()
        ]
    if role_filter:
        users = [u for u in users if u["role"] == role_filter]

    return render(
        request,
        "users/user_list.html",
        {
            "title": "User Administration — Kaveri Foods ERP",
            "active_nav": "users",
            "users_list": users,
            "query": q,
            "role_filter": role_filter,
            "is_preview": True,
        },
    )


@role_required("owner")
def role_permission_matrix(request):
    """Granular Role-Based Access Control matrix across all ERP modules."""
    matrix = fixtures.get_rbac_matrix_preview()
    return render(
        request,
        "users/roles.html",
        {
            "title": "Role & Permission Matrix — Kaveri Foods ERP",
            "active_nav": "users",
            "matrix": matrix,
            "is_preview": True,
        },
    )


@role_required("owner")
def active_sessions_view(request):
    """Active user sessions, IPs, devices, and security telemetry."""
    sessions = fixtures.get_active_sessions_preview()
    return render(
        request,
        "users/sessions.html",
        {
            "title": "Active Sessions & Security Telemetry — Kaveri Foods ERP",
            "active_nav": "users",
            "sessions": sessions,
            "is_preview": True,
        },
    )


@role_required("owner", "admin_desk")
def system_general_settings(request):
    """Company settings, plant configuration, statutory identifiers, and printer setups."""
    settings_data = fixtures.get_system_settings_preview()
    return render(
        request,
        "settings/general.html",
        {
            "title": "System Configuration & Preferences — Kaveri Foods ERP",
            "active_nav": "settings",
            "settings_data": settings_data,
            "is_preview": True,
        },
    )
