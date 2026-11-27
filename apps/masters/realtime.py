"""
Real-time WebSocket event broadcaster for Kaveri Foods ERP Master Data.
Integrates with Django Channels, transaction.on_commit, and unified publish_erp_event.
"""

from typing import Any

from apps.core.events import publish_erp_event


def broadcast_master_event(
    module: str,
    action: str,
    record_id: str | int,
    record_version: str | int | None = None,
    group_name: str | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Constructs a minimal real-time notification payload and schedules
    it to broadcast ONLY after the current database transaction commits.
    Delegates to the centralized ERP event architecture.
    """
    return publish_erp_event(
        module=module,
        action=action,
        record_id=record_id,
        record_version=record_version,
        group_name=group_name,
        extra=extra,
    )
