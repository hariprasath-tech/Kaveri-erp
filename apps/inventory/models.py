"""
Inventory Management Models for Kaveri Foods Order-to-Audit ERP.
Includes:
- Warehouse and Storage Location management (Module 1)
- Stock Balance tracking per Product, Warehouse, Location, and Batch (Module 2)
- Opening Stock Entries (Module 3)
- Immutable Stock Movement Ledger (Module 4)
- Transactional Stock Movement Headers & Line Items (Module 5)
- Batch & Expiry tracking with FIFO support (Module 6)
- Reorder & Low Stock Alerts (Module 8)
- Stock Audit Logs (Module 13)
All quantities and valuation rates strictly use Python Decimal.
"""

from decimal import ROUND_HALF_UP, Decimal
from typing import ClassVar

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.masters.models import Product

User = get_user_model()


class Warehouse(models.Model):
    """
    Physical storage facility or processing plant warehouse.
    """

    code = models.CharField(
        max_length=32,
        unique=True,
        db_index=True,
        help_text="Unique warehouse code (e.g. WH-MAIN, WH-RAW, WH-PACK).",
    )
    name = models.CharField(max_length=128, help_text="Warehouse facility name.")
    plant_name = models.CharField(
        max_length=128,
        default="Plant 1 - Main Facility",
        help_text="Associated manufacturing plant or site.",
    )
    address = models.TextField(blank=True, help_text="Physical location address.")
    is_active = models.BooleanField(default=True, db_index=True)

    created_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="warehouses_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("code",)
        verbose_name = "Warehouse"
        verbose_name_plural = "Warehouses"

    def __str__(self):
        return f"{self.name} [{self.code}]"

    def clean(self):
        self.code = self.code.strip().upper()

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class StorageLocation(models.Model):
    """
    Specific aisle, rack, shelf, cold-room, or bin within a warehouse.
    """

    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.CASCADE,
        related_name="locations",
        help_text="Parent warehouse facility.",
    )
    code = models.CharField(
        max_length=32,
        db_index=True,
        help_text="Location code within warehouse (e.g. AISLE-1, RACK-A, BIN-04).",
    )
    name = models.CharField(max_length=128, help_text="Descriptive storage area name.")
    sub_location = models.CharField(
        max_length=64,
        blank=True,
        help_text="Sub-division, shelf number, or pallet slot ID.",
    )
    is_active = models.BooleanField(default=True, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("warehouse", "code")
        unique_together = ("warehouse", "code")
        verbose_name = "Storage Location"
        verbose_name_plural = "Storage Locations"

    def __str__(self):
        return f"{self.warehouse.code} / {self.code} - {self.name}"

    def clean(self):
        self.code = self.code.strip().upper()

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class Batch(models.Model):
    """
    Lot or batch production run with manufacturing and expiration dates.
    """

    BATCH_STATUS: ClassVar[tuple] = (
        ("ACTIVE", "Active / Available"),
        ("QUARANTINE", "Quality Quarantine"),
        ("EXPIRED", "Expired / Scrap"),
        ("RECALLED", "Recalled"),
    )

    batch_number = models.CharField(
        max_length=64,
        db_index=True,
        help_text="Unique batch/lot identifier (e.g. B-2026-0312).",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="batches",
        help_text="Manufactured or received product SKU.",
    )
    manufacturing_date = models.DateField(
        null=True, blank=True, help_text="Date of production/packaging."
    )
    expiry_date = models.DateField(
        null=True, blank=True, db_index=True, help_text="Best before or expiration date."
    )
    supplier_batch_number = models.CharField(
        max_length=64, blank=True, help_text="Original vendor lot number if raw material."
    )
    status = models.CharField(
        max_length=20, choices=BATCH_STATUS, default="ACTIVE", db_index=True
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("expiry_date", "created_at")
        unique_together = ("product", "batch_number")
        verbose_name = "Product Batch"
        verbose_name_plural = "Product Batches"

    def __str__(self):
        return f"{self.product.code} - Batch {self.batch_number}"

    def clean(self):
        self.batch_number = self.batch_number.strip().upper()
        if (
            self.manufacturing_date
            and self.expiry_date
            and self.expiry_date < self.manufacturing_date
        ):
            raise ValidationError(
                {"expiry_date": "Expiry date cannot be prior to manufacturing date."}
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    @property
    def is_expired(self) -> bool:
        if self.expiry_date:
            return self.expiry_date < timezone.now().date()
        return False

    @property
    def is_near_expiry(self) -> bool:
        """Returns True if batch expires within 30 days and is not yet expired."""
        if not self.expiry_date:
            return False
        today = timezone.now().date()
        return today <= self.expiry_date <= today + timezone.timedelta(days=30)


class StockBalance(models.Model):
    """
    Live on-hand inventory balance for a Product at a specific Warehouse, Location, and Batch.
    Maintained strictly by transactional services and audited by StockLedger.
    """

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="stock_balances",
        help_text="Product SKU.",
    )
    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="stock_balances",
        help_text="Storage warehouse.",
    )
    location = models.ForeignKey(
        StorageLocation,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="stock_balances",
        help_text="Specific storage bin/shelf.",
    )
    batch = models.ForeignKey(
        Batch,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="stock_balances",
        help_text="Associated batch if batch-tracked.",
    )
    quantity = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        default=Decimal("0.0000"),
        help_text="Physical on-hand quantity in product base UOM.",
    )
    allocated_quantity = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        default=Decimal("0.0000"),
        help_text="Reserved for active sales or production orders.",
    )
    valuation_rate = models.DecimalField(
        max_digits=18,
        decimal_places=8,
        default=Decimal("0.00000000"),
        help_text="Moving weighted average cost per base unit.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("product", "warehouse", "location")
        unique_together = ("product", "warehouse", "location", "batch")
        verbose_name = "Stock Balance"
        verbose_name_plural = "Stock Balances"

    def __str__(self):
        batch_str = f" [B:{self.batch.batch_number}]" if self.batch else ""
        return f"{self.product.code} @ {self.warehouse.code}: {self.quantity}{batch_str}"

    @property
    def available_quantity(self) -> Decimal:
        return self.quantity - self.allocated_quantity

    @property
    def total_valuation(self) -> Decimal:
        val = self.quantity * self.valuation_rate
        return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class StockLedger(models.Model):
    """
    Append-only, immutable transaction ledger recording every stock movement.
    Historical records can NEVER be modified or deleted directly.
    Corrections require compensatory reversal entries.
    """

    TRANSACTION_TYPES: ClassVar[tuple] = (
        ("OPENING", "Opening Stock"),
        ("RECEIPT", "Stock Receipt"),
        ("ISSUE", "Stock Issue"),
        ("TRANSFER_IN", "Stock Transfer (Inbound)"),
        ("TRANSFER_OUT", "Stock Transfer (Outbound)"),
        ("ADJUSTMENT_IN", "Stock Adjustment (Positive)"),
        ("ADJUSTMENT_OUT", "Stock Adjustment (Negative)"),
        ("RETURN_IN", "Stock Return (Customer Return)"),
        ("RETURN_OUT", "Stock Return (Supplier Return)"),
        ("REVERSAL", "Transaction Reversal"),
    )

    transaction_reference = models.CharField(
        max_length=64,
        db_index=True,
        help_text="Unique transaction or movement number.",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="ledger_entries",
    )
    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="ledger_entries",
    )
    location = models.ForeignKey(
        StorageLocation,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="ledger_entries",
    )
    batch = models.ForeignKey(
        Batch,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="ledger_entries",
    )
    transaction_type = models.CharField(
        max_length=20,
        choices=TRANSACTION_TYPES,
        db_index=True,
    )
    reference_document = models.CharField(
        max_length=128,
        blank=True,
        help_text="Reference PO, Invoice, Batch Run, or Adjustment Slip.",
    )
    quantity_in = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        default=Decimal("0.0000"),
    )
    quantity_out = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        default=Decimal("0.0000"),
    )
    unit_cost = models.DecimalField(
        max_digits=18,
        decimal_places=8,
        default=Decimal("0.00000000"),
    )
    total_cost = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    running_balance = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        help_text="Quantity balance at this location immediately after transaction.",
    )
    transaction_timestamp = models.DateTimeField(
        default=timezone.now,
        db_index=True,
    )
    created_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="stock_ledger_entries",
    )
    approved_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="stock_ledger_approvals",
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-transaction_timestamp", "-id")
        verbose_name = "Stock Ledger Entry"
        verbose_name_plural = "Stock Ledger Entries"

    def __str__(self):
        qty_str = f"+{self.quantity_in}" if self.quantity_in > 0 else f"-{self.quantity_out}"
        return f"{self.transaction_timestamp.strftime('%Y-%m-%d %H:%M')} [{self.transaction_type}] {self.product.code} {qty_str} -> Bal: {self.running_balance}"

    def clean(self):
        if self.quantity_in < Decimal("0.0000"):
            raise ValidationError({"quantity_in": "Quantity in cannot be negative."})
        if self.quantity_out < Decimal("0.0000"):
            raise ValidationError({"quantity_out": "Quantity out cannot be negative."})
        if self.quantity_in == Decimal("0.0000") and self.quantity_out == Decimal("0.0000"):
            raise ValidationError("Either quantity_in or quantity_out must be greater than zero.")

    def save(self, *args, **kwargs):
        # Prevent in-place modifications to existing historical entries
        if self.pk and not kwargs.get("force_insert", False):
            raise ValidationError("StockLedger records are immutable and cannot be updated.")
        self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("StockLedger records are immutable and cannot be deleted.")


