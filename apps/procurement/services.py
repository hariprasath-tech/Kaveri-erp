"""
Business Services for Procurement & Vendor Management.
Integrates Purchase Orders, Goods Receipt Notes, and 3-Way Matching with
the canonical StockLedger and StockMovement inventory engine.
"""

from decimal import Decimal
import hashlib
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.inventory.models import Batch, StockMovement, StockMovementItem, StorageLocation, Warehouse
from apps.inventory.services import execute_stock_movement, get_or_create_batch
from apps.masters.models import MasterAuditLog, Product, Supplier
from apps.procurement.models import GoodsReceiptNote, GRNItem, POItem, PurchaseOrder, SupplierBill


def generate_po_number() -> str:
    """Generates unique sequential PO number."""
    year = timezone.now().strftime("%Y")
    count = PurchaseOrder.objects.filter(po_number__startswith=f"PO-{year}-").count() + 1
    return f"PO-{year}-{count:04d}"


def generate_grn_number() -> str:
    """Generates unique sequential GRN number."""
    year = timezone.now().strftime("%Y")
    count = GoodsReceiptNote.objects.filter(grn_number__startswith=f"GRN-{year}-").count() + 1
    return f"GRN-{year}-{count:04d}"


@transaction.atomic
def create_purchase_order(
    supplier: Supplier,
    warehouse: Warehouse,
    expected_delivery_date,
    items_data: list[dict[str, Any]],
    user,
    payment_terms: str = "",
    shipping_address: str = "",
    notes: str = "",
) -> PurchaseOrder:
    """
    Creates a new draft Purchase Order with line items.
    """
    if not items_data:
        raise ValidationError("Purchase Order must contain at least one line item.")

    po = PurchaseOrder.objects.create(
        po_number=generate_po_number(),
        supplier=supplier,
        warehouse=warehouse,
        order_date=timezone.now().date(),
        expected_delivery_date=expected_delivery_date,
        status="DRAFT",
        payment_terms=payment_terms or supplier.payment_terms or "Net 30",
        shipping_address=shipping_address or warehouse.address or "",
        notes=notes,
        created_by=user,
    )

    for item in items_data:
        prod = item["product"]
        qty = Decimal(str(item["quantity"]))
        rate = Decimal(str(item["unit_price"]))
        uom = item.get("uom") or prod.base_uom
        gst_rate = item.get("gst_rate")

        POItem.objects.create(
            po=po,
            product=prod,
            quantity_ordered=qty,
            unit_price=rate,
            uom=uom,
            gst_rate=gst_rate,
        )

    po.recalculate_totals()

    MasterAuditLog.objects.create(
        user=user,
        action="create",
        module="product",
        record_id=str(po.id),
        record_name=po.po_number,
        changes={"status": po.status, "total_amount": str(po.total_amount)},
    )
    return po


@transaction.atomic
def approve_purchase_order(po: PurchaseOrder, user) -> PurchaseOrder:
    """
    Approves a draft or submitted Purchase Order.
    """
    po_locked = PurchaseOrder.objects.select_for_update().get(pk=po.pk)
    if po_locked.status not in ("DRAFT", "SUBMITTED"):
        raise ValidationError(f"Cannot approve PO with status '{po_locked.status}'.")

    po_locked.status = "APPROVED"
    po_locked.approved_by = user
    po_locked.approved_at = timezone.now()
    po_locked.save(update_fields=["status", "approved_by", "approved_at", "updated_at"])

    MasterAuditLog.objects.create(
        user=user,
        action="update",
        module="product",
        record_id=str(po_locked.id),
        record_name=po_locked.po_number,
        changes={"status": "APPROVED", "approved_by": user.username if user else "system"},
    )
    return po_locked


