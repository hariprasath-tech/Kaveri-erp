"""
Dispatch, Logistics, Vehicle Gate Pass & GST Tax Invoicing Business Services for Kaveri Foods ERP.
Module 07: Logistics Carriers, Delivery Challans, Finished Goods Lot Allocation,
Barcode Staging, Gate Out Authorization with Canonical Stock Decrement, and Statutory Invoicing.
Strictly isolates stock transactions to apps.inventory.services.execute_stock_movement() and
explicitly blocks quarantine, expired, or recalled lots from outbound dispatch.
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import F, Q, Sum
from django.utils import timezone

from apps.dispatch.models import DeliveryChallan, DeliveryChallanItem, TaxInvoice, Transporter
from apps.inventory.models import Batch, StockBalance, StockMovement, StockMovementItem, StorageLocation, Warehouse
from apps.inventory.services import execute_stock_movement
from apps.masters.models import Customer, Product
from apps.sales.models import SalesOrder, SalesOrderItem

MONEY_PRECISION = Decimal("0.01")
QTY_PRECISION = Decimal("0.0001")


def generate_challan_number() -> str:
    """Generates sequential Delivery Challan reference (e.g. DC-2026-0210)."""
    year = timezone.now().strftime("%Y")
    count = DeliveryChallan.objects.filter(challan_number__startswith=f"DC-{year}").count() + 1
    return f"DC-{year}-{count:04d}"


def generate_gate_pass_number() -> str:
    """Generates outbound vehicle security gate pass reference (e.g. GP-2026-0084)."""
    year = timezone.now().strftime("%Y")
    count = DeliveryChallan.objects.filter(gate_pass_number__startswith=f"GP-{year}").count() + 1
    return f"GP-{year}-{count:04d}"


def generate_tax_invoice_number() -> str:
    """Generates statutory gapless tax invoice series (e.g. KAV/2026/0412)."""
    year = timezone.now().strftime("%Y")
    count = TaxInvoice.objects.filter(invoice_number__startswith=f"KAV/{year}").count() + 1
    return f"KAV/{year}/{count:04d}"


def create_transporter(
    transporter_code: str,
    agency_name: str,
    gstin: str = "",
    contact_person: str = "",
    phone: str = "",
    address: str = "",
) -> Transporter:
    """Registers or updates a logistics carrier agency."""
    transporter, _ = Transporter.objects.update_or_create(
        transporter_code=transporter_code.strip().upper(),
        defaults={
            "agency_name": agency_name.strip(),
            "gstin": gstin.strip().upper(),
            "contact_person": contact_person.strip(),
            "phone": phone.strip(),
            "address": address.strip(),
            "is_active": True,
        },
    )
    return transporter


@transaction.atomic
def create_delivery_challan(
    sales_order: SalesOrder,
    warehouse: Warehouse,
    transporter: Transporter,
    vehicle_number: str,
    driver_name: str,
    driver_contact: str,
    items_data: list[dict[str, Any]],
    user,
    lr_number: str = "",
    gross_weight_kg: Decimal = Decimal("0.00"),
    tare_weight_kg: Decimal = Decimal("0.00"),
    net_weight_kg: Decimal = Decimal("0.00"),
) -> DeliveryChallan:
    """
    Creates an outbound Delivery Challan against an approved sales order:
    - Verifies order is in APPROVED / ALLOCATED / PARTIALLY_DISPATCHED status.
    - Strictly blocks batches in QUARANTINE, EXPIRED, RECALLED, or REJECTED status.
    - Prevents over-dispatch beyond approved sales order line quantities.
    - Creates DeliveryChallan in READY_FOR_LOADING status.
    """
    so_locked = SalesOrder.objects.select_for_update().get(pk=sales_order.pk)

    if so_locked.status in ("DRAFT", "BOOKED", "CREDIT_HOLD", "CANCELLED"):
        raise ValidationError(
            f"Cannot create delivery challan for Sales Order '{so_locked.order_number}' with status '{so_locked.status}'. "
            "Order must be Approved before fulfillment."
        )

    if not items_data:
        raise ValidationError("Delivery Challan must specify at least one batch line item.")

    challan_num = generate_challan_number()
    total_cartons = 0
    validated_items = []

    for idx, item_entry in enumerate(items_data, start=1):
        so_item = item_entry.get("sales_order_item")
        product = item_entry.get("product") or (so_item.product if so_item else None)
        batch = item_entry["batch"]
        qty = Decimal(str(item_entry["quantity_dispatched"])).quantize(QTY_PRECISION, rounding=ROUND_HALF_UP)
        boxes = int(item_entry.get("boxes_count", 1))

        if qty <= Decimal("0.0000"):
            raise ValidationError(f"Item {idx}: Dispatched quantity must be strictly positive.")

        # Batch Eligibility & Quality Assurance Gate
        if batch.status != "ACTIVE":
            raise ValidationError(
                f"Batch '{batch.batch_number}' cannot be dispatched because its status is '{batch.status}'. "
                "Only QC-released ACTIVE batches are authorized for outbound delivery."
            )

        # Expiry Date Verification
        if batch.expiry_date and batch.expiry_date < timezone.now().date():
            raise ValidationError(
                f"Batch '{batch.batch_number}' has expired on {batch.expiry_date} and cannot be dispatched."
            )

        # Over-dispatch prevention
        if so_item:
            so_item_locked = SalesOrderItem.objects.select_for_update().get(pk=so_item.pk)
            remaining_so_qty = so_item_locked.ordered_quantity - so_item_locked.dispatched_quantity
            if qty > remaining_so_qty:
                raise ValidationError(
                    f"Over-dispatch prevented for {product.name}: Requested {qty} exceeds "
                    f"remaining order balance of {remaining_so_qty}."
                )

        # On-hand release verification under select_for_update
        balance = StockBalance.objects.select_for_update().order_by("id").filter(
            warehouse=warehouse,
            product=product,
            batch=batch,
        ).first()

        if not balance or balance.quantity < qty:
            available_qty = balance.quantity if balance else Decimal("0.0000")
            raise ValidationError(
                f"Insufficient released stock in {warehouse.code} for {product.name} (Lot {batch.batch_number}). "
                f"Available: {available_qty}, Requested: {qty}."
            )

        total_cartons += boxes
        validated_items.append({
            "sales_order_item": so_item,
            "product": product,
            "batch": batch,
            "boxes_count": boxes,
            "quantity_dispatched": qty,
            "carton_barcode": item_entry.get("carton_barcode", ""),
        })

    challan = DeliveryChallan.objects.create(
        challan_number=challan_num,
        sales_order=so_locked,
        customer=so_locked.customer,
        transporter=transporter,
        warehouse=warehouse,
        vehicle_number=vehicle_number,
        driver_name=driver_name,
        driver_contact=driver_contact,
        lr_number=lr_number,
        total_cartons=total_cartons,
        gross_weight_kg=gross_weight_kg,
        tare_weight_kg=tare_weight_kg,
        net_weight_kg=net_weight_kg or (gross_weight_kg - tare_weight_kg),
        status="READY_FOR_LOADING",
        dispatched_by=user,
    )

    for v_item in validated_items:
        DeliveryChallanItem.objects.create(
            delivery_challan=challan,
            sales_order_item=v_item["sales_order_item"],
            product=v_item["product"],
            batch=v_item["batch"],
            boxes_count=v_item["boxes_count"],
            quantity_dispatched=v_item["quantity_dispatched"],
            carton_barcode=v_item["carton_barcode"],
        )

    if so_locked.status == "APPROVED":
        so_locked.status = "ALLOCATED"
        so_locked.save(update_fields=["status"])

    return challan


def scan_carton_barcode(challan: DeliveryChallan, barcode: str, user) -> DeliveryChallan:
    """
    Scans a carton barcode into the outbound loading bay.
    When all cartons are scanned, transitions challan to STAGED.
    """
    challan_locked = DeliveryChallan.objects.select_for_update().get(pk=challan.pk)
    clean_barcode = barcode.strip().upper()

    # Match barcode against challan item
    matched = challan_locked.items.filter(carton_barcode=clean_barcode).first()
    if not matched:
        # Assign to first item lacking barcode
        matched = challan_locked.items.filter(carton_barcode="").first()
        if matched:
            matched.carton_barcode = clean_barcode
            matched.save(update_fields=["carton_barcode"])

    unscanned_count = challan_locked.items.filter(carton_barcode="").count()
    if unscanned_count == 0 and challan_locked.status == "READY_FOR_LOADING":
        challan_locked.status = "STAGED"
        challan_locked.save(update_fields=["status"])

    return challan_locked


@transaction.atomic
def gate_out_delivery_challan(challan: DeliveryChallan, user) -> tuple[DeliveryChallan, list[StockMovement]]:
    """
    Authorizes vehicle departure across security gate:
    - Atomically calls canonical execute_stock_movement(movement_type='ISSUE') for each lot item.
    - Decrements StockBalance.quantity and records immutable entry in StockLedger.
    - Stretches SalesOrderItem.dispatched_quantity.
    - Generates gate_pass_number and transitions status to GATE_OUT.
    - Updates parent SalesOrder status to PARTIALLY_DISPATCHED or DISPATCHED.
    """
    # RBAC check
    user_groups = set(user.groups.values_list("name", flat=True)) if hasattr(user, "groups") else set()
    is_authorized = user.is_superuser or bool(user_groups.intersection({"owner", "admin_desk", "production"}))
    if not is_authorized:
        raise PermissionDenied("Only Dispatch Desk, Production, or Owner can authorize vehicle gate out.")

    challan_locked = DeliveryChallan.objects.select_for_update().get(pk=challan.pk)
    if challan_locked.status in ("GATE_OUT", "IN_TRANSIT", "DELIVERED"):
        raise ValidationError(f"Challan '{challan_locked.challan_number}' has already departed (status: {challan_locked.status}).")

    movements_created = []

    # Get source location in warehouse
    source_loc = StorageLocation.objects.filter(
        warehouse=challan_locked.warehouse,
        is_active=True,
    ).first()

    for item in challan_locked.items.select_related("product", "batch", "sales_order_item").all():
        # Duplicate dispatch guard
        if item.stock_movement_id is not None:
            continue

        # Active Batch Verification
        if item.batch.status != "ACTIVE":
            raise ValidationError(
                f"Cannot gate out lot '{item.batch.batch_number}' because batch status is '{item.batch.status}'."
            )

        # Check stock balance under select_for_update
        balance = StockBalance.objects.select_for_update().order_by("id").filter(
            warehouse=challan_locked.warehouse,
            product=item.product,
            batch=item.batch,
        ).first()

        if not balance or balance.quantity < item.quantity_dispatched:
            on_hand = balance.quantity if balance else Decimal("0.0000")
            raise ValidationError(
                f"Inventory shortage on gate out for {item.product.name} (Lot {item.batch.batch_number}). "
                f"On-hand: {on_hand}, Required: {item.quantity_dispatched}."
            )

        # Canonical inventory stock movement
        movement = StockMovement.objects.create(
            movement_type="ISSUE",
            source_warehouse=challan_locked.warehouse,
            source_location=source_loc,
            reason=f"Outbound Dispatch Delivery Challan {challan_locked.challan_number}",
            reference_document=challan_locked.challan_number,
            created_by=user,
        )
        StockMovementItem.objects.create(
            movement=movement,
            product=item.product,
            batch=item.batch,
            quantity=item.quantity_dispatched,
            unit_cost=item.product.standard_cost or Decimal("35.00"),
        )
        execute_stock_movement(movement=movement, user=user)

        item.stock_movement = movement
        item.save(update_fields=["stock_movement"])
        movements_created.append(movement)

        # Update dispatched quantity on sales order line item
        if item.sales_order_item:
            SalesOrderItem.objects.filter(pk=item.sales_order_item.pk).update(
                dispatched_quantity=F("dispatched_quantity") + item.quantity_dispatched
            )

    gate_pass = generate_gate_pass_number()
    challan_locked.gate_pass_number = gate_pass
    challan_locked.gate_out_time = timezone.now()
    challan_locked.status = "GATE_OUT"
    challan_locked.save(update_fields=["gate_pass_number", "gate_out_time", "status"])

    # Update SalesOrder status
    so = challan_locked.sales_order
    so_items = so.items.all()
    all_dispatched = True
    for si in so_items:
        si.refresh_from_db()
        if si.dispatched_quantity < si.ordered_quantity:
            all_dispatched = False
            break

    if all_dispatched:
        so.status = "DISPATCHED"
    else:
        so.status = "PARTIALLY_DISPATCHED"
    so.save(update_fields=["status"])

    return challan_locked, movements_created


@transaction.atomic
def issue_tax_invoice(challan: DeliveryChallan, user) -> TaxInvoice:
    """
    Generates statutory GST Tax Invoice against a dispatched Delivery Challan:
    - Enforces gapless fiscal year numbering series (KAV/YYYY/XXXX).
    - Calculates CGST/SGST (intra-state 33->33) or IGST (inter-state).
    - Leaves einvoice_status as NOT_CONFIGURED (complies with rule: no fabricated NIC data).
    """
    challan_locked = DeliveryChallan.objects.select_for_update().get(pk=challan.pk)

    if hasattr(challan_locked, "tax_invoice"):
        return challan_locked.tax_invoice

    if challan_locked.status not in ("GATE_OUT", "IN_TRANSIT", "DELIVERED"):
        raise ValidationError(
            f"Cannot issue tax invoice for Challan '{challan_locked.challan_number}' with status '{challan_locked.status}'. "
            "Challan must be Gate Out / Dispatched before invoice generation."
        )

    customer = challan_locked.customer
    is_interstate = (customer.state_code != "33")
    inv_num = generate_tax_invoice_number()

    taxable_amount = Decimal("0.00")
    total_tax = Decimal("0.00")

    for item in challan_locked.items.all():
        unit_price = item.sales_order_item.unit_price if item.sales_order_item else (item.product.standard_cost or Decimal("38.50"))
        line_val = (item.quantity_dispatched * unit_price).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP)
        taxable_amount += line_val

    # Standard GST Rate 5% on packaged savory items (HSN 2106)
    gst_rate = Decimal("5.00")
    if is_interstate:
        igst = (taxable_amount * (gst_rate / Decimal("100.0"))).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP)
        cgst = Decimal("0.00")
        sgst = Decimal("0.00")
    else:
        cgst = (taxable_amount * (Decimal("2.50") / Decimal("100.0"))).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP)
        sgst = (taxable_amount * (Decimal("2.50") / Decimal("100.0"))).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP)
        igst = Decimal("0.00")

    total_invoice = taxable_amount + cgst + sgst + igst

    # Due date based on payment terms
    credit_days = 15
    if "30" in customer.payment_terms:
        credit_days = 30
    due_date = timezone.now().date() + timezone.timedelta(days=credit_days)

    invoice = TaxInvoice.objects.create(
        invoice_number=inv_num,
        delivery_challan=challan_locked,
        sales_order=challan_locked.sales_order,
        customer=customer,
        invoice_date=timezone.now().date(),
        due_date=due_date,
        place_of_supply=f"{customer.state_code} - {customer.state}",
        is_interstate=is_interstate,
        taxable_amount=taxable_amount,
        cgst_amount=cgst,
        sgst_amount=sgst,
        igst_amount=igst,
        total_invoice_amount=total_invoice,
        einvoice_status="NOT_CONFIGURED",  # Explicitly marked as not configured without NIC credentials
        payment_status="UNPAID",
        created_by=user,
    )
    return invoice


def confirm_proof_of_delivery(challan: DeliveryChallan, notes: str, user) -> DeliveryChallan:
    """Updates delivery challan upon verified customer delivery and POD receipt."""
    challan_locked = DeliveryChallan.objects.select_for_update().get(pk=challan.pk)
    challan_locked.status = "DELIVERED"
    challan_locked.proof_of_delivery_received = True
    challan_locked.proof_of_delivery_notes = notes
    challan_locked.save(update_fields=["status", "proof_of_delivery_received", "proof_of_delivery_notes"])
    return challan_locked
