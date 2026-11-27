"""
Sales & Commercial Order Booking Models for Kaveri Foods ERP.
Module 06: B2B Commercial Sales Orders, Line Items, Beat Schedules, and Sales Commissions.
Strictly enforces Python Decimal arithmetic, snapshots prices/taxes, and connects with canonical Masters.
"""

from decimal import Decimal
from typing import ClassVar

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.masters.models import Customer, Product

User = get_user_model()


class SalesOrder(models.Model):
    """
    Central commercial contract booking customer demand.
    Captures pricing snapshots, customer credit verification, and managerial approval.
    """

    STATUS_CHOICES: ClassVar[tuple] = (
        ("DRAFT", "Draft Order"),
        ("BOOKED", "Booked / Pending Approval"),
        ("CREDIT_HOLD", "Credit Hold"),
        ("APPROVED", "Approved / Ready for Staging"),
        ("ALLOCATED", "Stock Allocated"),
        ("PARTIALLY_DISPATCHED", "Partially Dispatched"),
        ("DISPATCHED", "Fully Dispatched"),
        ("CANCELLED", "Cancelled"),
    )

    order_number = models.CharField(
        max_length=32,
        unique=True,
        db_index=True,
        help_text="Unique sales order reference (e.g. SO-2026-0412).",
    )
    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name="sales_orders",
        help_text="Wholesale retailer or distributor placing the order.",
    )
    salesman = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="booked_orders",
        help_text="Field sales representative who secured the order.",
    )
    status = models.CharField(
        max_length=24,
        choices=STATUS_CHOICES,
        default="BOOKED",
        db_index=True,
    )
    order_date = models.DateField(
        default=timezone.now,
        db_index=True,
    )
    expected_delivery_date = models.DateField(
        null=True,
        blank=True,
    )
    delivery_address = models.TextField(
        blank=True,
        help_text="Consignee shipping address.",
    )
    billing_address = models.TextField(
        blank=True,
        help_text="Legal billing address.",
    )
    payment_terms = models.CharField(
        max_length=64,
        default="Credit 15 Days",
    )
    customer_credit_limit_snapshot = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Customer credit limit at the moment of order placement in INR.",
    )
    customer_outstanding_snapshot = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Customer accounts receivable outstanding at order placement in INR.",
    )
    credit_check_passed = models.BooleanField(
        default=True,
        help_text="True if order + outstanding <= credit_limit, False triggers CREDIT_HOLD.",
    )
    credit_hold_reason = models.TextField(
        blank=True,
        help_text="Automated reason or financial notes if placed on credit hold.",
    )
    subtotal_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Taxable goods value before GST in INR.",
    )
    tax_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Total calculated GST (CGST+SGST or IGST) in INR.",
    )
    total_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Final order gross total payable in INR.",
    )
    approved_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="approved_sales_orders",
        help_text="Commercial manager or owner who authorized the order.",
    )
    approved_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    credit_override_notes = models.TextField(
        blank=True,
        help_text="Auditable explanation when an authorized manager overrides a credit hold.",
    )
    notes = models.TextField(
        blank=True,
        help_text="Special dispatch, pallet, or delivery instructions.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-order_date", "-id")
        verbose_name = "Sales Order"
        verbose_name_plural = "Sales Orders"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(total_amount__gte=Decimal("0.00")),
                name="sales_order_total_non_negative",
            ),
        ]

    def __str__(self):
        return f"{self.order_number} - {self.customer.name} ({self.status})"

    def clean(self):
        self.order_number = self.order_number.strip().upper()
        if self.total_amount < Decimal("0.00"):
            raise ValidationError({"total_amount": "Total order amount cannot be negative."})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class SalesOrderItem(models.Model):
    """
    Individual SKU line item belonging to a Sales Order.
    Snapshots pricing, tax rates, and tracks allocation/dispatch quantities.
    """

    sales_order = models.ForeignKey(
        SalesOrder,
        on_delete=models.CASCADE,
        related_name="items",
        help_text="Parent sales order contract.",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="sales_order_items",
        help_text="Savory product SKU ordered.",
    )
    ordered_quantity = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        help_text="Ordered quantity in product base UOM (e.g. PKT or KG).",
    )
    allocated_quantity = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        default=Decimal("0.0000"),
        help_text="Quantity allocated from finished goods stock.",
    )
    dispatched_quantity = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        default=Decimal("0.0000"),
        help_text="Quantity actually gate-out and dispatched to customer.",
    )
    boxes_count = models.PositiveIntegerField(
        default=1,
        help_text="Number of master cartons or outer boxes.",
    )
    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Selling price per base unit in INR snapshot at booking.",
    )
    gst_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("5.00"),
        help_text="Statutory GST percentage (e.g. 5.00 or 12.00).",
    )
    cgst_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Calculated Central GST in INR.",
    )
    sgst_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Calculated State GST in INR.",
    )
    igst_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Calculated Integrated GST in INR (for interstate sales).",
    )
    line_total = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        help_text="Gross line total including GST in INR.",
    )

    class Meta:
        ordering = ("id",)
        verbose_name = "Sales Order Item"
        verbose_name_plural = "Sales Order Items"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(ordered_quantity__gt=Decimal("0.0000")),
                name="so_item_ordered_qty_positive",
            ),
        ]

    def __str__(self):
        return f"{self.sales_order.order_number} line: {self.product.code} x {self.ordered_quantity}"

    def clean(self):
        if self.ordered_quantity <= Decimal("0.0000"):
            raise ValidationError({"ordered_quantity": "Ordered quantity must be strictly greater than zero."})
        if self.unit_price < Decimal("0.00"):
            raise ValidationError({"unit_price": "Unit price cannot be negative."})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class SalesmanBeatSchedule(models.Model):
    """
    Route and territory scheduling for field salesmen.
    Maps customer accounts to specific weekday sales beats.
    """

    DAY_CHOICES: ClassVar[tuple] = (
        ("MONDAY", "Monday"),
        ("TUESDAY", "Tuesday"),
        ("WEDNESDAY", "Wednesday"),
        ("THURSDAY", "Thursday"),
        ("FRIDAY", "Friday"),
        ("SATURDAY", "Saturday"),
    )

    salesman = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="beat_schedules",
        help_text="Field sales representative assigned to the route.",
    )
    beat_name = models.CharField(
        max_length=64,
        db_index=True,
        help_text="Territory beat identifier (e.g. Madurai Central Beat, Trichy Road Wholesale).",
    )
    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name="scheduled_beats",
        help_text="Retail outlet or distributor to be visited.",
    )
    visit_day = models.CharField(
        max_length=16,
        choices=DAY_CHOICES,
        default="MONDAY",
    )
    sequence_order = models.PositiveSmallIntegerField(
        default=1,
        help_text="Order in which salesman visits customer on the day.",
    )
    is_active = models.BooleanField(
        default=True,
        db_index=True,
    )

    class Meta:
        ordering = ("salesman", "visit_day", "sequence_order")
        verbose_name = "Salesman Beat Schedule"
        verbose_name_plural = "Salesman Beat Schedules"
        constraints = [
            models.UniqueConstraint(
                fields=["salesman", "customer", "visit_day"],
                name="unique_salesman_customer_beat_day",
            ),
        ]

    def __str__(self):
        return f"{self.beat_name}: {self.customer.name} ({self.visit_day} #{self.sequence_order})"


