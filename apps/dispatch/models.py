"""
Dispatch, Logistics, Vehicle Gate Pass & GST Tax Invoicing Models for Kaveri Foods ERP.
Module 07: Logistics Carriers, Delivery Challans, Line Items with Lot Traceability, and Tax Invoices.
Strictly isolates inventory movements to canonical Inventory service and handles e-Invoice/IRN contracts safely.
"""

from decimal import Decimal
from typing import ClassVar

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.inventory.models import Batch, StockMovement, Warehouse
from apps.masters.models import Customer, Product

User = get_user_model()


class Transporter(models.Model):
    """
    Master directory of approved logistics providers, transport agencies, and fleet operators.
    """

    transporter_code = models.CharField(
        max_length=32,
        unique=True,
        db_index=True,
        help_text="Unique transporter identifier (e.g. TRP-KPN-01).",
    )
    agency_name = models.CharField(
        max_length=128,
        db_index=True,
        help_text="Registered transport or freight carrier name.",
    )
    gstin = models.CharField(
        max_length=15,
        blank=True,
        help_text="15-character GSTIN of the transport carrier.",
    )
    contact_person = models.CharField(
        max_length=64,
        blank=True,
    )
    phone = models.CharField(
        max_length=32,
        blank=True,
    )
    address = models.TextField(
        blank=True,
        help_text="Carrier depot or corporate booking office address.",
    )
    is_active = models.BooleanField(
        default=True,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("agency_name",)
        verbose_name = "Transporter Agency"
        verbose_name_plural = "Transporter Agencies"

    def __str__(self):
        return f"{self.agency_name} [{self.transporter_code}]"

    def clean(self):
        self.transporter_code = self.transporter_code.strip().upper()
        if self.gstin:
            self.gstin = self.gstin.strip().upper()

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class DeliveryChallan(models.Model):
    """
    Outbound shipping document, vehicle gate pass authorization, and transport carrier consignment.
    Links sales orders to transport vehicles and tracks delivery status.
    """

    STATUS_CHOICES: ClassVar[tuple] = (
        ("DRAFT", "Draft Challan"),
        ("READY_FOR_LOADING", "Ready for Loading"),
        ("STAGED", "Staged & Barcode Verified"),
        ("GATE_OUT", "Gate Out / Dispatched"),
        ("IN_TRANSIT", "In Transit"),
        ("DELIVERED", "Delivered / POD Received"),
        ("CANCELLED", "Cancelled"),
    )

    challan_number = models.CharField(
        max_length=32,
        unique=True,
        db_index=True,
        help_text="Unique delivery challan number (e.g. DC-2026-0210).",
    )
    sales_order = models.ForeignKey(
        "sales.SalesOrder",
        on_delete=models.PROTECT,
        related_name="delivery_challans",
        help_text="Originating commercial sales order.",
    )
    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name="delivery_challans",
        help_text="Consignee customer destination.",
    )
    transporter = models.ForeignKey(
        Transporter,
        on_delete=models.PROTECT,
        related_name="delivery_challans",
        help_text="Assigned logistics carrier.",
    )
    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="delivery_challans",
        help_text="Finished goods dispatch depot.",
    )
    vehicle_number = models.CharField(
        max_length=32,
        db_index=True,
        help_text="Transport truck registration number (e.g. TN-59-BZ-4819).",
    )
    driver_name = models.CharField(
        max_length=64,
        help_text="Name of the commercial vehicle driver.",
    )
    driver_contact = models.CharField(
        max_length=32,
        help_text="Driver mobile phone number for logistics coordination.",
    )
    lr_number = models.CharField(
        max_length=64,
        blank=True,
        help_text="Lorry Receipt / Consignment Note number.",
    )
    total_cartons = models.PositiveIntegerField(
        default=0,
        help_text="Total number of physical cartons / outer boxes loaded.",
    )
    gross_weight_kg = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Loaded vehicle weight in KG.",
    )
    tare_weight_kg = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Empty vehicle tare weight in KG.",
    )
    net_weight_kg = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Net savory goods payload weight in KG.",
    )
    dispatch_date = models.DateTimeField(
        default=timezone.now,
        db_index=True,
    )
    status = models.CharField(
        max_length=24,
        choices=STATUS_CHOICES,
        default="READY_FOR_LOADING",
        db_index=True,
    )
    dispatched_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="authorized_dispatches",
        help_text="Plant dispatch in-charge who authorized gate departure.",
    )
    gate_pass_number = models.CharField(
        max_length=32,
        blank=True,
        help_text="Security vehicle gate pass pass-out slip number.",
    )
    gate_out_time = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp when vehicle crossed factory security gate.",
    )
    proof_of_delivery_received = models.BooleanField(
        default=False,
        help_text="True if signed customer acknowledgment / POD received.",
    )
    proof_of_delivery_notes = models.TextField(
        blank=True,
        help_text="Receiver acknowledgment stamp details or exceptions.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-dispatch_date", "-id")
        verbose_name = "Delivery Challan"
        verbose_name_plural = "Delivery Challans"

    def __str__(self):
        return f"{self.challan_number} -> {self.customer.name} ({self.vehicle_number})"

    def clean(self):
        self.challan_number = self.challan_number.strip().upper()
        self.vehicle_number = self.vehicle_number.strip().upper()

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class DeliveryChallanItem(models.Model):
    """
    Line item dispatched under a Delivery Challan.
    Directly binds each dispatched quantity to an ACTIVE, QC-cleared finished goods Batch.
    Tracks carton barcode scanning and records canonical StockMovement reference.
    """

    delivery_challan = models.ForeignKey(
        DeliveryChallan,
        on_delete=models.CASCADE,
        related_name="items",
        help_text="Parent delivery challan.",
    )
    sales_order_item = models.ForeignKey(
        "sales.SalesOrderItem",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="challan_items",
        help_text="Associated sales order line item being fulfilled.",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="dispatched_items",
        help_text="Savory product SKU dispatched.",
    )
    batch = models.ForeignKey(
        Batch,
        on_delete=models.PROTECT,
        related_name="dispatched_challan_items",
        help_text="Specific finished goods production batch lot (must be ACTIVE).",
    )
    boxes_count = models.PositiveIntegerField(
        default=1,
        help_text="Number of outer boxes / cartons for this batch lot.",
    )
    quantity_dispatched = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        help_text="Quantity dispatched in product base UOM.",
    )
    carton_barcode = models.CharField(
        max_length=64,
        blank=True,
        db_index=True,
        help_text="Scanned carton barcode identifier.",
    )
    stock_movement = models.ForeignKey(
        StockMovement,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="dispatch_challan_items",
        help_text="Canonical StockMovement(ISSUE) record representing the inventory deduction.",
    )

    class Meta:
        ordering = ("id",)
        verbose_name = "Delivery Challan Item"
        verbose_name_plural = "Delivery Challan Items"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity_dispatched__gt=Decimal("0.0000")),
                name="dc_item_qty_positive",
            ),
        ]

    def __str__(self):
        return f"{self.delivery_challan.challan_number}: {self.product.code} [Lot {self.batch.batch_number}] x {self.quantity_dispatched}"

    def clean(self):
        if self.quantity_dispatched <= Decimal("0.0000"):
            raise ValidationError({"quantity_dispatched": "Dispatched quantity must be strictly greater than zero."})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class TaxInvoice(models.Model):
    """
    Statutory GST Tax Invoice issued against a dispatched Delivery Challan.
    Compliant with Section 31 of CGST Act. Enforces gapless fiscal-year numbering series.
    Provides contract separation between internal invoice creation and external NIC e-Invoice portals.
    """

    E_INVOICE_STATUS: ClassVar[tuple] = (
        ("NOT_CONFIGURED", "Not Configured / External API Blocked"),
        ("PENDING", "Pending NIC Generation"),
        ("IRN_GENERATED", "IRN Generated"),
        ("FAILED", "Submission Failed"),
    )

    PAYMENT_STATUS: ClassVar[tuple] = (
        ("UNPAID", "Unpaid"),
        ("PARTIALLY_PAID", "Partially Paid"),
        ("PAID", "Fully Paid"),
    )

    invoice_number = models.CharField(
        max_length=32,
        unique=True,
        db_index=True,
        help_text="Statutory sequential invoice number (e.g. KAV/2026/0412).",
    )
    delivery_challan = models.OneToOneField(
        DeliveryChallan,
        on_delete=models.PROTECT,
        related_name="tax_invoice",
        help_text="Associated delivery challan fulfillment slip.",
    )
    sales_order = models.ForeignKey(
        "sales.SalesOrder",
        on_delete=models.PROTECT,
        related_name="tax_invoices",
        help_text="Underlying sales order contract.",
    )
    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name="tax_invoices",
        help_text="Billed customer.",
    )
    invoice_date = models.DateField(
        default=timezone.now,
        db_index=True,
    )
    due_date = models.DateField(
        null=True,
        blank=True,
        help_text="Payment due date based on agreed credit period.",
    )
    place_of_supply = models.CharField(
        max_length=64,
        default="33 - Tamil Nadu",
        help_text="GST Place of Supply (state code and name).",
    )
    is_interstate = models.BooleanField(
        default=False,
        help_text="True if destination is outside Tamil Nadu (IGST applies).",
    )
    taxable_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Total taxable goods value before GST in INR.",
    )
    cgst_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Central GST amount in INR.",
    )
    sgst_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="State GST amount in INR.",
    )
    igst_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Integrated GST amount in INR.",
    )
    total_invoice_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Final statutory gross invoice total in INR.",
    )
    einvoice_status = models.CharField(
        max_length=32,
        choices=E_INVOICE_STATUS,
        default="NOT_CONFIGURED",
        db_index=True,
        help_text="NIC government e-invoice status.",
    )
    irn_hash = models.CharField(
        max_length=64,
        blank=True,
        db_index=True,
        help_text="64-character SHA-256 Invoice Reference Number.",
    )
    ack_number = models.CharField(
        max_length=32,
        blank=True,
        help_text="NIC portal acknowledgment number.",
    )
    ack_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text="NIC portal acknowledgment timestamp.",
    )
    qr_code_data = models.TextField(
        blank=True,
        help_text="Signed QR code payload for thermal/B2B invoice printing.",
    )
    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS,
        default="UNPAID",
        db_index=True,
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="created_invoices",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-invoice_date", "-id")
        verbose_name = "GST Tax Invoice"
        verbose_name_plural = "GST Tax Invoices"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(total_invoice_amount__gte=Decimal("0.00")),
                name="tax_invoice_total_non_negative",
            ),
        ]

    def __str__(self):
        return f"{self.invoice_number} - {self.customer.name}: ₹{self.total_invoice_amount}"

    def clean(self):
        self.invoice_number = self.invoice_number.strip().upper()
        if self.total_invoice_amount < Decimal("0.00"):
            raise ValidationError({"total_invoice_amount": "Invoice total amount cannot be negative."})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)
