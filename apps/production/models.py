"""
Manufacturing, Recipes & Plant Operations Models for Kaveri Foods ERP.
Module 04: Production Planning, Recipes (BOM), Floor Requisitions, Stage Logs, and Yield Tracking.
Strictly enforces Python Decimal arithmetic and connects with canonical Inventory and QC.
"""

from decimal import Decimal
from typing import ClassVar

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.inventory.models import Batch, StockMovement, Warehouse
from apps.masters.models import Product, Unit

User = get_user_model()


class BillOfMaterials(models.Model):
    """
    Standard Bill of Materials (BOM) & Manufacturing Recipe Header.
    Defines the standard formulation, batch output size, and standard scrap/labor allowances.
    """

    STATUS_CHOICES: ClassVar[tuple] = (
        ("DRAFT", "Draft"),
        ("APPROVED", "Approved"),
        ("REVISED", "Revised"),
        ("ARCHIVED", "Archived"),
    )

    bom_code = models.CharField(
        max_length=32,
        unique=True,
        db_index=True,
        help_text="Unique BOM / Recipe code (e.g. BOM-MRK-001).",
    )
    finished_product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="bom_recipes",
        help_text="Finished or semi-finished savory product produced by this recipe.",
    )
    batch_size = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        help_text="Standard batch yield quantity (e.g. 200.0000 KG or 1000 PKT).",
    )
    yield_unit = models.ForeignKey(
        Unit,
        on_delete=models.PROTECT,
        related_name="bom_yield_units",
        help_text="Standard unit of measure for batch yield.",
    )
    labor_allowance_inr = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Estimated labor cost per standard batch in INR.",
    )
    overhead_allowance_inr = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Estimated overhead allocation per standard batch in INR.",
    )
    scrap_allowance_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("1.50"),
        help_text="Tolerable standard scrap allowance percentage.",
    )
    version = models.PositiveSmallIntegerField(
        default=1,
        help_text="Recipe revision version (starts at 1).",
    )
    is_active = models.BooleanField(default=True, db_index=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="DRAFT",
        db_index=True,
    )
    approved_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="approved_boms",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True, help_text="Formulation process instructions.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("bom_code",)
        verbose_name = "Bill of Materials"
        verbose_name_plural = "Bills of Materials"

    def __str__(self):
        return f"{self.bom_code} - {self.finished_product.name} (v{self.version})"

    def clean(self):
        self.bom_code = self.bom_code.strip().upper()
        if self.finished_product.product_type not in ("finished_goods", "semi_finished_goods"):
            raise ValidationError(
                {"finished_product": "BOM target must be a Finished Goods or Semi-Finished product."}
            )
        if self.batch_size <= Decimal("0"):
            raise ValidationError({"batch_size": "Standard batch size must be greater than zero."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class BOMIngredient(models.Model):
    """
    Ingredient line item specifying raw or packaging material required for a standard BOM batch.
    """

    STAGE_CHOICES: ClassVar[tuple] = (
        ("MIXING", "Mixing / Dough Preparation"),
        ("EXTRUSION", "Extrusion / Shaping"),
        ("FRYING", "Continuous Frying"),
        ("SEASONING", "Seasoning / Coating"),
        ("PACKING", "Primary / Secondary Packing"),
        ("GENERAL", "General / Blending"),
    )

    bom = models.ForeignKey(
        BillOfMaterials,
        on_delete=models.CASCADE,
        related_name="ingredients",
        help_text="Parent Bill of Materials recipe.",
    )
    raw_material = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="bom_usages",
        help_text="Raw or packaging material SKU.",
    )
    quantity_required = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        help_text="Quantity required per standard batch size.",
    )
    unit = models.ForeignKey(
        Unit,
        on_delete=models.PROTECT,
        related_name="ingredient_units",
        help_text="Unit of measure for this ingredient.",
    )
    scrap_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Process loss allowance percentage for this specific ingredient.",
    )
    stage = models.CharField(
        max_length=32,
        choices=STAGE_CHOICES,
        default="GENERAL",
        help_text="Manufacturing stage where ingredient is introduced.",
    )

    class Meta:
        ordering = ("stage", "raw_material__name")
        verbose_name = "BOM Ingredient"
        verbose_name_plural = "BOM Ingredients"
        constraints = [
            models.UniqueConstraint(
                fields=["bom", "raw_material", "stage"],
                name="unique_bom_ingredient_stage",
            )
        ]

    def __str__(self):
        return f"{self.raw_material.name}: {self.quantity_required} {self.unit.code} [{self.stage}]"

    def clean(self):
        if self.raw_material.pk == self.bom.finished_product_id:
            raise ValidationError(
                {"raw_material": "A product cannot be an ingredient of itself."}
            )
        if self.raw_material.product_type not in ("raw_material", "packaging_material", "semi_finished_goods"):
            raise ValidationError(
                {"raw_material": "BOM ingredients must be raw materials, packaging materials, or semi-finished mixes."}
            )
        if self.quantity_required <= Decimal("0"):
            raise ValidationError({"quantity_required": "Quantity required must be strictly positive."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class ProductionRun(models.Model):
    """
    Shop Floor Manufacturing Batch Order.
    Tracks scheduled production, material reservation, stage progression, scrap, and packaged output.
    """

    STATUS_CHOICES: ClassVar[tuple] = (
        ("PLANNED", "Planned / Scheduled"),
        ("SHORTAGE_HOLD", "Shortage Hold"),
        ("MATERIAL_RESERVED", "Material Reserved"),
        ("IN_PROCESS", "In Process"),
        ("COMPLETED", "Completed"),
        ("CANCELLED", "Cancelled"),
    )

    LINE_CHOICES: ClassVar[tuple] = (
        ("LINE-1", "Continuous Frying & Extrusion Line 1"),
        ("LINE-2", "Extrusion Line 2"),
        ("LINE-3", "Packaging Line 3"),
        ("GENERAL", "General Plant Floor"),
    )

    SHIFT_CHOICES: ClassVar[tuple] = (
        ("SHIFT_A", "Morning Shift (06:00 - 14:00)"),
        ("SHIFT_B", "Evening Shift (14:00 - 22:00)"),
        ("SHIFT_N", "Night Shift (22:00 - 06:00)"),
        ("GENERAL", "General Shift (09:00 - 17:30)"),
    )

    run_number = models.CharField(
        max_length=32,
        unique=True,
        db_index=True,
        help_text="Unique production run number (e.g. RUN-2026-0001).",
    )
    batch_code = models.CharField(
        max_length=64,
        db_index=True,
        help_text="Target manufacturing batch / lot code (e.g. B-2026-1123-01).",
    )
    bom = models.ForeignKey(
        BillOfMaterials,
        on_delete=models.PROTECT,
        related_name="production_runs",
        help_text="Recipe formulation used for this batch.",
    )
    target_product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="production_runs",
        help_text="Savory product SKU being produced.",
    )
    planned_quantity = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        help_text="Target planned quantity in BOM yield units.",
    )
    actual_output_quantity = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        default=Decimal("0.0000"),
        help_text="Actual verified good finished output packaged.",
    )
    scrap_quantity = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        default=Decimal("0.0000"),
        help_text="Total process scrap / floor waste recorded (in KG).",
    )
    yield_variance_percent = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Percentage variance compared to standard planned recipe yield.",
    )
    line_number = models.CharField(
        max_length=32,
        choices=LINE_CHOICES,
        default="LINE-1",
        help_text="Physical manufacturing line assigned.",
    )
    shift = models.CharField(
        max_length=16,
        choices=SHIFT_CHOICES,
        default="SHIFT_A",
        help_text="Factory operational shift.",
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PLANNED",
        db_index=True,
    )
    start_time = models.DateTimeField(null=True, blank=True)
    end_time = models.DateTimeField(null=True, blank=True)
    supervisor = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="supervised_runs",
        help_text="Plant supervisor responsible for line run.",
    )
    source_warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="runs_sourced",
        help_text="Raw material origin warehouse (e.g. WH-RAW).",
    )
    target_warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="runs_targeted",
        help_text="Destination warehouse for finished goods (e.g. WH-MAIN).",
    )
    output_batch = models.ForeignKey(
        Batch,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="produced_by_run",
        help_text="Inventory batch created for the finished product.",
    )
    is_output_posted = models.BooleanField(
        default=False,
        help_text="Guarantees single inventory receipt posting per run.",
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "Production Run"
        verbose_name_plural = "Production Runs"

    def __str__(self):
        return f"{self.run_number} [{self.batch_code}] - {self.target_product.name} ({self.status})"

    def clean(self):
        self.run_number = self.run_number.strip().upper()
        self.batch_code = self.batch_code.strip().upper()
        if self.target_product_id != self.bom.finished_product_id:
            raise ValidationError(
                {"target_product": "Target product must match the recipe target product."}
            )
        if self.planned_quantity <= Decimal("0"):
            raise ValidationError({"planned_quantity": "Planned quantity must be strictly positive."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class ProductionRequisition(models.Model):
    """
    Floor Raw Material Requisition linking a production run to physical inventory deduction.
    """

    STATUS_CHOICES: ClassVar[tuple] = (
        ("REQUESTED", "Requested"),
        ("RESERVED", "Material Reserved"),
        ("ISSUED_TO_FLOOR", "Issued to Floor"),
        ("SHORTAGE_HOLD", "Shortage Hold"),
        ("CANCELLED", "Cancelled"),
    )

    requisition_number = models.CharField(
        max_length=32,
        unique=True,
        db_index=True,
        help_text="Unique requisition number (e.g. REQ-2026-0001).",
    )
    production_run = models.ForeignKey(
        ProductionRun,
        on_delete=models.CASCADE,
        related_name="requisitions",
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="REQUESTED",
        db_index=True,
    )
    requested_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="requisitions_requested",
    )
    issued_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="requisitions_issued",
    )
    issued_at = models.DateTimeField(null=True, blank=True)
    stock_movement = models.OneToOneField(
        StockMovement,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="production_requisition",
        help_text="Canonical StockMovement record deducting materials from warehouse ledger.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "Production Requisition"
        verbose_name_plural = "Production Requisitions"

    def __str__(self):
        return f"{self.requisition_number} for Run {self.production_run.run_number} ({self.status})"


class ProductionStageLog(models.Model):
    """
    Hourly telemetry, process parameter tracking, and stage completion logs during a production run.
    """

    production_run = models.ForeignKey(
        ProductionRun,
        on_delete=models.CASCADE,
        related_name="stage_logs",
    )
    stage = models.CharField(
        max_length=32,
        help_text="Operational stage (e.g. MIXING, EXTRUSION, FRYING, SEASONING, PACKING).",
    )
    hour_interval = models.CharField(
        max_length=32,
        help_text="Logged operational interval (e.g. 07:30 - 08:30).",
    )
    temperature_celsius = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Fryer oil temperature in degrees Celsius.",
    )
    oil_absorption_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Measured oil absorption percentage.",
    )
    output_quantity = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        default=Decimal("0.0000"),
        help_text="Units or weight processed during this interval.",
    )
    scrap_quantity = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        default=Decimal("0.0000"),
        help_text="Floor scrap or waste generated during this interval.",
    )
    downtime_minutes = models.PositiveIntegerField(
        default=0,
        help_text="Machine or line downtime recorded during interval.",
    )
    downtime_reason = models.CharField(
        max_length=255,
        blank=True,
        help_text="Root cause of downtime (e.g. Pouch reel replacement, heater calibration).",
    )
    remarks = models.TextField(blank=True)
    logged_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="logged_stage_events",
    )
    logged_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ("logged_at",)
        verbose_name = "Production Stage Log"
        verbose_name_plural = "Production Stage Logs"

    def __str__(self):
        return f"{self.production_run.run_number} [{self.stage}] - {self.hour_interval}"
