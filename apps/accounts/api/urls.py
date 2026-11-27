"""
DRF URL routing for Accounts and Users.
"""

from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.accounts.api.views import CurrentUserAPIView, UserManagementViewSet

app_name = "accounts_api"

router = DefaultRouter()
router.register(r"users", UserManagementViewSet, basename="user")

urlpatterns = [
    path("me/", CurrentUserAPIView.as_view(), name="current_user"),
    *router.urls,
]
