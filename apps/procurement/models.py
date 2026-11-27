"""
Procurement & Vendor Management Models for Kaveri Foods Order-to-Audit ERP.
Includes:
- Purchase Orders (PO) & Multi-line PO Items
- Goods Receipt Notes (GRN) & Inward Receiving Items
- Vendor Commercial Invoices / Supplier Bills for 3-Way Matching
- Strict Decimal arithmetic & audit tracking
"""

from decimal import Decimal
from typing import ClassVar

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.inventory.models import Batch, StorageLocation, Warehouse
from apps.masters.models import GSTTaxConfiguration, Product, Supplier, Unit

User = get_user_model()


class PurchaseOrder(models.Model):
    """
    Formal commercial agreement to purchase raw materials, packaging, or services.
    """

    STATUS_CHOICES: ClassVar[tuple] = (
        ("DRAFT", "Draft"),
        ("SUBMITTED", "Submitted for Approval"),
        ("APPROVED", "Approved"),
        ("PARTIAL_RECEIVED", "Partially Received"),
        ("COMPLETED", "Completed / Fulfilled"),
        ("CANCELLED", "Cancelled"),
    )

    po_number = models.CharField(
        max_length=32,
        unique=True,
        db_index=True,
        help_text="Unique PO reference (e.g. PO-2026-0001).",
    )
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name="purchase_orders",
        help_text="Vendor supplying the materials.",
    )
    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="procurement_orders",
        help_text="Receiving factory warehouse.",
    )
    order_date = models.DateField(default=timezone.now)
    expected_delivery_date = models.DateField(help_text="Target fulfillment date.")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="DRAFT",
        db_index=True,
    )
    subtotal = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Sum of line items excluding tax.",
    )
    tax_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Total calculated GST tax.",
    )
    total_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Gross payable amount including tax.",
    )
    payment_terms = models.CharField(max_length=64, blank=True, default="Net 30")
    shipping_address = models.TextField(blank=True)
    notes = models.TextField(blank=True)

    created_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pos_created",
    )
    approved_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pos_approved",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-order_date", "-id")
        verbose_name = "Purchase Order"
        verbose_name_plural = "Purchase Orders"

    def __str__(self):
        return f"{self.po_number} - {self.supplier.name} [{self.status}]"

    def clean(self):
        if self.expected_delivery_date and self.order_date and self.expected_delivery_date < self.order_date:
            raise ValidationError(
                {"expected_delivery_date": "Expected delivery date cannot precede order date."}
            )
        if self.subtotal < Decimal("0.00") or self.tax_amount < Decimal("0.00") or self.total_amount < Decimal("0.00"):
            raise ValidationError("Financial totals cannot be negative.")

    def recalculate_totals(self):
        """Recalculates subtotal, tax_amount, and total_amount from related items."""
        lines = list(self.items.all())
        sub = sum((item.line_subtotal for item in lines), Decimal("0.00"))
        tax = sum((item.tax_amount for item in lines), Decimal("0.00"))
        tot = sum((item.line_total for item in lines), Decimal("0.00"))
        self.subtotal = sub.quantize(Decimal("0.01"))
        self.tax_amount = tax.quantize(Decimal("0.01"))
        self.total_amount = tot.quantize(Decimal("0.01"))
        self.save(update_fields=["subtotal", "tax_amount", "total_amount", "updated_at"])


