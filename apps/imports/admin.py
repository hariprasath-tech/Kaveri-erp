"""
Admin configuration for Kaveri Foods ERP Data Import Center.
"""

from django.contrib import admin

from apps.imports.models import ImportJob


@admin.register(ImportJob)
class ImportJobAdmin(admin.ModelAdmin):
    list_display = (
        "original_filename",
        "category",
        "file_format",
        "status",
        "total_rows",
        "successful_rows",
        "failed_rows",
        "skipped_rows",
        "user",
        "created_at",
    )
    list_filter = ("category", "status", "file_format", "created_at")
    search_fields = ("original_filename", "category")
    readonly_fields = (
        "job_uuid",
        "created_at",
        "completed_at",
        "validation_summary",
        "error_details",
        "imported_record_ids",
    )
