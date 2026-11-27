"""
Kaveri Foods Order-to-Audit ERP — Enterprise Real-Time Event Dispatcher.
Standardized event publishing system supporting transactional safety (transaction.on_commit),
role-based scope boundaries, deduplication IDs, and batch import completion events.
"""

import logging
import uuid
from typing import Any

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)

# Validated ERP Module Identifiers
MODULE_PRODUCT = "product"
MODULE_CATEGORY = "category"
MODULE_UOM = "uom"
MODULE_CUSTOMER = "customer"
MODULE_SUPPLIER = "supplier"
MODULE_PRICING = "pricing"
MODULE_GST = "gst"
MODULE_IMPORT = "import"
MODULE_USER = "user"
MODULE_NOTIFICATION = "notification"
MODULE_DASHBOARD = "dashboard"

# Future ERP Module Interfaces (Staged for upcoming phases)
FUTURE_MODULES = {
    "inventory": "erp_inventory",
    "purchases": "erp_purchases",
    "sales": "erp_sales",
    "production": "erp_production",
    "orders": "erp_orders",
    "finance": "erp_finance",
    "reports": "erp_reports",
}

# Standardized Channel Group Mappings
MODULE_CHANNEL_GROUPS = {
    MODULE_PRODUCT: "masters_products",
    MODULE_CATEGORY: "masters_categories",
    MODULE_UOM: "masters_uom",
    MODULE_CUSTOMER: "masters_customers",
    MODULE_SUPPLIER: "masters_suppliers",
    MODULE_PRICING: "masters_pricing",
    MODULE_GST: "masters_gst",
    MODULE_IMPORT: "erp_imports",
    MODULE_USER: "accounts_users",
    MODULE_NOTIFICATION: "erp_notifications",
    MODULE_DASHBOARD: "erp_dashboard",
    **FUTURE_MODULES,
}

# Role Authorization Boundaries per Module Group
MODULE_ROLES = {
    MODULE_PRODUCT: {"owner", "admin_desk", "accountant", "production", "salesman"},
    MODULE_CATEGORY: {"owner", "admin_desk", "accountant", "production", "salesman"},
    MODULE_UOM: {"owner", "admin_desk", "accountant", "production", "salesman"},
    MODULE_CUSTOMER: {"owner", "admin_desk", "accountant", "salesman"},
    MODULE_SUPPLIER: {"owner", "admin_desk", "accountant"},
    MODULE_PRICING: {"owner", "admin_desk", "accountant"},
    MODULE_GST: {"owner", "admin_desk", "accountant"},
    MODULE_IMPORT: {"owner", "admin_desk", "accountant"},
    MODULE_USER: {"owner", "admin_desk"},
    MODULE_NOTIFICATION: {"owner", "admin_desk", "accountant", "production", "salesman"},
    MODULE_DASHBOARD: {"owner", "admin_desk", "accountant", "production", "salesman"},
    "inventory": {"owner", "admin_desk", "production", "accountant"},
    "purchases": {"owner", "admin_desk", "accountant"},
    "sales": {"owner", "admin_desk", "salesman", "accountant"},
    "production": {"owner", "admin_desk", "production"},
    "orders": {"owner", "admin_desk", "salesman", "accountant"},
    "finance": {"owner", "admin_desk", "accountant"},
    "reports": {"owner", "admin_desk", "accountant", "production", "salesman"},
}


def _send_channel_payload(group_name: str, payload: dict) -> None:
    """Dispatches payload to a Django Channels group safely."""
    try:
        channel_layer = get_channel_layer()
        if channel_layer is None:
            return
        async_to_sync(channel_layer.group_send)(
            group_name,
            {
                "type": "erp.event",
                "payload": payload,
            },
        )
    except (RuntimeError, ValueError, OSError) as exc:
        logger.warning("Could not dispatch real-time event to group %s: %s", group_name, exc)


def publish_erp_event(
    module: str,
    action: str,
    record_id: str | int = "",
    record_version: str | int | None = None,
    group_name: str | None = None,
    scope: list[str] | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Constructs a standardized, minimal ERP event payload and schedules it
    for asynchronous dispatch ONLY upon successful database commit.

    If the current transaction aborts or rolls back, no event is broadcast.
    """
    now = timezone.now()
    version = str(record_version or int(now.timestamp() * 1000))
    target_group = group_name or MODULE_CHANNEL_GROUPS.get(module, f"erp_{module}")

    allowed_roles = scope or list(MODULE_ROLES.get(module, ["owner", "admin_desk"]))

    payload = {
        "event_id": str(uuid.uuid4()),
        "module": module,
        "action": action,
        "record_id": str(record_id),
        "record_version": version,
        "timestamp": now.isoformat(),
        "scope": allowed_roles,
    }

    if extra:
        payload["data"] = extra

    # Enforce transactional consistency: ONLY dispatch when DB commit succeeds
    transaction.on_commit(lambda: _send_channel_payload(target_group, payload))

    # Also automatically notify the dashboard group if a master record changed
    if module in {MODULE_PRODUCT, MODULE_CATEGORY, MODULE_UOM, MODULE_CUSTOMER, MODULE_SUPPLIER, MODULE_PRICING, MODULE_GST}:
        dashboard_payload = {
            "event_id": str(uuid.uuid4()),
            "module": MODULE_DASHBOARD,
            "action": "metrics_updated",
            "record_id": str(record_id),
            "record_version": version,
            "timestamp": now.isoformat(),
            "scope": ["owner", "admin_desk", "accountant", "production", "salesman"],
            "data": {"trigger_module": module, "trigger_action": action},
        }
        transaction.on_commit(lambda: _send_channel_payload(MODULE_CHANNEL_GROUPS[MODULE_DASHBOARD], dashboard_payload))

    return payload