class POItem(models.Model):
    """
    Individual SKU line ordered under a Purchase Order.
    """

    po = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name="items",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="po_lines",
    )
    quantity_ordered = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        help_text="Ordered quantity in base UOM.",
    )
    quantity_received = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=Decimal("0.000"),
        help_text="Cumulative accepted quantity received across all GRNs.",
    )
    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        help_text="Agreed purchasing price per unit (excluding tax).",
    )
    uom = models.ForeignKey(
        Unit,
        on_delete=models.PROTECT,
        help_text="Unit of measurement.",
    )
    gst_rate = models.ForeignKey(
        GSTTaxConfiguration,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        help_text="Tax configuration rule.",
    )
    line_subtotal = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    tax_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    line_total = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    is_closed = models.BooleanField(
        default=False,
        help_text="Manually short-closed or fully delivered.",
    )

    class Meta:
        verbose_name = "Purchase Order Item"
        verbose_name_plural = "Purchase Order Items"
        unique_together = ("po", "product")

    def __str__(self):
        return f"{self.po.po_number} - {self.product.code} (Ord: {self.quantity_ordered}, Rec: {self.quantity_received})"

    def clean(self):
        if self.quantity_ordered <= Decimal("0.000"):
            raise ValidationError({"quantity_ordered": "Ordered quantity must be strictly positive."})
        if self.unit_price < Decimal("0.0000"):
            raise ValidationError({"unit_price": "Unit price cannot be negative."})

        # Calculate line financials
        sub = self.quantity_ordered * self.unit_price
        self.line_subtotal = sub.quantize(Decimal("0.01"))

        pct = Decimal("0.00")
        if self.gst_rate:
            pct = self.gst_rate.gst_rate
        elif self.product and self.product.gst_percentage:
            pct = self.product.gst_percentage

        tax = self.line_subtotal * (pct / Decimal("100.00"))
        self.tax_amount = tax.quantize(Decimal("0.01"))
        self.line_total = self.line_subtotal + self.tax_amount

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def remaining_quantity(self) -> Decimal:
        rem = self.quantity_ordered - self.quantity_received
        return rem if rem > Decimal("0.000") else Decimal("0.000")


class GoodsReceiptNote(models.Model):
    """
    Physical arrival of goods at the factory gate / receiving dock.
    Commercial document capturing vendor challan, vehicle, and QC status.
    """

    STATUS_CHOICES: ClassVar[tuple] = (
        ("PENDING_QC", "Pending QC Inspection"),
        ("QC_IN_PROGRESS", "QC In Testing"),
        ("QC_CLEARED", "Fully Cleared & Accepted"),
        ("QC_REJECTED", "Rejected by QC"),
        ("PARTIALLY_ACCEPTED", "Partially Accepted & Partially Rejected"),
    )

    grn_number = models.CharField(
        max_length=32,
        unique=True,
        db_index=True,
        help_text="Unique GRN number (e.g. GRN-2026-0001).",
    )
    po = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.PROTECT,
        related_name="receipts",
    )
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name="grns",
    )
    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="grns",
    )
    vendor_challan_number = models.CharField(
        max_length=64,
        db_index=True,
        help_text="Vendor delivery challan / invoice reference.",
    )
    vendor_challan_date = models.DateField(default=timezone.now)
    vehicle_number = models.CharField(max_length=32, blank=True)
    transporter_name = models.CharField(max_length=128, blank=True)
    received_date = models.DateTimeField(default=timezone.now)
    overall_status = models.CharField(
        max_length=24,
        choices=STATUS_CHOICES,
        default="PENDING_QC",
        db_index=True,
    )
    remarks = models.TextField(blank=True)
    received_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="grns_received",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-received_date", "-id")
        verbose_name = "Goods Receipt Note"
        verbose_name_plural = "Goods Receipt Notes"
        unique_together = ("supplier", "vendor_challan_number")

    def __str__(self):
        return f"{self.grn_number} - {self.supplier.name} (Challan: {self.vendor_challan_number})"

    def clean(self):
        self.vendor_challan_number = self.vendor_challan_number.strip().upper()
        if self.po.supplier_id != self.supplier_id:
            raise ValidationError("GRN supplier must match Purchase Order supplier.")


