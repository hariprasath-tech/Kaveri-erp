"""
Commercial tools: Customer outstanding and Price Master read-only queries for Hey Dragon AI Assistant.
"""

from typing import Any

from django.db.models import Q

from apps.api.assistant.services.permission_guard import PermissionGuard
from apps.masters.models import Customer, GSTTaxConfiguration, Product


def get_customer_outstanding(
    customer_query: str,
    user: Any = None,
) -> dict[str, Any]:
    """
    Retrieves customer outstanding credit, terms, and credit limits.
    Enforces server-side salesman territory isolation.
    """
    PermissionGuard.assert_can_execute("get_customer_outstanding", user)

    if not customer_query or not str(customer_query).strip():
        return {"found": False, "error": "A customer name or code must be specified."}

    query = str(customer_query).strip()
    customer = (
        Customer.objects.filter(Q(code__iexact=query) | Q(name__icontains=query))
        .select_related("created_by")
        .first()
    )

    if not customer:
        return {
            "found": False,
            "message": f"Customer '{query}' was not found in the ERP records.",
            "customer_query": query,
        }

    # Strict server-side salesman territory isolation check
    PermissionGuard.validate_customer_territory(user, customer)

    tier_label = customer.get_price_tier_display() if hasattr(customer, "get_price_tier_display") else customer.price_tier

    return {
        "found": True,
        "customer_code": customer.code,
        "customer_name": customer.name,
        "credit_limit": str(customer.credit_limit),
        "payment_terms": customer.payment_terms,
        "price_tier": tier_label,
        "city": customer.city,
        "state": customer.state,
        "is_active": customer.is_active,
        "outstanding_balance": "Unavailable (Requires Accounts Receivable / Sales Invoice ledger schema)",
        "outstanding_balance_status": "UNAVAILABLE_NO_AR_LEDGER_SCHEMA",
    }


def get_price_master(
    product_query: str,
    user: Any = None,
) -> dict[str, Any]:
    """
    Retrieves official product prices, GST tax rates, HSN codes, and base units.
    Permitted for all authenticated operational roles.
    """
    PermissionGuard.assert_can_execute("get_price_master", user)

    if not product_query or not str(product_query).strip():
        return {"found": False, "error": "A product name or code must be specified."}

    query = str(product_query).strip()
    product = (
        Product.objects.filter(Q(code__iexact=query) | Q(name__icontains=query))
        .select_related("base_uom")
        .first()
    )

    if not product:
        return {
            "found": False,
            "message": f"Product '{query}' was not found in the pricing catalog.",
            "product_query": query,
        }

    gst_rate = "12.00"
    if product.hsn_code:
        gst_config = GSTTaxConfiguration.objects.filter(hsn_code=product.hsn_code, is_active=True).first()
        if gst_config:
            gst_rate = str(gst_config.rate_percent)

    return {
        "found": True,
        "product_code": product.code,
        "product_name": product.name,
        "standard_price": str(product.standard_price),
        "hsn_code": product.hsn_code or "1905",
        "gst_rate_percent": gst_rate,
        "base_uom": product.base_uom.symbol if product.base_uom else "units",
        "is_active": product.is_active,
    }
