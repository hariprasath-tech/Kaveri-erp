"""
Drop-In Queryset Adapters for Procurement & Vendor Management.
Translates live PostgreSQL PurchaseOrder, GoodsReceiptNote, and SupplierBill models
into the exact dictionary interfaces expected by existing templates.
Integrates live records while preserving authoritative preview demonstration data.
"""

from decimal import Decimal
from django.db.models import Q
from apps.core.fixtures import (
    get_goods_receipt_detail_preview,
    get_goods_receipts_preview,
    get_purchase_bills_preview,
    get_purchase_order_detail_preview,
    get_purchase_orders_preview,
)
from apps.procurement.models import GoodsReceiptNote, GRNItem, POItem, PurchaseOrder, SupplierBill


def get_purchase_orders_data(status_filter: str = "all", search_q: str = "") -> tuple[list[dict], bool]:
    """
    Returns purchase orders matching template contract.
    Combines live database records with preview demo fixtures.
    """
    live_qs = PurchaseOrder.objects.select_related("supplier", "warehouse").prefetch_related("items").all()

    live_orders = [
        {
            "id": po.id,
            "po_number": po.po_number,
            "supplier_name": po.supplier.name,
            "supplier_code": po.supplier.code,
            "order_date": po.order_date.strftime("%Y-%m-%d"),
            "expected_delivery": po.expected_delivery_date.strftime("%Y-%m-%d"),
            "item_count": po.items.count(),
            "total_amount_inr": f"{po.total_amount:,.2f}",
            "status": po.status,
            "is_live": True,
        }
        for po in live_qs
    ]

    preview = get_purchase_orders_preview()
    all_orders = live_orders + preview

    if status_filter and status_filter != "all":
        all_orders = [o for o in all_orders if o.get("status", "").upper() == status_filter.upper()]

    if search_q:
        q = search_q.lower()
        all_orders = [
            o for o in all_orders
            if q in o.get("po_number", "").lower() or q in o.get("supplier_name", "").lower()
        ]

    return all_orders, len(live_orders) > 0


def get_purchase_order_detail_data(po_id: int) -> tuple[dict, bool]:
    """Returns single purchase order detail matching po_detail.html contract."""
    po = PurchaseOrder.objects.filter(pk=po_id).select_related("supplier", "warehouse", "created_by", "approved_by").prefetch_related("items__product", "items__uom", "items__gst_rate").first()

    if po:
        items = [
            {
                "id": it.id,
                "sku_code": it.product.code,
                "product_name": it.product.name,
                "ordered_qty": f"{it.quantity_ordered:,.3f}",
                "received_qty": f"{it.quantity_received:,.3f}",
                "pending_qty": f"{it.remaining_quantity:,.3f}",
                "uom": it.uom.code,
                "unit_price_inr": f"{it.unit_price:,.2f}",
                "gst_pct": f"{it.gst_rate.gst_rate if it.gst_rate else it.product.gst_percentage:.1f}%",
                "line_total_inr": f"{it.line_total:,.2f}",
            }
            for it in po.items.all()
        ]
        detail = {
            "id": po.id,
            "po_number": po.po_number,
            "status": po.status,
            "supplier_name": po.supplier.name,
            "supplier_gstin": po.supplier.gstin or "N/A",
            "warehouse_name": po.warehouse.name,
            "order_date": po.order_date.strftime("%Y-%m-%d"),
            "expected_delivery": po.expected_delivery_date.strftime("%Y-%m-%d"),
            "payment_terms": po.payment_terms,
            "subtotal_inr": f"{po.subtotal:,.2f}",
            "tax_amount_inr": f"{po.tax_amount:,.2f}",
            "total_amount_inr": f"{po.total_amount:,.2f}",
            "items": items,
            "notes": po.notes,
            "created_by": po.created_by.username if po.created_by else "System",
            "approved_by": po.approved_by.username if po.approved_by else None,
            "is_live": True,
        }
        return detail, True

    return get_purchase_order_detail_preview(po_id=po_id), False