class OpeningStockEntry(models.Model):
    """
    Initial opening stock balances established per product, warehouse, and location.
    Generates corresponding StockLedger and StockBalance records upon approval.
    """

    STATUS_CHOICES: ClassVar[tuple] = (
        ("DRAFT", "Draft"),
        ("APPROVED", "Approved"),
        ("REJECTED", "Rejected"),
    )

    entry_number = models.CharField(
        max_length=32,
        unique=True,
        blank=True,
        db_index=True,
        help_text="Unique entry reference (e.g. OPN-2026-0001).",
    )
    entry_date = models.DateField(default=timezone.now)
    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="opening_stock_entries",
    )
    location = models.ForeignKey(
        StorageLocation,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="opening_stock_entries",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="opening_stock_entries",
    )
    batch_number = models.CharField(max_length=64, blank=True)
    manufacturing_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    quantity = models.DecimalField(max_digits=18, decimal_places=4)
    unit_cost = models.DecimalField(max_digits=18, decimal_places=8)
    total_value = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0.00")
    )
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default="DRAFT", db_index=True
    )
    reference_number = models.CharField(max_length=64, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="opening_stocks_created",
    )
    approved_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="opening_stocks_approved",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-entry_date", "-id")
        verbose_name = "Opening Stock Entry"
        verbose_name_plural = "Opening Stock Entries"

    def __str__(self):
        return f"{self.entry_number} - {self.product.code} ({self.quantity})"

    def clean(self):
        if self.quantity <= Decimal("0.0000"):
            raise ValidationError({"quantity": "Opening quantity must be strictly positive."})
        if self.unit_cost < Decimal("0.00000000"):
            raise ValidationError({"unit_cost": "Unit cost cannot be negative."})
        val = self.quantity * self.unit_cost
        self.total_value = val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def save(self, *args, **kwargs):
        if not self.entry_number:
            import uuid
            year = timezone.now().strftime("%Y")
            self.entry_number = f"OPN-{year}-{uuid.uuid4().hex[:6].upper()}"
        self.full_clean()
        return super().save(*args, **kwargs)


