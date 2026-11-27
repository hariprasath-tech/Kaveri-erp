"""
Business Services for Quality Control & Laboratory Testing.
Enforces laboratory pass/fail logic, batch quarantine release, rejected stock segregation,
and internal QC self-declaration release note issuance.
"""

from decimal import Decimal
import hashlib
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.inventory.models import Batch, StockMovement, StockMovementItem, StorageLocation, Warehouse
from apps.inventory.services import execute_stock_movement
from apps.masters.models import MasterAuditLog
from apps.procurement.models import GoodsReceiptNote, GRNItem, POItem, PurchaseOrder
from apps.qc.models import InspectionChecklist, InspectionParameter, InternalQCReleaseCertificate, QualityInspection


def generate_qc_slip_number() -> str:
    """Generates unique sequential QC test slip reference."""
    year = timezone.now().strftime("%Y")
    count = QualityInspection.objects.filter(inspection_slip_number__startswith=f"QC-{year}-").count() + 1
    return f"QC-{year}-{count:04d}"


def generate_release_certificate_number() -> str:
    """Generates unique internal release certificate reference."""
    year = timezone.now().strftime("%Y")
    count = InternalQCReleaseCertificate.objects.filter(certificate_number__startswith=f"REL-{year}-").count() + 1
    return f"REL-{year}-{count:04d}"


