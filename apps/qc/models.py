"""
Quality Control & Laboratory Testing Models for Kaveri Foods Order-to-Audit ERP.
Includes:
- Quality Inspection Checklists & Test Parameters
- Inward Material Inspection Records
- Internal Quality Release Notes (Self-Declaration under FSSAI License)
- Quarantine and defect tracking
"""

from decimal import Decimal
from typing import ClassVar

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.inventory.models import Batch
from apps.masters.models import ProductCategory

User = get_user_model()


class InspectionChecklist(models.Model):
    """
    Testing standard template for raw materials, packaging, or finished savories.
    """

    name = models.CharField(
        max_length=128,
        unique=True,
        help_text="Checklist standard name (e.g. Raw Material - Edible Oil Quality Standards).",
    )
    category = models.ForeignKey(
        ProductCategory,
        on_delete=models.PROTECT,
        related_name="qc_checklists",
        help_text="Product category standard applies to.",
    )
    is_mandatory = models.BooleanField(
        default=True,
        help_text="If true, batches cannot be released without an approved inspection.",
    )
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("name",)
        verbose_name = "Inspection Checklist"
        verbose_name_plural = "Inspection Checklists"

    def __str__(self):
        return f"{self.name} ({self.category.name})"


class InspectionParameter(models.Model):
    """
    Specific physical, chemical, or sensory parameter measured in laboratory tests.
    """

    checklist = models.ForeignKey(
        InspectionChecklist,
        on_delete=models.CASCADE,
        related_name="parameters",
    )
    parameter_name = models.CharField(
        max_length=64,
        help_text="Parameter measured (e.g. Free Fatty Acids (FFA), Moisture %, Sensory Smell).",
    )
    min_acceptable_value = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        null=True,
        blank=True,
        help_text="Minimum permissible threshold (null if no lower bound).",
    )
    max_acceptable_value = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        null=True,
        blank=True,
        help_text="Maximum permissible threshold (null if no upper bound).",
    )
    target_value = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        null=True,
        blank=True,
        help_text="Ideal target value.",
    )
    uom = models.CharField(
        max_length=16,
        blank=True,
        help_text="Unit of measure for this test (e.g. %, ppm, pH, visual).",
    )
    is_critical = models.BooleanField(
        default=False,
        help_text="Critical Control Point (CCP) / Safety Hazard if failed.",
    )

    class Meta:
        ordering = ("checklist", "parameter_name")
        verbose_name = "Inspection Parameter"
        verbose_name_plural = "Inspection Parameters"

    def __str__(self):
        return f"{self.checklist.name} > {self.parameter_name} ({self.uom})"

    def clean(self):
        if (
            self.min_acceptable_value is not None
            and self.max_acceptable_value is not None
            and self.max_acceptable_value < self.min_acceptable_value
        ):
            raise ValidationError("Maximum acceptable value cannot be less than minimum acceptable value.")


class QualityInspection(models.Model):
    """
    Laboratory testing slip recorded for an inward GRN line or finished production lot.
    """

    VERDICT_CHOICES: ClassVar[tuple] = (
        ("PENDING", "Pending Lab Verdict"),
        ("PASS", "Pass / Accepted"),
        ("FAIL", "Fail / Rejected"),
        ("CONDITIONAL_PASS", "Conditional Pass / Deviation Approved"),
    )

    inspection_slip_number = models.CharField(
        max_length=32,
        unique=True,
        db_index=True,
        help_text="Unique Lab Test Slip number (e.g. QC-2026-0001).",
    )
    grn_item = models.ForeignKey(
        "procurement.GRNItem",
        on_delete=models.PROTECT,
        related_name="qc_inspections",
        help_text="Inward material line under test.",
    )
    checklist = models.ForeignKey(
        InspectionChecklist,
        on_delete=models.PROTECT,
        related_name="inspections",
    )
    batch = models.ForeignKey(
        Batch,
        on_delete=models.PROTECT,
        related_name="qc_records",
        help_text="Material batch lot tested.",
    )
    sample_size = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        help_text="Physical sample quantity drawn for lab testing.",
    )
    test_results = models.JSONField(
        default=dict,
        blank=True,
        help_text="Observed values mapped by parameter ID or name.",
    )
    verdict = models.CharField(
        max_length=20,
        choices=VERDICT_CHOICES,
        default="PENDING",
        db_index=True,
    )
    defect_notes = models.TextField(blank=True)
    inspected_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="qc_inspections",
    )
    inspected_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ("-inspected_at", "-id")
        verbose_name = "Quality Inspection Slip"
        verbose_name_plural = "Quality Inspection Slips"

    def __str__(self):
        return f"{self.inspection_slip_number} - Batch {self.batch.batch_number} [{self.verdict}]"


class InternalQCReleaseCertificate(models.Model):
    """
    Internal Food Safety & Quality Release Note.
    Authorized factory clearance document certifying self-declaration under FSSAI license.
    NOTE: This is an internal manufacturing clearance, NOT an official government-issued certificate.
    """

    certificate_number = models.CharField(
        max_length=48,
        unique=True,
        db_index=True,
        help_text="Unique Internal Release Certificate reference (e.g. REL-2026-0001).",
    )
    inspection = models.OneToOneField(
        QualityInspection,
        on_delete=models.PROTECT,
        related_name="release_certificate",
    )
    batch = models.ForeignKey(
        Batch,
        on_delete=models.PROTECT,
        related_name="release_certificates",
    )
    fssai_license_number = models.CharField(
        max_length=32,
        default="12423000000001",
        help_text="Kaveri Foods manufacturing facility FSSAI license number.",
    )
    digital_signature_hash = models.CharField(
        max_length=64,
        help_text="SHA-256 cryptographic verification token for the inspection results.",
    )
    disclaimer = models.TextField(
        default=(
            "Internal Factory Quality Clearance — Produced under FSSAI License No. 12423000000001 "
            "by Kaveri Foods. Not an official government regulatory certificate."
        ),
        help_text="Statutory non-representation disclaimer.",
    )
    authorized_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="certificates_authorized",
    )
    issued_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ("-issued_at", "-id")
        verbose_name = "Internal QC Release Certificate"
        verbose_name_plural = "Internal QC Release Certificates"

    def __str__(self):
        return f"{self.certificate_number} - Batch {self.batch.batch_number} (FSSAI Lic: {self.fssai_license_number})"