class StockMovement(models.Model):
    """
    Header transaction for material receipts, issues, transfers, adjustments, and returns.
    """

    MOVEMENT_TYPES: ClassVar[tuple] = (
        ("RECEIPT", "Stock Receipt"),
        ("ISSUE", "Stock Issue"),
        ("TRANSFER", "Stock Transfer"),
        ("ADJUSTMENT", "Stock Adjustment"),
        ("RETURN", "Stock Return"),
    )

    STATUS_CHOICES: ClassVar[tuple] = (
        ("DRAFT", "Draft"),
        ("SUBMITTED", "Submitted"),
        ("APPROVED", "Approved / Completed"),
        ("REJECTED", "Rejected"),
        ("CANCELLED", "Cancelled"),
    )

    movement_number = models.CharField(
        max_length=32,
        unique=True,
        blank=True,
        db_index=True,
        help_text="Movement reference (e.g. REC-2026-0001, TRF-2026-0001).",
    )
    movement_type = models.CharField(
        max_length=20,
        choices=MOVEMENT_TYPES,
        db_index=True,
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="DRAFT",
        db_index=True,
    )
    source_warehouse = models.ForeignKey(
        Warehouse,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="movements_out",
        help_text="Origin warehouse for issues and transfers.",
    )
    source_location = models.ForeignKey(
        StorageLocation,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="movements_out",
    )
    dest_warehouse = models.ForeignKey(
        Warehouse,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="movements_in",
        help_text="Destination warehouse for receipts and transfers.",
    )
    dest_location = models.ForeignKey(
        StorageLocation,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="movements_in",
    )
    movement_date = models.DateField(default=timezone.now)
    reference_document = models.CharField(
        max_length=128,
        blank=True,
        help_text="PO, Invoice, Work Order, or Inspection Note.",
    )
    reason = models.CharField(
        max_length=255,
        blank=True,
        help_text="Business explanation (e.g. Spillage, Physical Count Variance, Transfer).",
    )
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="movements_created",
    )
    approved_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="movements_approved",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-movement_date", "-id")
        verbose_name = "Stock Movement"
        verbose_name_plural = "Stock Movements"

    def __str__(self):
        return f"{self.movement_number} [{self.movement_type} - {self.status}]"

    def clean(self):
        if self.movement_type == "ADJUSTMENT" and not (self.reason and self.reason.strip()):
            raise ValidationError({"reason": "Stock adjustments require a non-empty audit explanation."})
        if self.movement_type in ("ISSUE", "TRANSFER", "RETURN") and not self.source_warehouse:
            raise ValidationError(
                {"source_warehouse": f"Source warehouse is required for movement type {self.movement_type}."}
            )
        if self.movement_type in ("RECEIPT", "TRANSFER", "RETURN") and not self.dest_warehouse:
            raise ValidationError(
                {"dest_warehouse": f"Destination warehouse is required for movement type {self.movement_type}."}
            )
        if self.movement_type == "TRANSFER":
            if (
                self.source_warehouse == self.dest_warehouse
                and self.source_location == self.dest_location
                and self.source_location is not None
            ):
                raise ValidationError("Source and destination location cannot be identical in a transfer.")

    def save(self, *args, **kwargs):
        if not self.movement_number:
            import uuid
            prefix = {
                "RECEIPT": "REC",
                "ISSUE": "ISS",
                "TRANSFER": "TRF",
                "ADJUSTMENT": "ADJ",
                "RETURN": "RET",
            }.get(self.movement_type, "MOV")
            year = timezone.now().strftime("%Y")
            self.movement_number = f"{prefix}-{year}-{uuid.uuid4().hex[:6].upper()}"
        self.full_clean()
        return super().save(*args, **kwargs)


