"""
Sales & Commercial Order Booking Business Services for Kaveri Foods ERP.
Module 06: B2B Order Management, Pricing & GST Snapshots, Automated Credit Limit Checks,
Managerial Credit Overrides, Salesman Beats, and Performance Commission Calculations.
Strictly enforces Python Decimal arithmetic and ACID transactional boundaries.
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Sum, Q
from django.utils import timezone

from apps.masters.models import Customer, Product
from apps.sales.models import SalesCommission, SalesmanBeatSchedule, SalesOrder, SalesOrderItem

MONEY_PRECISION = Decimal("0.01")
QTY_PRECISION = Decimal("0.0001")


def generate_sales_order_number() -> str:
    """Generates sequential commercial sales order number (e.g. SO-2026-0412)."""
    year = timezone.now().strftime("%Y")
    count = SalesOrder.objects.filter(order_number__startswith=f"SO-{year}").count() + 1
    return f"SO-{year}-{count:04d}"


def calculate_customer_exposure(customer: Customer) -> tuple[Decimal, Decimal, Decimal]:
    """
    Computes customer exposure: (current_outstanding, pending_unbilled_orders, total_exposure).
    """
    # Sum of unpaid / partially paid tax invoices
    from apps.dispatch.models import TaxInvoice
    unpaid_invoices = TaxInvoice.objects.filter(
        customer=customer,
        payment_status__in=("UNPAID", "PARTIALLY_PAID")
    ).aggregate(total=Sum("total_invoice_amount"))["total"] or Decimal("0.00")

    # Sum of booked / approved orders that have not yet been invoiced
    pending_orders = SalesOrder.objects.filter(
        customer=customer,
        status__in=("BOOKED", "APPROVED", "ALLOCATED", "PARTIALLY_DISPATCHED")
    ).aggregate(total=Sum("total_amount"))["total"] or Decimal("0.00")

    total_exposure = unpaid_invoices + pending_orders
    return unpaid_invoices, pending_orders, total_exposure


@transaction.atomic
def create_sales_order(
    customer: Customer,
    salesman,
    items_data: list[dict[str, Any]],
    delivery_address: str = "",
    billing_address: str = "",
    payment_terms: str = "Credit 15 Days",
    expected_delivery_date=None,
    notes: str = "",
) -> SalesOrder:
    """
    Books a new commercial sales order:
    - Snapshots customer pricing and calculates line GST.
    - Evaluates customer credit exposure against assigned limit.
    - Transitions to BOOKED if credit check passes, or CREDIT_HOLD if exceeded.
    """
    if not customer.is_active:
        raise ValidationError(f"Customer '{customer.name}' is inactive and cannot place orders.")

    if not items_data:
        raise ValidationError("Sales order must contain at least one line item.")

    order_num = generate_sales_order_number()
    is_interstate = (customer.state_code != "33")

    subtotal = Decimal("0.00")
    total_tax = Decimal("0.00")
    processed_items = []

    for idx, item in enumerate(items_data, start=1):
        product = item["product"]
        if not product.is_active:
            raise ValidationError(f"Product '{product.name}' is inactive.")

        qty = Decimal(str(item["ordered_quantity"])).quantize(QTY_PRECISION, rounding=ROUND_HALF_UP)
        if qty <= Decimal("0.0000"):
            raise ValidationError(f"Line {idx}: Ordered quantity must be strictly greater than zero.")

        # Unit price resolution: explicit override or standard product cost
        unit_price = Decimal(str(item.get("unit_price") or product.standard_cost or Decimal("38.50"))).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        if unit_price < Decimal("0.00"):
            raise ValidationError(f"Line {idx}: Unit price cannot be negative.")

        boxes = int(item.get("boxes_count", 1))
        gst_rate = Decimal(str(item.get("gst_rate", "5.00")))

        line_taxable = (qty * unit_price).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP)

        if is_interstate:
            igst = (line_taxable * (gst_rate / Decimal("100.0"))).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP)
            cgst = Decimal("0.00")
            sgst = Decimal("0.00")
            line_tax = igst
        else:
            half_rate = gst_rate / Decimal("2.0")
            cgst = (line_taxable * (half_rate / Decimal("100.0"))).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP)
            sgst = (line_taxable * (half_rate / Decimal("100.0"))).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP)
            igst = Decimal("0.00")
            line_tax = cgst + sgst

        line_total = line_taxable + line_tax

        subtotal += line_taxable
        total_tax += line_tax

        processed_items.append({
            "product": product,
            "ordered_quantity": qty,
            "boxes_count": boxes,
            "unit_price": unit_price,
            "gst_rate": gst_rate,
            "cgst_amount": cgst,
            "sgst_amount": sgst,
            "igst_amount": igst,
            "line_total": line_total,
        })

    order_gross_total = subtotal + total_tax

    # Automated Credit Limit Evaluation
    outstanding, _, total_exposure = calculate_customer_exposure(customer)
    new_total_exposure = total_exposure + order_gross_total

    credit_limit = customer.credit_limit or Decimal("0.00")
    if credit_limit > Decimal("0.00") and new_total_exposure > credit_limit:
        credit_check_passed = False
        initial_status = "CREDIT_HOLD"
        hold_reason = (
            f"Credit limit breach: Total exposure ₹{new_total_exposure:,.2f} exceeds "
            f"authorized limit of ₹{credit_limit:,.2f}."
        )
    else:
        credit_check_passed = True
        initial_status = "BOOKED"
        hold_reason = ""

    sales_order = SalesOrder.objects.create(
        order_number=order_num,
        customer=customer,
        salesman=salesman,
        status=initial_status,
        order_date=timezone.now().date(),
        expected_delivery_date=expected_delivery_date,
        delivery_address=delivery_address or customer.shipping_address or customer.billing_address,
        billing_address=billing_address or customer.billing_address,
        payment_terms=payment_terms or customer.payment_terms,
        customer_credit_limit_snapshot=credit_limit,
        customer_outstanding_snapshot=outstanding,
        credit_check_passed=credit_check_passed,
        credit_hold_reason=hold_reason,
        subtotal_amount=subtotal,
        tax_amount=total_tax,
        total_amount=order_gross_total,
        notes=notes,
    )

    for p_item in processed_items:
        SalesOrderItem.objects.create(
            sales_order=sales_order,
            product=p_item["product"],
            ordered_quantity=p_item["ordered_quantity"],
            boxes_count=p_item["boxes_count"],
            unit_price=p_item["unit_price"],
            gst_rate=p_item["gst_rate"],
            cgst_amount=p_item["cgst_amount"],
            sgst_amount=p_item["sgst_amount"],
            igst_amount=p_item["igst_amount"],
            line_total=p_item["line_total"],
        )

    return sales_order


@transaction.atomic
def approve_sales_order(
    order: SalesOrder,
    user,
    override_credit: bool = False,
    override_notes: str = "",
) -> SalesOrder:
    """
    Authorizes a booked sales order for fulfillment staging.
    Enforces RBAC: only owner and admin_desk can approve orders or override credit holds.
    """
    order_locked = SalesOrder.objects.select_for_update().get(pk=order.pk)

    # RBAC verification
    user_groups = set(user.groups.values_list("name", flat=True)) if hasattr(user, "groups") else set()
    is_authorized = user.is_superuser or bool(user_groups.intersection({"owner", "admin_desk"}))
    if not is_authorized:
        raise PermissionDenied("Only Commercial Admin (admin_desk) or Owner can authorize sales orders.")

    if order_locked.status in ("APPROVED", "ALLOCATED", "DISPATCHED"):
        return order_locked

    if order_locked.status == "CREDIT_HOLD":
        if not override_credit:
            raise ValidationError(
                f"Cannot approve order '{order_locked.order_number}' on Credit Hold without authorized credit override."
            )
        order_locked.credit_override_notes = (
            override_notes or f"Credit hold overridden by {user.username} on {timezone.now().strftime('%Y-%m-%d %H:%M')}."
        )

    order_locked.status = "APPROVED"
    order_locked.approved_by = user
    order_locked.approved_at = timezone.now()
    order_locked.save()

    return order_locked


def create_salesman_beat(
    salesman,
    customer: Customer,
    beat_name: str,
    visit_day: str = "MONDAY",
    sequence_order: int = 1,
) -> SalesmanBeatSchedule:
    """Assigns or updates a customer in a salesman's weekly beat schedule."""
    schedule, _ = SalesmanBeatSchedule.objects.update_or_create(
        salesman=salesman,
        customer=customer,
        visit_day=visit_day,
        defaults={
            "beat_name": beat_name,
            "sequence_order": sequence_order,
            "is_active": True,
        },
    )
    return schedule


