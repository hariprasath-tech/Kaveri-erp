"""
Models for Kaveri Foods ERP Universal Data Import Center.
Tracks import jobs, execution statistics, error summaries, and rollback state.
"""

import uuid
from typing import ClassVar

from django.conf import settings
from django.db import models


class ImportJob(models.Model):
    """
    Records an uploaded bulk data import job, its lifecycle, validation summary,
    and row-level statistics.
    """

    STATUS_PENDING = "pending"
    STATUS_VALIDATED = "validated"
    STATUS_PROCESSING = "processing"
    STATUS_COMPLETED = "completed"
    STATUS_FAILED = "failed"
    STATUS_ROLLED_BACK = "rolled_back"

    STATUS_CHOICES: ClassVar[list[tuple[str, str]]] = [
        (STATUS_PENDING, "Pending"),
        (STATUS_VALIDATED, "Validated"),
        (STATUS_PROCESSING, "Processing"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_FAILED, "Failed"),
        (STATUS_ROLLED_BACK, "Rolled Back"),
    ]

    POLICY_SKIP = "skip"
    POLICY_UPDATE = "update"
    POLICY_REJECT = "reject"

    POLICY_CHOICES: ClassVar[list[tuple[str, str]]] = [
        (POLICY_SKIP, "Skip Duplicates"),
        (POLICY_UPDATE, "Update Existing Records"),
        (POLICY_REJECT, "Reject Duplicates (Abort on Duplicate)"),
    ]

    job_uuid = models.UUIDField(
        default=uuid.uuid4, unique=True, editable=False, db_index=True
    )
    category = models.CharField(max_length=64, db_index=True)
    original_filename = models.CharField(max_length=255)
    file_format = models.CharField(max_length=10)  # 'xlsx' or 'csv'
    file_path = models.CharField(max_length=512)
    selected_sheet = models.CharField(max_length=128, default="", blank=True)

    status = models.CharField(
        max_length=32,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
        db_index=True,
    )

    duplicate_policy = models.CharField(
        max_length=32,
        choices=POLICY_CHOICES,
        default=POLICY_SKIP,
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="import_jobs",
    )

    total_rows = models.PositiveIntegerField(default=0)
    successful_rows = models.PositiveIntegerField(default=0)
    failed_rows = models.PositiveIntegerField(default=0)
    skipped_rows = models.PositiveIntegerField(default=0)

    column_mapping = models.JSONField(default=dict, blank=True)
    validation_summary = models.JSONField(default=dict, blank=True)
    error_details = models.JSONField(default=list, blank=True)
    imported_record_ids = models.JSONField(default=list, blank=True)
    can_rollback = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]  # noqa: RUF012
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["category", "status"]),
            models.Index(fields=["user", "created_at"]),
        ]

    def __str__(self):
        return f"ImportJob({self.category}, {self.original_filename}, status={self.status})"
