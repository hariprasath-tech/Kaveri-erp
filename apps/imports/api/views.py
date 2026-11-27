"""
DRF ViewSets for Import Jobs.
Only authorized administrative and accounting roles can inspect import history.
"""

from rest_framework import permissions, viewsets

from apps.imports.api.serializers import ImportJobDetailSerializer, ImportJobListSerializer
from apps.imports.models import ImportJob


class CanViewImportsPermission(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        roles = set(request.user.groups.values_list("name", flat=True))
        return bool(roles & {"owner", "admin_desk", "accountant"})


class ImportJobViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Read-only API for querying past import jobs and validation summaries.
    """

    permission_classes = (permissions.IsAuthenticated, CanViewImportsPermission)
    queryset = ImportJob.objects.select_related("user").order_by("-created_at")
    lookup_field = "job_uuid"

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ImportJobDetailSerializer
        return ImportJobListSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        category = self.request.query_params.get("category")
        if category:
            qs = qs.filter(category=category)
        status_param = self.request.query_params.get("status")
        if status_param:
            qs = qs.filter(status=status_param)
        return qs
