"""
Drop-In Queryset Adapters for Quality Control & Laboratory Testing.
Translates live PostgreSQL QualityInspection, GRNItem, Batch, and
InternalQCReleaseCertificate records into template dictionary contracts.
Combines live database records with preview demonstration fixtures.
"""

from decimal import Decimal
from django.db.models import Q
from apps.core.fixtures import (
    get_qc_finished_preview,
    get_qc_inprocess_preview,
    get_qc_inward_detail_preview,
    get_qc_inward_preview,
    get_qc_quarantine_preview,
)
from apps.inventory.models import Batch
from apps.procurement.models import GoodsReceiptNote, GRNItem
from apps.qc.models import InspectionChecklist, InternalQCReleaseCertificate, QualityInspection


def get_qc_inward_data(result_filter: str = "all", search_q: str = "") -> tuple[list[dict], bool]:
    """Returns inward lab tests matching inward_list.html contract."""
    inspections = QualityInspection.objects.select_related(
        "grn_item__grn__po", "grn_item__product", "grn_item__grn__supplier", "checklist"
    ).all()

    live_tests = []
    for insp in inspections:
        slip = insp.inspection_slip_number
        sku = insp.grn_item.product.code
        pname = insp.grn_item.product.name
        sname = insp.grn_item.grn.supplier.name
        grn_ref = insp.grn_item.grn.grn_number

        live_tests.append({
            "id": insp.id,
            "test_slip": slip,
            "grn_number": grn_ref,
            "product_name": pname,
            "sku_code": sku,
            "supplier_name": sname,
            "moisture_percent": insp.test_results.get("moisture", "N/A"),
            "foreign_matter_percent": insp.test_results.get("foreign_matter", "0.0%"),
            "result": insp.verdict,
            "is_live": True,
        })

    preview = get_qc_inward_preview()
    all_tests = live_tests + preview

    if result_filter and result_filter != "all":
        all_tests = [t for t in all_tests if t.get("result", "").upper() == result_filter.upper()]

    if search_q:
        q = search_q.lower()
        all_tests = [
            t for t in all_tests
            if q in t.get("test_slip", "").lower()
            or q in t.get("sku_code", "").lower()
            or q in t.get("product_name", "").lower()
            or q in t.get("supplier_name", "").lower()
        ]

    return all_tests, len(live_tests) > 0


def get_qc_inward_detail_data(qc_id: int) -> tuple[dict, bool]:
    """Returns single QC lab test slip detail."""
    insp = QualityInspection.objects.filter(pk=qc_id).select_related(
        "grn_item__grn__po", "grn_item__product", "grn_item__grn__supplier", "checklist", "batch"
    ).first()

    if insp:
        detail = {
            "id": insp.id,
            "test_slip": insp.inspection_slip_number,
            "grn_number": insp.grn_item.grn.grn_number,
            "supplier_name": insp.grn_item.grn.supplier.name,
            "product_name": insp.grn_item.product.name,
            "sku_code": insp.grn_item.product.code,
            "batch_number": insp.batch.batch_number,
            "sample_size": f"{insp.sample_size:,.3f} kg",
            "inspected_date": insp.inspected_at.strftime("%Y-%m-%d"),
            "result": insp.verdict,
            "defect_notes": insp.defect_notes or "None observed.",
            "test_results": insp.test_results,
            "is_live": True,
        }
        return detail, True

    return get_qc_inward_detail_preview(qc_id=qc_id), False


def get_qc_finished_data() -> tuple[list[dict], bool]:
    """Returns finished/internal QC release certificates."""
    certs = InternalQCReleaseCertificate.objects.select_related("inspection__batch__product", "authorized_by").all()
    live_certs = [
        {
            "id": c.id,
            "certificate_no": c.certificate_number,
            "batch_number": c.batch.batch_number,
            "product_name": c.batch.product.name,
            "sku_code": c.batch.product.code,
            "fssai_license": c.fssai_license_number,
            "issued_date": c.issued_at.strftime("%Y-%m-%d"),
            "digital_hash": c.digital_signature_hash[:16] + "...",
            "authorized_by": c.authorized_by.username if c.authorized_by else "QA Head",
            "is_live": True,
        }
        for c in certs
    ]

    preview = get_qc_finished_preview()
    return (live_certs + preview), len(live_certs) > 0


def get_qc_quarantine_data() -> tuple[list[dict], bool]:
    """Returns lots currently held in quarantine or rejected."""
    quarantined_batches = Batch.objects.filter(status="QUARANTINE").select_related("product").all()
    live_lots = [
        {
            "id": b.id,
            "quarantine_no": f"QUAR-{b.batch_number}",
            "grn_number": b.supplier_batch_number or "N/A",
            "material_name": b.product.name,
            "sku_code": b.product.code,
            "supplier_name": "Inward Vendor Lot",
            "quantity": "Pending QC",
            "reason": "Inward Goods Receipt - Awaiting Laboratory Clearance",
            "hold_location": "LOC-QUARANTINE",
            "status": b.status,
            "created_date": b.created_at.strftime("%Y-%m-%d"),
            "is_live": True,
        }
        for b in quarantined_batches
    ]

    preview = get_qc_quarantine_preview()
    return (live_lots + preview), len(live_lots) > 0
