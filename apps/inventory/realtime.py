"""
Real-time WebSocket event broadcaster for Kaveri Foods ERP Inventory Management.
Integrates with Django Channels, transaction.on_commit, and unified publish_erp_event.
"""

from typing import Any

from apps.core.events import publish_erp_event


def broadcast_inventory_event(
    action: str,
    record_id: str | int,
    record_version: str | int | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Schedules real-time inventory notification payload to broadcast
    ONLY after the active database transaction commits successfully.
    Dispatches to channel group 'erp_inventory'.
    """
    return publish_erp_event(
        module="inventory",
        action=action,
        record_id=record_id,
        record_version=record_version,
        extra=extra,
    )
