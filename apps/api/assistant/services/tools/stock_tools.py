"""
Stock and Inventory Valuation read-only tools for Hey Dragon AI Assistant.
"""

from decimal import Decimal
from typing import Any

from django.db.models import Q
from django.utils import timezone

from apps.api.assistant.services.permission_guard import PermissionGuard
from apps.inventory.models import StockBalance, Warehouse
from apps.inventory.services import get_inventory_dashboard_metrics
from apps.masters.models import Product


def get_stock_balance(
    product_query: str,
    warehouse_code: str | None = None,
    user: Any = None,
) -> dict[str, Any]:
    """
    Retrieves available physical stock quantities for a product across warehouses.
    Strictly read-only; never exposes monetary valuation rates or unit costs.
    """
    PermissionGuard.assert_can_execute("get_stock_balance", user)

    if not product_query or not str(product_query).strip():
        return {"found": False, "error": "A product code or name must be specified."}

    query = str(product_query).strip()

    # Search by exact code or case-insensitive name match
    product = (
        Product.objects.filter(Q(code__iexact=query) | Q(name__icontains=query))
        .select_related("base_uom")
        .first()
    )

    if not product:
        return {
            "found": False,
            "message": f"Product '{query}' was not found in the Kaveri Foods ERP catalog.",
            "product_query": query,
        }

    # Query balances
    balances_qs = StockBalance.objects.filter(product=product).select_related("warehouse")

    wh_obj = None
    if warehouse_code and warehouse_code.strip():
        wh_code = warehouse_code.strip()
        wh_obj = Warehouse.objects.filter(Q(code__iexact=wh_code) | Q(name__icontains=wh_code)).first()
        if wh_obj:
            balances_qs = balances_qs.filter(warehouse=wh_obj)

    balances = list(balances_qs)
    total_qty = sum((b.quantity for b in balances), Decimal("0.0000"))

    breakdown = [
        {
            "warehouse_code": b.warehouse.code,
            "warehouse_name": b.warehouse.name,
            "quantity": str(b.quantity),
            "is_active": b.warehouse.is_active,
        }
        for b in balances
    ]

    return {
        "found": True,
        "product_code": product.code,
        "product_name": product.name,
        "total_quantity": str(total_qty),
        "uom": product.base_uom.symbol if product.base_uom else "units",
        "warehouse_filter": wh_obj.name if wh_obj else None,
        "warehouse_breakdown": breakdown,
    }


def get_inventory_valuation(
    warehouse_code: str | None = None,
    user: Any = None,
) -> dict[str, Any]:
    """
    Retrieves the monetary asset valuation of inventory across the plant or per warehouse.
    STRICTLY RESTRICTED: Only Owner and Accountant roles can execute this tool.
    Salesman and Production roles are denied server-side.
    """
    PermissionGuard.assert_can_execute("get_inventory_valuation", user)

    if warehouse_code and warehouse_code.strip():
        wh_code = warehouse_code.strip()
        wh_obj = Warehouse.objects.filter(Q(code__iexact=wh_code) | Q(name__icontains=wh_code)).first()
        if not wh_obj:
            return {"found": False, "message": f"Warehouse '{warehouse_code}' not found."}

        balances = list(StockBalance.objects.filter(warehouse=wh_obj, quantity__gt=Decimal("0.0000")))
        wh_val = sum((b.quantity * b.valuation_rate for b in balances), Decimal("0.00")).quantize(Decimal("0.01"))
        wh_qty = sum((b.quantity for b in balances), Decimal("0.0000"))

        return {
            "warehouse_code": wh_obj.code,
            "warehouse_name": wh_obj.name,
            "valuation_inr": str(wh_val),
            "total_valuation_inr": str(wh_val),
            "total_quantity": str(wh_qty),
            "currency": "INR",
            "as_of": timezone.now().isoformat(),
        }

    # Aggregate plant-wide valuation
    metrics = get_inventory_dashboard_metrics()
    return {
        "warehouse": "ALL_PLANT_WAREHOUSES",
        "valuation_inr": str(metrics["total_valuation"]),
        "total_valuation_inr": str(metrics["total_valuation"]),
        "total_stock_quantity": str(metrics["total_stock_quantity"]),
        "finished_goods_stock": str(metrics["finished_goods_stock"]),
        "raw_material_stock": str(metrics["raw_material_stock"]),
        "packaging_stock": str(metrics["packaging_stock"]),
        "currency": "INR",
        "as_of": timezone.now().isoformat(),
    }
