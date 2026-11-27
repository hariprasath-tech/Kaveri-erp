"""
Root URL Configuration for Kaveri Foods ERP.
"""

from django.contrib import admin
from django.urls import include, path

from apps.accounts.views import home_redirect
from apps.core.views import healthz, offline_view, service_worker_view, settings_view, styleguide_view
from apps.users import views as views_users

urlpatterns = [
    # Service Worker
    path("sw.js", service_worker_view, name="service_worker"),
    # Offline Fallback Page for PWA
    path("offline/", offline_view, name="offline"),
    # Healthcheck Endpoint (Zero-Auth, Lightweight DB Ping)
    path("healthz", healthz, name="healthz"),
    path("healthz/", healthz, name="healthz_slash"),
    # Styleguide
    path("styleguide/", styleguide_view, name="styleguide"),
    # Settings & Preferences
    path("settings/", settings_view, name="settings"),
    path("settings/users/", views_users.user_list, name="settings_users"),
    path("settings/roles/", views_users.role_permission_matrix, name="settings_roles"),
    path("settings/sessions/", views_users.active_sessions_view, name="settings_sessions"),
    path("settings/general/", views_users.system_general_settings, name="settings_general"),
    # Users Management App (Module 13)
    path("users/", include("apps.users.urls")),
    # HR, Labor & Attendance (Batch 6 / Module 11)
    path("hr/", include("apps.hr.urls")),
    # Authentication & Accounts
    path("accounts/", include("apps.accounts.urls")),
    # Master Data Management
    path("masters/", include("apps.masters.urls")),
    # Inventory Management (Phase B2)
    path("inventory/", include("apps.inventory.urls")),
    # Procurement & Purchasing (Batch 3)
    path("procurement/", include("apps.procurement.urls")),
    # Quality Control & Lab Testing (Batch 3)
    path("qc/", include("apps.qc.urls")),
    # Production Planning & Manufacturing (Batch 3)
    path("production/", include("apps.production.urls")),
    # Sales & Commercial Booking (Batch 4)
    path("sales/", include("apps.sales.urls")),
    # Dispatch, Logistics & Invoicing (Batch 4)
    path("dispatch/", include("apps.dispatch.urls")),
    # Finance, General Ledger & Accounting (Batch 5)
    path("finance/", include("apps.finance.urls")),
    # GST & Statutory Compliance (Batch 5)
    path("gst/", include("apps.gst.urls")),
    # Reports, BI & Audit Trails (Batch 5)
    path("reports/", include("apps.reports.urls")),
    # Universal Excel & CSV Import Center
    path("imports/", include("apps.imports.urls")),
    # Shared REST API v1
    path("api/v1/", include("apps.api.urls")),
    # Admin
    path("admin/", admin.site.urls),
    # Root redirect to landing / login
    path("", home_redirect, name="home"),
]
