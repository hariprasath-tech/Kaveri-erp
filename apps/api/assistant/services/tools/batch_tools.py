"""
Batch and Production Summary read-only tools for Hey Dragon AI Assistant.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from django.db.models import Q
from django.utils import timezone

from apps.api.assistant.services.permission_guard import PermissionGuard
from apps.inventory.models import Batch, StockBalance, StockMovement, Warehouse


def get_batch_details(
    batch_query: str | None = None,
    product_query: str | None = None,
    status: str | None = None,
    warehouse_code: str | None = None,
    user: Any = None,
) -> dict[str, Any]:
    """
    Retrieves batch details including manufacturing date, expiry date, status,
    and remaining physical quantity from StockBalance.
    RESTRICTED: Only Owner, Accountant, Production, and Admin Desk can execute this tool.
    Salesman role is denied server-side.
    Strictly omits valuation, unit cost, or standard cost.
    """
    PermissionGuard.assert_can_execute("get_batch_details", user)

    qs = Batch.objects.select_related("product", "product__base_uom").all()

    if batch_query and str(batch_query).strip():
        b_query = str(batch_query).strip()
        qs = qs.filter(Q(batch_number__icontains=b_query))

    if product_query and str(product_query).strip():
        p_query = str(product_query).strip()
        qs = qs.filter(Q(product__code__iexact=p_query) | Q(product__name__icontains=p_query))

    if status and str(status).strip():
        s_val = str(status).strip().upper()
        qs = qs.filter(status=s_val)

    batches = list(qs.order_by("-created_at")[:10])

    if not batches:
        return {
            "found": False,
            "message": "No matching inventory batches found.",
            "batch_query": batch_query,
            "product_query": product_query,
        }

    wh_obj = None
    if warehouse_code and str(warehouse_code).strip():
        wh_code = str(warehouse_code).strip()
        wh_obj = Warehouse.objects.filter(Q(code__iexact=wh_code) | Q(name__icontains=wh_code)).first()

    results = []
    for b in batches:
        is_expired = False
        if hasattr(b, "is_expired") and callable(b.is_expired):
            is_expired = b.is_expired()
        elif b.expiry_date:
            is_expired = b.expiry_date < timezone.now().date()

        # Query remaining physical quantity from StockBalance
        sb_qs = StockBalance.objects.filter(batch=b).select_related("warehouse")
        if wh_obj:
            sb_qs = sb_qs.filter(warehouse=wh_obj)

        sb_list = list(sb_qs)
        rem_qty = sum((sb.quantity for sb in sb_list), Decimal("0.0000"))

        warehouse_dist = [
            {
                "warehouse_code": sb.warehouse.code,
                "warehouse_name": sb.warehouse.name,
                "quantity": str(sb.quantity),
            }
            for sb in sb_list
            if sb.quantity > 0
        ]

        uom = b.product.base_uom.symbol if b.product.base_uom else "units"

        results.append(
            {
                "batch_number": b.batch_number,
                "product_code": b.product.code,
                "product_name": b.product.name,
                "manufacturing_date": b.manufacturing_date.isoformat() if b.manufacturing_date else None,
                "expiry_date": b.expiry_date.isoformat() if b.expiry_date else None,
                "status": b.status,
                "is_expired": is_expired,
                "remaining_quantity": str(rem_qty),
                "uom": uom,
                "warehouse_filter": wh_obj.name if wh_obj else None,
                "warehouse_distribution": warehouse_dist,
            }
        )

    return {
        "found": True,
        "total_batches_returned": len(results),
        "warehouse_filter": wh_obj.name if wh_obj else None,
        "batches": results,
    }


def get_daily_production_summary(
    date_str: str | None = None,
    user: Any = None,
) -> dict[str, Any]:
    """
    Retrieves production summary for a specific day: batches produced and stock receipts.
    RESTRICTED: Owner, Accountant, Production, and Admin Desk only.
    """
    PermissionGuard.assert_can_execute("get_daily_production_summary", user)

    target_date = timezone.now().date()
    if date_str and str(date_str).strip():
        try:
            target_date = datetime.strptime(str(date_str).strip(), "%Y-%m-%d").date()
        except ValueError:
            pass

    batches = list(Batch.objects.filter(manufacturing_date=target_date).select_related("product"))
    receipts_count = StockMovement.objects.filter(movement_type="RECEIPT", movement_date=target_date).count()
    issues_count = StockMovement.objects.filter(movement_type="ISSUE", movement_date=target_date).count()

    batch_items = [
        {
            "batch_number": b.batch_number,
            "product_name": b.product.name,
            "status": b.status,
        }
        for b in batches[:10]
    ]

    return {
        "date": target_date.isoformat(),
        "total_batches_produced": len(batches),
        "receipt_movements_count": receipts_count,
        "material_issue_movements_count": issues_count,
        "batches": batch_items,
        "raw_material_variance": "Unavailable (Requires Bill of Materials / Recipe standard consumption schema)",
        "material_variance_status": "UNAVAILABLE_NO_BOM_SCHEMA",
    }
