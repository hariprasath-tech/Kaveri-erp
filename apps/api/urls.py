"""
Root API v1 routing for Kaveri Foods ERP.
Integrates Masters, Imports, and Accounts endpoints.
"""

from django.urls import include, path

app_name = "api_v1"

urlpatterns = [
    path("masters/", include("apps.masters.api.urls")),
    path("inventory/", include("apps.inventory.api.urls")),
    path("imports/", include("apps.imports.api.urls")),
    path("accounts/", include("apps.accounts.api.urls")),
    path("assistant/", include("apps.api.assistant.urls")),
]