@transaction.atomic
def cancel_purchase_order(po: PurchaseOrder, user, reason: str = "") -> PurchaseOrder:
    """
    Cancels an active Purchase Order if no Goods Receipts have been posted against it.
    """
    po_locked = PurchaseOrder.objects.select_for_update().get(pk=po.pk)
    if po_locked.receipts.exists():
        raise ValidationError("Cannot cancel a Purchase Order that has Goods Receipts recorded against it.")
    if po_locked.status in ("COMPLETED", "CANCELLED"):
        raise ValidationError(f"Cannot cancel PO with status '{po_locked.status}'.")

    po_locked.status = "CANCELLED"
    po_locked.notes = f"{po_locked.notes}\n[Cancelled]: {reason}".strip()
    po_locked.save(update_fields=["status", "notes", "updated_at"])

    MasterAuditLog.objects.create(
        user=user,
        action="deactivate",
        module="product",
        record_id=str(po_locked.id),
        record_name=po_locked.po_number,
        changes={"status": "CANCELLED", "reason": reason},
    )
    return po_locked


@transaction.atomic
def create_goods_receipt_note(
    po: PurchaseOrder,
    vendor_challan_number: str,
    vendor_challan_date,
    items_data: list[dict[str, Any]],
    user,
    vehicle_number: str = "",
    transporter_name: str = "",
    remarks: str = "",
) -> GoodsReceiptNote:
    """
    Records physical material receipt at the factory.
    1. Instantiates product batch with status='QUARANTINE'.
    2. Executes a StockMovement(RECEIPT) moving stock into the Quarantine StorageLocation.
    3. Reuses canonical StockLedger and StockBalance tables exclusively.
    """
    po_locked = PurchaseOrder.objects.select_for_update().get(pk=po.pk)
    if po_locked.status not in ("APPROVED", "PARTIAL_RECEIVED"):
        raise ValidationError(f"Cannot receive goods against PO in status '{po_locked.status}'.")

    clean_challan = vendor_challan_number.strip().upper()
    if GoodsReceiptNote.objects.filter(supplier=po_locked.supplier, vendor_challan_number=clean_challan).exists():
        raise ValidationError(f"Goods Receipt Note with Challan #{clean_challan} already exists for this supplier.")

    # Locate or create default Quarantine location in the warehouse
    quarantine_loc, _ = StorageLocation.objects.get_or_create(
        warehouse=po_locked.warehouse,
        code="LOC-QUARANTINE",
        defaults={"name": "Inward QC Quarantine Staging Bay", "is_active": True},
    )

    grn = GoodsReceiptNote.objects.create(
        grn_number=generate_grn_number(),
        po=po_locked,
        supplier=po_locked.supplier,
        warehouse=po_locked.warehouse,
        vendor_challan_number=clean_challan,
        vendor_challan_date=vendor_challan_date,
        vehicle_number=vehicle_number,
        transporter_name=transporter_name,
        overall_status="PENDING_QC",
        remarks=remarks,
        received_by=user,
    )

    # Prepare StockMovement for Quarantine Inward
    movement = StockMovement.objects.create(
        movement_type="RECEIPT",
        dest_warehouse=po_locked.warehouse,
        dest_location=quarantine_loc,
        movement_date=timezone.now().date(),
        reference_document=f"{grn.grn_number} (Challan: {clean_challan})",
        reason=f"Inward GRN receipt for {po_locked.po_number}",
        created_by=user,
    )

    for it in items_data:
        po_item = POItem.objects.select_for_update().get(pk=it["po_item_id"])
        challan_qty = Decimal(str(it.get("challan_qty", it["received_qty"])))
        received_qty = Decimal(str(it["received_qty"]))

        if received_qty <= Decimal("0.000"):
            raise ValidationError("Received quantity must be strictly positive.")

        # Prevent unapproved over-receipt
        open_qty = po_item.remaining_quantity
        if received_qty > open_qty and not it.get("allow_over_receipt", False):
            raise ValidationError(
                f"Received quantity ({received_qty}) exceeds pending PO quantity ({open_qty}) for {po_item.product.code}."
            )

        # Batch creation in QUARANTINE status
        batch_num = it.get("batch_number") or f"B-{clean_challan[:8]}-{po_item.product.code[:6]}"
        batch = get_or_create_batch(
            product=po_item.product,
            batch_number=batch_num,
            manufacturing_date=it.get("manufacturing_date"),
            expiry_date=it.get("expiry_date"),
            supplier_batch_number=it.get("supplier_batch_number", clean_challan),
        )
        batch.status = "QUARANTINE"
        batch.save(update_fields=["status"])

        grn_item = GRNItem.objects.create(
            grn=grn,
            po_item=po_item,
            product=po_item.product,
            batch=batch,
            challan_qty=challan_qty,
            received_qty=received_qty,
            accepted_qty=Decimal("0.000"),
            rejected_qty=Decimal("0.000"),
            quarantine_location=quarantine_loc,
            qc_status="PENDING",
        )

        StockMovementItem.objects.create(
            movement=movement,
            product=po_item.product,
            batch=batch,
            quantity=received_qty,
            unit_cost=po_item.unit_price,
            notes=f"Inward quarantine batch {batch.batch_number}",
        )

    # Post movement into central StockLedger atomically
    execute_stock_movement(movement=movement, user=user)

    po_locked.status = "PARTIAL_RECEIVED"
    po_locked.save(update_fields=["status", "updated_at"])

    return grn


