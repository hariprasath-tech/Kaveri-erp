"""
DRF ViewSets for User Accounts and Profiles.
"""

from django.contrib.auth import get_user_model
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.api.serializers import (
    UserListSerializer,
    UserProfileSerializer,
    UserUpdateSerializer,
)
from apps.core.events import publish_erp_event

User = get_user_model()


class CanManageUsersPermission(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        roles = set(request.user.groups.values_list("name", flat=True))
        return bool(roles & {"owner", "admin_desk"})


class CurrentUserAPIView(APIView):
    """
    Returns the authenticated user's profile and active roles.
    """

    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request, *args, **kwargs):
        serializer = UserProfileSerializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)


class UserManagementViewSet(viewsets.ModelViewSet):
    """
    User account administration endpoint for Factory Admin and Owner roles.
    Allows viewing, activating/deactivating, and role assignment.
    """

    permission_classes = (permissions.IsAuthenticated, CanManageUsersPermission)
    queryset = User.objects.prefetch_related("groups").order_by("username")
    http_method_names = ["get", "put", "patch", "head", "options"]

    def get_serializer_class(self):
        if self.action in ("update", "partial_update"):
            return UserUpdateSerializer
        return UserListSerializer

    def perform_update(self, serializer):
        user = serializer.save()
        publish_erp_event(
            module="user",
            action="update",
            record_id=user.pk,
            extra={"username": user.username, "is_active": user.is_active},
        )

    @action(detail=True, methods=["post"], url_path="toggle-active")
    def toggle_active(self, request, pk=None):
        target_user = self.get_object()
        target_user.is_active = not target_user.is_active
        target_user.save(update_fields=["is_active"])
        act = "update" if target_user.is_active else "deactivate"
        publish_erp_event(
            module="user",
            action=act,
            record_id=target_user.pk,
            extra={"username": target_user.username, "is_active": target_user.is_active},
        )
        serializer = UserListSerializer(target_user)
        return Response(serializer.data, status=status.HTTP_200_OK)