@transaction.atomic
def calculate_sales_commission(
    salesman,
    period_month,  # e.g. date(2026, 11, 1)
    target_amount: Decimal = Decimal("500000.00"),
    commission_rate_pct: Decimal = Decimal("1.50"),
    user=None,
) -> SalesCommission:
    """
    Computes monthly sales commission based on verified booked sales orders.
    Calculates: commission_earned = achieved_amount * (commission_rate_pct / 100).
    """
    from datetime import date
    if not isinstance(period_month, date):
        from datetime import datetime
        period_month = datetime.strptime(str(period_month), "%Y-%m-%d").date()

    period_start = period_month.replace(day=1)
    import calendar
    _, days = calendar.monthrange(period_start.year, period_start.month)
    period_end = period_start.replace(day=days)

    achieved = SalesOrder.objects.filter(
        salesman=salesman,
        order_date__gte=period_start,
        order_date__lte=period_end,
        status__in=("BOOKED", "APPROVED", "ALLOCATED", "PARTIALLY_DISPATCHED", "DISPATCHED")
    ).aggregate(total=Sum("subtotal_amount"))["total"] or Decimal("0.00")

    earned = (achieved * (commission_rate_pct / Decimal("100.0"))).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP)

    commission, _ = SalesCommission.objects.update_or_create(
        salesman=salesman,
        period_month=period_start,
        defaults={
            "target_amount": target_amount,
            "achieved_amount": achieved,
            "commission_rate_pct": commission_rate_pct,
            "commission_earned": earned,
            "status": "CALCULATED",
        },
    )
    return commission


@transaction.atomic
def approve_sales_commission(commission: SalesCommission, user) -> SalesCommission:
    """Approves calculated sales commission for payroll payout."""
    user_groups = set(user.groups.values_list("name", flat=True)) if hasattr(user, "groups") else set()
    if not (user.is_superuser or user_groups.intersection({"owner", "admin_desk"})):
        raise PermissionDenied("Only Commercial Admin or Owner can approve sales commissions.")

    comm_locked = SalesCommission.objects.select_for_update().get(pk=commission.pk)
    comm_locked.status = "APPROVED"
    comm_locked.approved_by = user
    comm_locked.approved_at = timezone.now()
    comm_locked.save(update_fields=["status", "approved_by", "approved_at"])
    return comm_locked