def get_goods_receipts_data(qc_filter: str = "all", search_q: str = "") -> tuple[list[dict], bool]:
    """Returns goods receipts matching grn_list.html contract."""
    live_qs = GoodsReceiptNote.objects.select_related("po", "supplier", "warehouse").all()

    live_receipts = [
        {
            "id": r.id,
            "grn_number": r.grn_number,
            "po_number": r.po.po_number,
            "supplier_name": r.supplier.name,
            "vendor_challan": r.vendor_challan_number,
            "vehicle_no": r.vehicle_number or "N/A",
            "received_date": r.received_date.strftime("%Y-%m-%d"),
            "qc_status": r.overall_status,
            "is_live": True,
        }
        for r in live_qs
    ]

    preview = get_goods_receipts_preview()
    all_receipts = live_receipts + preview

    if qc_filter and qc_filter != "all":
        all_receipts = [r for r in all_receipts if r.get("qc_status", "").upper() == qc_filter.upper()]

    if search_q:
        q = search_q.lower()
        all_receipts = [
            r for r in all_receipts
            if q in r.get("grn_number", "").lower()
            or q in r.get("po_number", "").lower()
            or q in r.get("supplier_name", "").lower()
        ]

    return all_receipts, len(live_receipts) > 0


def get_goods_receipt_detail_data(grn_id: int) -> tuple[dict, bool]:
    """Returns GRN detail matching grn_detail.html contract."""
    grn = GoodsReceiptNote.objects.filter(pk=grn_id).select_related("po", "supplier", "warehouse", "received_by").prefetch_related("items__product", "items__batch", "items__quarantine_location").first()

    if grn:
        items = [
            {
                "id": it.id,
                "sku_code": it.product.code,
                "product_name": it.product.name,
                "challan_qty": f"{it.challan_qty:,.3f}",
                "received_qty": f"{it.received_qty:,.3f}",
                "accepted_qty": f"{it.accepted_qty:,.3f}",
                "rejected_qty": f"{it.rejected_qty:,.3f}",
                "batch_number": it.batch.batch_number,
                "location": it.quarantine_location.code if it.quarantine_location else "LOC-QUARANTINE",
                "qc_status": it.qc_status,
            }
            for it in grn.items.all()
        ]
        detail = {
            "id": grn.id,
            "grn_number": grn.grn_number,
            "po_number": grn.po.po_number,
            "supplier_name": grn.supplier.name,
            "warehouse_name": grn.warehouse.name,
            "vendor_challan": grn.vendor_challan_number,
            "vendor_challan_date": grn.vendor_challan_date.strftime("%Y-%m-%d"),
            "vehicle_no": grn.vehicle_number or "N/A",
            "transporter": grn.transporter_name or "Direct Delivery",
            "received_date": grn.received_date.strftime("%Y-%m-%d"),
            "overall_status": grn.overall_status,
            "qc_status": grn.overall_status,
            "remarks": grn.remarks,
            "received_by": grn.received_by.username if grn.received_by else "System",
            "items": items,
            "is_live": True,
        }
        return detail, True

    return get_goods_receipt_detail_preview(grn_id=grn_id), False


def get_purchase_bills_data() -> tuple[list[dict], bool]:
    """Returns supplier bills matching bill_list.html contract."""
    live_qs = SupplierBill.objects.select_related("supplier", "po", "grn").all()
    live_bills = [
        {
            "id": b.id,
            "bill_number": b.bill_number,
            "supplier_name": b.supplier.name,
            "po_number": b.po.po_number,
            "grn_number": b.grn.grn_number,
            "bill_date": b.bill_date.strftime("%Y-%m-%d"),
            "due_date": b.due_date.strftime("%Y-%m-%d"),
            "billed_amount_inr": f"{b.billed_amount:,.2f}",
            "tax_amount_inr": f"{b.tax_amount:,.2f}",
            "total_amount_inr": f"{b.total_amount:,.2f}",
            "match_status": b.match_status,
            "variance_inr": f"{b.variance_amount:,.2f}",
            "is_live": True,
        }
        for b in live_qs
    ]

    preview = get_purchase_bills_preview()
    return (live_bills + preview), len(live_bills) > 0