class SalesCommission(models.Model):
    """
    Monthly commercial performance targets and earned incentive sheet for sales representatives.
    Strictly isolated and calculated based on authorized sales order revenue.
    """

    STATUS_CHOICES: ClassVar[tuple] = (
        ("CALCULATED", "Calculated / Draft"),
        ("APPROVED", "Approved for Payout"),
        ("DISBURSED", "Disbursed / Paid"),
    )

    salesman = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="sales_commissions",
        help_text="Sales representative receiving the commission.",
    )
    period_month = models.DateField(
        help_text="First day of billing month (e.g. 2026-11-01).",
        db_index=True,
    )
    target_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Assigned monthly booking target in INR.",
    )
    achieved_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Actual verified booked sales order value in INR.",
    )
    commission_rate_pct = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("1.50"),
        help_text="Standard incentive percentage (e.g. 1.50%).",
    )
    commission_earned = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Computed commission incentive in INR.",
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="CALCULATED",
        db_index=True,
    )
    approved_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="approved_commissions",
    )
    approved_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-period_month", "salesman")
        verbose_name = "Sales Commission Record"
        verbose_name_plural = "Sales Commission Records"
        constraints = [
            models.UniqueConstraint(
                fields=["salesman", "period_month"],
                name="unique_salesman_monthly_commission",
            ),
        ]

    def __str__(self):
        return f"{self.salesman.username} - {self.period_month.strftime('%b %Y')}: ₹{self.commission_earned} ({self.status})"
