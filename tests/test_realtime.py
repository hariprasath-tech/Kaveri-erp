"""
Automated tests for Real-Time Synchronization via Django Channels WebSockets.
Validates authentication, permission barriers, rollback safety, and bidirectional sync.
Uses asgiref.sync.async_to_sync for robust, native execution.
"""

import pytest
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import transaction

from apps.masters.consumers import ProductSyncConsumer
from apps.masters.models import ProductCategory, Unit
from apps.masters.realtime import broadcast_master_event

User = get_user_model()


@pytest.fixture
def auth_setup():
    """Sets up roles, users, and base product category."""
    cat, _ = ProductCategory.objects.get_or_create(code="SAV-MUR-RT", defaults={"name": "Savories"})
    uom, _ = Unit.objects.get_or_create(
        code="PKT",
        defaults={"name": "Packet", "symbol": "pkt", "measurement_type": "packaging"},
    )

    for role_name in ["owner", "admin_desk", "accountant", "production", "salesman"]:
        Group.objects.get_or_create(name=role_name)

    # Authorized user
    authorized_user = User.objects.create_user(username="ws_authorized", password="Password123!")
    authorized_user.groups.add(Group.objects.get(name="admin_desk"))

    # Unauthorized user
    unauthorized_user = User.objects.create_user(username="ws_unauthorized", password="Password123!")

    return {
        "cat": cat,
        "uom": uom,
        "authorized_user": authorized_user,
        "unauthorized_user": unauthorized_user,
    }


@pytest.mark.django_db(transaction=True)
def test_websocket_unauthenticated_connection_rejected():
    async def _test():
        communicator = WebsocketCommunicator(ProductSyncConsumer.as_asgi(), "/ws/masters/products/")
        communicator.scope["user"] = None

        connected, close_code = await communicator.connect()
        assert not connected
        assert close_code == 4001
        await communicator.disconnect()

    async_to_sync(_test)()


@pytest.mark.django_db(transaction=True)
def test_websocket_unauthorized_role_rejected(auth_setup):
    async def _test():
        communicator = WebsocketCommunicator(ProductSyncConsumer.as_asgi(), "/ws/masters/products/")
        communicator.scope["user"] = auth_setup["unauthorized_user"]

        connected, close_code = await communicator.connect()
        assert not connected
        assert close_code == 4003
        await communicator.disconnect()

    async_to_sync(_test)()


@pytest.mark.django_db(transaction=True)
def test_websocket_authorized_connection_and_heartbeat(auth_setup):
    async def _test():
        communicator = WebsocketCommunicator(ProductSyncConsumer.as_asgi(), "/ws/masters/products/")
        communicator.scope["user"] = auth_setup["authorized_user"]

        connected, _ = await communicator.connect()
        assert connected

        # Initial connection confirmation
        handshake = await communicator.receive_json_from()
        assert handshake["type"] == "connection_established"
        assert handshake["channel"] == "masters_products"

        # Ping - Pong heartbeat
        await communicator.send_json_to({"action": "ping"})
        response = await communicator.receive_json_from()
        assert response["type"] == "pong"
        assert "timestamp" in response

        await communicator.disconnect()

    async_to_sync(_test)()


@pytest.mark.django_db(transaction=True)
def test_bidirectional_realtime_broadcast(auth_setup):
    """
    Simulates two connected clients (e.g. Website and Mobile PWA).
    Proves that publishing an event delivers to connected subscribers.
    """
    async def _test():
        client_a = WebsocketCommunicator(ProductSyncConsumer.as_asgi(), "/ws/masters/products/")
        client_a.scope["user"] = auth_setup["authorized_user"]

        client_b = WebsocketCommunicator(ProductSyncConsumer.as_asgi(), "/ws/masters/products/")
        client_b.scope["user"] = auth_setup["authorized_user"]

        conn_a, _ = await client_a.connect()
        conn_b, _ = await client_b.connect()
        assert conn_a and conn_b

        # Drain initial handshake messages
        await client_a.receive_json_from()
        await client_b.receive_json_from()

        # Broadcast event via channel layer
        channel_layer = get_channel_layer()
        event_payload = {
            "event_id": "test-uuid-001",
            "module": "product",
            "action": "update",
            "record_id": "99",
            "record_version": "1732000000",
            "timestamp": "2026-11-22T06:00:00Z",
        }

        await channel_layer.group_send(
            "masters_products",
            {
                "type": "master.event",
                "payload": event_payload,
            },
        )

        # Both clients receive the minimal payload
        msg_a = await client_a.receive_json_from()
        msg_b = await client_b.receive_json_from()

        assert msg_a["record_id"] == "99"
        assert msg_a["action"] == "update"
        assert msg_b["record_id"] == "99"
        assert msg_b["action"] == "update"

        await client_a.disconnect()
        await client_b.disconnect()

    async_to_sync(_test)()


@pytest.mark.django_db
def test_broadcast_master_event_payload_structure(auth_setup):
    """Verifies minimal event payload compliance (no sensitive data)."""
    with transaction.atomic():
        payload = broadcast_master_event(
            module="product",
            action="create",
            record_id=42,
        )

    assert "event_id" in payload
    assert payload["module"] == "product"
    assert payload["action"] == "create"
    assert payload["record_id"] == "42"
    assert "timestamp" in payload
    assert "standard_price" not in payload  # Ensure database is single source of truth


@pytest.mark.django_db
def test_transaction_rollback_prevents_broadcast(auth_setup):
    """
    Verifies that if a database transaction rolls back due to error,
    the on_commit broadcast callback is never executed.
    """
    broadcast_executed = []

    def mock_broadcast():
        broadcast_executed.append(True)

    try:
        with transaction.atomic():
            transaction.on_commit(mock_broadcast)
            # Raise exception to trigger rollback
            raise ValueError("Forced transaction rollback for test")
    except ValueError:
        pass

    assert len(broadcast_executed) == 0, "on_commit broadcast executed despite transaction rollback!"