@transaction.atomic
def record_supplier_bill(
    supplier: Supplier,
    po: PurchaseOrder,
    grn: GoodsReceiptNote,
    bill_number: str,
    bill_date,
    due_date,
    billed_amount: Decimal,
    tax_amount: Decimal,
    user,
) -> SupplierBill:
    """
    Records a vendor commercial bill and runs automated 3-way matching.
    """
    clean_bill = bill_number.strip().upper()
    if SupplierBill.objects.filter(supplier=supplier, bill_number=clean_bill).exists():
        raise ValidationError(f"Bill #{clean_bill} already recorded for supplier {supplier.name}.")

    bill = SupplierBill.objects.create(
        bill_number=clean_bill,
        supplier=supplier,
        po=po,
        grn=grn,
        bill_date=bill_date,
        due_date=due_date,
        billed_amount=billed_amount,
        tax_amount=tax_amount,
        match_status="UNCHECKED",
        verified_by=user,
    )

    return perform_three_way_match(bill, user=user)


@transaction.atomic
def perform_three_way_match(bill: SupplierBill, user) -> SupplierBill:
    """
    Performs 3-Way Reconciliation between PO rates, GRN accepted quantities, and Billed values.
    """
    po = bill.po
    grn = bill.grn

    # Calculate theoretical valuation based on accepted GRN quantities and agreed PO rates
    expected_subtotal = Decimal("0.00")
    expected_tax = Decimal("0.00")

    for grn_item in grn.items.select_related("po_item", "product").all():
        accepted_qty = grn_item.accepted_qty
        unit_price = grn_item.po_item.unit_price
        sub = (accepted_qty * unit_price).quantize(Decimal("0.01"))
        expected_subtotal += sub

        pct = Decimal("0.00")
        if grn_item.po_item.gst_rate:
            pct = grn_item.po_item.gst_rate.gst_rate
        elif grn_item.product and grn_item.product.gst_percentage:
            pct = grn_item.product.gst_percentage

        expected_tax += (sub * (pct / Decimal("100.00"))).quantize(Decimal("0.01"))

    expected_total = expected_subtotal + expected_tax
    actual_total = bill.billed_amount + bill.tax_amount
    variance = actual_total - expected_total

    bill.variance_amount = variance.quantize(Decimal("0.01"))

    # Tolerance rule: Zero tolerance (diff <= 0.05 due to rounding allowed)
    if abs(variance) <= Decimal("0.05"):
        bill.match_status = "MATCHED"
    else:
        bill.match_status = "VARIANCE_FLAGGED"

    bill.save(update_fields=["match_status", "variance_amount"])
    return bill