@transaction.atomic
def execute_quality_inspection(
    grn_item: GRNItem,
    checklist: InspectionChecklist,
    sample_size: Decimal,
    test_results: dict[str, Any],
    verdict: str,
    user,
    defect_notes: str = "",
    accepted_qty: Decimal | None = None,
    rejected_qty: Decimal | None = None,
) -> tuple[QualityInspection, InternalQCReleaseCertificate | None]:
    """
    Records laboratory inspection verdict for an inward material lot:
    - PASS: releases accepted quantity from QUARANTINE to ACTIVE warehouse storage; issues InternalQCReleaseCertificate.
    - FAIL: routes rejected quantity to LOC-REJECTED-RETURN; leaves PO balance open.
    - Updates POItem.quantity_received strictly by accepted quantity only.
    """
    grn_item_locked = GRNItem.objects.select_for_update().get(pk=grn_item.pk)
    po_item_locked = POItem.objects.select_for_update().get(pk=grn_item_locked.po_item.pk)
    grn_locked = GoodsReceiptNote.objects.select_for_update().get(pk=grn_item_locked.grn.pk)
    batch_locked = Batch.objects.select_for_update().get(pk=grn_item_locked.batch.pk)

    if grn_item_locked.qc_status in ("PASSED", "FAILED"):
        raise ValidationError(f"GRN Item #{grn_item_locked.id} has already been inspected ({grn_item_locked.qc_status}).")

    received = grn_item_locked.received_qty

    if verdict in ("PASS", "CONDITIONAL_PASS"):
        acc_qty = accepted_qty if accepted_qty is not None else received
        rej_qty = rejected_qty if rejected_qty is not None else Decimal("0.000")
    else:  # FAIL
        acc_qty = accepted_qty if accepted_qty is not None else Decimal("0.000")
        rej_qty = rejected_qty if rejected_qty is not None else received

    if (acc_qty + rej_qty) != received:
        raise ValidationError(
            f"Sum of accepted ({acc_qty}) and rejected ({rej_qty}) must equal received quantity ({received})."
        )

    # 1. Create QualityInspection slip
    slip_number = generate_qc_slip_number()
    inspection = QualityInspection.objects.create(
        inspection_slip_number=slip_number,
        grn_item=grn_item_locked,
        checklist=checklist,
        batch=batch_locked,
        sample_size=sample_size,
        test_results=test_results,
        verdict=verdict,
        defect_notes=defect_notes,
        inspected_by=user,
        inspected_at=timezone.now(),
    )

    grn_item_locked.accepted_qty = acc_qty
    grn_item_locked.rejected_qty = rej_qty
    grn_item_locked.qc_status = "PASSED" if verdict in ("PASS", "CONDITIONAL_PASS") else "FAILED"

    # Destination storage location for accepted stock
    dest_wh = grn_locked.warehouse
    accepted_loc, _ = StorageLocation.objects.get_or_create(
        warehouse=dest_wh,
        code="LOC-MAIN",
        defaults={"name": "Factory Main Storage Rack", "is_active": True},
    )
    grn_item_locked.accepted_location = accepted_loc
    grn_item_locked.save(update_fields=["accepted_qty", "rejected_qty", "qc_status", "accepted_location"])

    # 2. Inventory movements based on verdict
    quarantine_loc = grn_item_locked.quarantine_location

    if acc_qty > Decimal("0.000"):
        # Release accepted stock from QUARANTINE to ACTIVE
        batch_locked.status = "ACTIVE"
        batch_locked.save(update_fields=["status"])

        # Execute stock transfer from Quarantine location to Main location
        transfer_mv = StockMovement.objects.create(
            movement_type="TRANSFER",
            source_warehouse=dest_wh,
            source_location=quarantine_loc,
            dest_warehouse=dest_wh,
            dest_location=accepted_loc,
            movement_date=timezone.now().date(),
            reference_document=f"{inspection.inspection_slip_number} (QC Pass Transfer)",
            reason=f"QC Lab Clearance for Batch {batch_locked.batch_number}",
            created_by=user,
        )
        StockMovementItem.objects.create(
            movement=transfer_mv,
            product=grn_item_locked.product,
            batch=batch_locked,
            quantity=acc_qty,
            unit_cost=po_item_locked.unit_price,
            notes=f"Released from quarantine to {accepted_loc.code}",
        )
        execute_stock_movement(movement=transfer_mv, user=user)

        # Update PO Item received quantity (accepted quantity ONLY)
        po_item_locked.quantity_received += acc_qty
        if po_item_locked.quantity_received >= po_item_locked.quantity_ordered:
            po_item_locked.is_closed = True
        po_item_locked.save(update_fields=["quantity_received", "is_closed"])

    if rej_qty > Decimal("0.000"):
        # Move rejected stock to Quarantine Return/Scrap Bay
        reject_loc, _ = StorageLocation.objects.get_or_create(
            warehouse=dest_wh,
            code="LOC-REJECTED-RETURN",
            defaults={"name": "QC Rejected Material Return Bay", "is_active": True},
        )
        reject_mv = StockMovement.objects.create(
            movement_type="TRANSFER",
            source_warehouse=dest_wh,
            source_location=quarantine_loc,
            dest_warehouse=dest_wh,
            dest_location=reject_loc,
            movement_date=timezone.now().date(),
            reference_document=f"{inspection.inspection_slip_number} (QC Reject Hold)",
            reason=f"QC Rejection of Batch {batch_locked.batch_number}: {defect_notes}",
            created_by=user,
        )
        StockMovementItem.objects.create(
            movement=reject_mv,
            product=grn_item_locked.product,
            batch=batch_locked,
            quantity=rej_qty,
            unit_cost=po_item_locked.unit_price,
            notes=f"Segregated to {reject_loc.code}",
        )
        execute_stock_movement(movement=reject_mv, user=user)

    # 3. Update parent GRN status
    all_statuses = set(grn_locked.items.values_list("qc_status", flat=True))
    if all_statuses == {"PASSED"}:
        grn_locked.overall_status = "QC_CLEARED"
    elif all_statuses == {"FAILED"}:
        grn_locked.overall_status = "QC_REJECTED"
    else:
        grn_locked.overall_status = "PARTIALLY_ACCEPTED"
    grn_locked.save(update_fields=["overall_status"])

    # 4. Check if entire parent PO is completed
    po = po_locked = PurchaseOrder.objects.select_for_update().get(pk=po_item_locked.po_id)
    all_po_items_closed = all(item.is_closed or item.remaining_quantity == Decimal("0.000") for item in po.items.all())
    if all_po_items_closed:
        po.status = "COMPLETED"
        po.save(update_fields=["status", "updated_at"])

    # 5. Issue internal release note if pass/conditional
    release_cert = None
    if verdict in ("PASS", "CONDITIONAL_PASS") and acc_qty > Decimal("0.000"):
        raw_token = f"{inspection.inspection_slip_number}:{batch_locked.batch_number}:{timezone.now().isoformat()}"
        sha_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

        release_cert = InternalQCReleaseCertificate.objects.create(
            certificate_number=generate_release_certificate_number(),
            inspection=inspection,
            batch=batch_locked,
            fssai_license_number="12423000000001",
            digital_signature_hash=sha_hash,
            authorized_by=user,
            issued_at=timezone.now(),
        )

    return inspection, release_cert