class StockMovementItem(models.Model):
    """
    Line item for a stock movement transaction.
    """

    movement = models.ForeignKey(
        StockMovement,
        on_delete=models.CASCADE,
        related_name="items",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="movement_items",
    )
    batch = models.ForeignKey(
        Batch,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="movement_items",
    )
    quantity = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        help_text="Quantity moved in product base UOM.",
    )
    unit_cost = models.DecimalField(
        max_digits=18,
        decimal_places=8,
        default=Decimal("0.00000000"),
        help_text="Valuation or purchase rate per unit.",
    )
    total_cost = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        verbose_name = "Stock Movement Item"
        verbose_name_plural = "Stock Movement Items"

    def __str__(self):
        return f"{self.movement.movement_number} - {self.product.code} ({self.quantity})"

    def clean(self):
        if self.quantity <= Decimal("0.0000"):
            raise ValidationError({"quantity": "Movement item quantity must be strictly positive."})
        if self.unit_cost < Decimal("0.00000000"):
            raise ValidationError({"unit_cost": "Unit cost cannot be negative."})
        val = self.quantity * self.unit_cost
        self.total_cost = val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class StockAlert(models.Model):
    """
    Active system alerts for out-of-stock, below minimum threshold, reorder triggers, or expiring batches.
    """

    ALERT_TYPES: ClassVar[tuple] = (
        ("OUT_OF_STOCK", "Out of Stock"),
        ("LOW_STOCK", "Below Minimum Stock"),
        ("REORDER_POINT", "Reorder Level Breached"),
        ("EXPIRING_SOON", "Near Expiry (Within 30 Days)"),
        ("EXPIRED", "Expired Batch"),
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="stock_alerts",
    )
    warehouse = models.ForeignKey(
        Warehouse,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="stock_alerts",
    )
    batch = models.ForeignKey(
        Batch,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="stock_alerts",
    )
    alert_type = models.CharField(
        max_length=20,
        choices=ALERT_TYPES,
        db_index=True,
    )
    current_quantity = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        default=Decimal("0.0000"),
    )
    threshold_quantity = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        default=Decimal("0.0000"),
    )
    is_resolved = models.BooleanField(default=False, db_index=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "Stock Alert"
        verbose_name_plural = "Stock Alerts"

    def __str__(self):
        wh_str = f" @ {self.warehouse.code}" if self.warehouse else ""
        return f"[{self.alert_type}] {self.product.code}{wh_str} (Qty: {self.current_quantity})"


class StockAuditLog(models.Model):
    """
    Immutable audit record of all stock and configuration modifications.
    """

    user = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="stock_audit_logs",
    )
    action = models.CharField(max_length=64, db_index=True)
    entity_type = models.CharField(max_length=64, db_index=True)
    entity_id = models.CharField(max_length=64)
    entity_name = models.CharField(max_length=255)
    changes = models.JSONField(default=dict)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ("-timestamp", "-id")
        verbose_name = "Stock Audit Log"
        verbose_name_plural = "Stock Audit Logs"

    def __str__(self):
        user_name = self.user.username if self.user else "System"
        return f"{self.timestamp.strftime('%Y-%m-%d %H:%M:%S')} - {user_name} - {self.action} on {self.entity_type} {self.entity_id}"