class GRNItem(models.Model):
    """
    Individual SKU line received under a Goods Receipt Note.
    Tracks received vs accepted vs rejected quantities and linked batch in quarantine.
    """

    QC_STATUS_CHOICES: ClassVar[tuple] = (
        ("PENDING", "Pending Inspection"),
        ("IN_TESTING", "Testing In Progress"),
        ("PASSED", "Passed / Accepted"),
        ("FAILED", "Failed / Rejected"),
        ("CONDITIONAL", "Conditional Pass"),
    )

    grn = models.ForeignKey(
        GoodsReceiptNote,
        on_delete=models.CASCADE,
        related_name="items",
    )
    po_item = models.ForeignKey(
        POItem,
        on_delete=models.PROTECT,
        related_name="grn_items",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
    )
    batch = models.ForeignKey(
        Batch,
        on_delete=models.PROTECT,
        related_name="grn_lines",
        help_text="Product batch created for inward tracking.",
    )
    challan_qty = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        help_text="Quantity stated on vendor delivery challan.",
    )
    received_qty = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        help_text="Actual physical quantity counted at receiving bay.",
    )
    accepted_qty = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=Decimal("0.000"),
        help_text="Quantity cleared by QC lab for operational use.",
    )
    rejected_qty = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=Decimal("0.000"),
        help_text="Quantity rejected by QC lab.",
    )
    quarantine_location = models.ForeignKey(
        StorageLocation,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="quarantine_grn_items",
        help_text="Initial holding bay during QC quarantine.",
    )
    accepted_location = models.ForeignKey(
        StorageLocation,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="accepted_grn_items",
        help_text="Destination storage rack upon QC approval.",
    )
    qc_status = models.CharField(
        max_length=20,
        choices=QC_STATUS_CHOICES,
        default="PENDING",
        db_index=True,
    )

    class Meta:
        verbose_name = "GRN Item Line"
        verbose_name_plural = "GRN Item Lines"
        unique_together = ("grn", "po_item")

    def __str__(self):
        return f"{self.grn.grn_number} - {self.product.code} (Rec: {self.received_qty}, Acc: {self.accepted_qty})"

    def clean(self):
        if self.received_qty <= Decimal("0.000"):
            raise ValidationError({"received_qty": "Received quantity must be strictly positive."})
        if self.accepted_qty < Decimal("0.000"):
            raise ValidationError({"accepted_qty": "Accepted quantity cannot be negative."})
        if self.rejected_qty < Decimal("0.000"):
            raise ValidationError({"rejected_qty": "Rejected quantity cannot be negative."})
        if (self.accepted_qty + self.rejected_qty) > self.received_qty:
            raise ValidationError("Sum of accepted and rejected quantities cannot exceed total received quantity.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class SupplierBill(models.Model):
    """
    Vendor Commercial Tax Invoice for Three-Way Matching against PO and GRN.
    """

    MATCH_STATUS_CHOICES: ClassVar[tuple] = (
        ("UNCHECKED", "Unchecked"),
        ("MATCHED", "Three-Way Matched"),
        ("VARIANCE_FLAGGED", "Variance Flagged (Hold)"),
        ("APPROVED", "Approved for Payment"),
        ("REJECTED", "Rejected"),
    )

    bill_number = models.CharField(
        max_length=64,
        db_index=True,
        help_text="Vendor Tax Invoice Number.",
    )
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name="bills",
    )
    po = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.PROTECT,
        related_name="bills",
    )
    grn = models.ForeignKey(
        GoodsReceiptNote,
        on_delete=models.PROTECT,
        related_name="bills",
    )
    bill_date = models.DateField()
    due_date = models.DateField()
    billed_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        help_text="Taxable amount excluding tax.",
    )
    tax_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        help_text="GST tax amount billed.",
    )
    total_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Gross invoice amount.",
    )
    match_status = models.CharField(
        max_length=24,
        choices=MATCH_STATUS_CHOICES,
        default="UNCHECKED",
        db_index=True,
    )
    variance_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Monetary variance between bill and accepted GRN valuation.",
    )
    verified_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="bills_verified",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-bill_date", "-id")
        verbose_name = "Supplier Commercial Bill"
        verbose_name_plural = "Supplier Commercial Bills"
        unique_together = ("supplier", "bill_number")

    def __str__(self):
        return f"Bill {self.bill_number} - {self.supplier.name} [{self.match_status}]"

    def clean(self):
        self.bill_number = self.bill_number.strip().upper()
        if self.billed_amount < Decimal("0.00") or self.tax_amount < Decimal("0.00"):
            raise ValidationError("Billed amounts cannot be negative.")
        self.total_amount = (self.billed_amount + self.tax_amount).quantize(Decimal("0.01"))
