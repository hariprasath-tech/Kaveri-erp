"""
DRF Serializers for Data Import Center jobs and history.
"""

from rest_framework import serializers

from apps.imports.models import ImportJob


class ImportJobListSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = ImportJob
        fields = (
            "job_uuid",
            "category",
            "original_filename",
            "file_format",
            "status",
            "duplicate_policy",
            "username",
            "total_rows",
            "successful_rows",
            "failed_rows",
            "skipped_rows",
            "can_rollback",
            "created_at",
            "completed_at",
        )


class ImportJobDetailSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = ImportJob
        fields = (
            "job_uuid",
            "category",
            "original_filename",
            "file_format",
            "selected_sheet",
            "status",
            "duplicate_policy",
            "username",
            "total_rows",
            "successful_rows",
            "failed_rows",
            "skipped_rows",
            "validation_summary",
            "error_details",
            "can_rollback",
            "created_at",
            "completed_at",
        )
