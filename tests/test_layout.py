"""
Unit tests for Kaveri Foods ERP F1.1 Global Application Layout, Sidebar Navigation, and Topbar.
"""
from pathlib import Path

import django
from django.conf import settings

BASE_DIR = Path(__file__).resolve().parent.parent

if not settings.configured:
    settings.configure(
        DEBUG=True,
        SECRET_KEY="test-secret-key-for-layout-tests",
        TEMPLATES=[
            {
                "BACKEND": "django.template.backends.django.DjangoTemplates",
                "DIRS": [BASE_DIR / "templates"],
                "APP_DIRS": False,
                "OPTIONS": {
                    "context_processors": [
                        "django.template.context_processors.debug",
                        "django.template.context_processors.request",
                    ],
                },
            }
        ],
        STATIC_URL="/static/",
        STATICFILES_DIRS=[BASE_DIR / "static"],
        INSTALLED_APPS=[
            "django.contrib.staticfiles",
            "django.contrib.auth",
            "django.contrib.contenttypes",
        ],
    )
    django.setup()

from django.contrib.auth.models import AnonymousUser, User
from django.template.loader import render_to_string
from django.test import RequestFactory


def test_sidebar_contains_all_required_navigation_items():
    """Sidebar must contain all 13 items specified in F1.1 requirements."""
    factory = RequestFactory()
    request = factory.get("/accounts/landing/")
    request.user = AnonymousUser()

    html = render_to_string(
        "components/sidebar.html",
        {"is_mobile": False, "active_nav": "dashboard"},
        request=request,
    )

    # 1. Branding
    assert "Kaveri Foods" in html
    assert "Order-to-Audit ERP" in html
    # 2. Dashboard
    assert "Dashboard" in html
    # 3. Masters
    assert "Masters" in html
    # 4. Inventory
    assert "Inventory" in html
    assert "Phase B2" in html
    # 5. Procurement
    assert "Procurement" in html
    assert "Phase B3" in html
    # 6. Production
    assert "Production" in html
    # 7. Sales
    assert "Sales" in html
    # 8. Orders
    assert "Orders" in html
    # 9. Dispatch
    assert "Dispatch" in html
    assert "Phase B6" in html
    # 10. Finance
    assert "Finance" in html
    # 11. Reports
    assert "Reports" in html
    # 12. Audit Trail
    assert "Audit Trail" in html
    # 13. Settings
    assert "Settings" in html


def test_sidebar_active_state_highlighting():
    """Active navigation state must highlight with deep forest green styling."""
    factory = RequestFactory()
    request = factory.get("/accounts/salesman/")
    request.user = AnonymousUser()

    # When active_nav is 'sales'
    html = render_to_string(
        "components/sidebar.html",
        {"is_mobile": False, "active_nav": "sales"},
        request=request,
    )
    assert "bg-[#164e3b]" in html
    assert "text-emerald-200" in html


def test_topbar_structure_and_accessibility():
    """Topbar must implement Breadcrumb, Global Search, Notifications, and User Menu."""
    factory = RequestFactory()
    request = factory.get("/accounts/landing/")
    test_user = User(username="admin_user")
    request.user = test_user

    html = render_to_string(
        "components/topbar.html",
        {"role_title": "Factory Admin Desk", "role_name": "admin_desk", "user": test_user},
        request=request,
    )

    # 1. Breadcrumb navigation
    assert 'aria-label="Breadcrumb"' in html
    assert "Kaveri ERP" in html
    assert "Factory Admin Desk" in html

    # 2. Global search UI with Ctrl+K
    assert 'placeholder="Search orders, stock, invoices... (Ctrl+K)"' in html
    assert "Ctrl+K" in html

    # 3. Notification icon
    assert 'aria-label="Notifications"' in html
    assert "Factory Alerts & Updates" in html

    # 4. User profile menu & POST logout
    assert "admin_user" in html
    assert "Sign Out" in html
    assert 'data-logout' in html

    # 5. Mobile hamburger button
    assert 'aria-label="Open sidebar navigation"' in html
    assert "@click=\"sidebarOpen = true\"" in html


def test_role_placeholder_renders_with_base_app_shell():
    """Role landing placeholder template integrates cleanly into base_app shell."""
    factory = RequestFactory()
    request = factory.get("/accounts/production/")
    test_user = User(username="production")
    request.user = test_user

    html = render_to_string(
        "accounts/role_placeholder.html",
        {
            "role_title": "Production Supervisor Desk",
            "role_name": "production",
            "description": "Raw material issues, batch runs, planned vs actual variance, and unit costing.",
            "user": test_user,
        },
        request=request,
    )

    # Full document structure
    assert "<!DOCTYPE html>" in html
    # Sidebar components
    assert "Kaveri Foods" in html
    assert "Order-to-Audit ERP" in html
    assert "Production Supervisor Desk" in html
    # Responsive mobile drawer
    assert 'aria-label="Mobile Navigation"' in html
    assert 'aria-label="Desktop Navigation"' in html
    # Global topbar
    assert 'aria-label="Breadcrumb"' in html
    # Fast switching matrix
    assert "Salesman Portal" in html
    assert "Admin Order Desk" in html
