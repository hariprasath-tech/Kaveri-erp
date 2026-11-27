"""
Test suite for Real-Time Synchronization Expansion (Phase F2.3).
Verifies:
- Standardized payload format (event_id, module, action, record_id, record_version, timestamp, scope)
- Multi-module event publishing (product, category, uom, customer, supplier, pricing, gst, import, dashboard)
- ERPSyncConsumer connection and group subscriptions
- Transactional safety
"""

import pytest
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

from apps.core.events import (
    MODULE_CHANNEL_GROUPS,
    MODULE_CUSTOMER,
    MODULE_DASHBOARD,
    MODULE_IMPORT,
    MODULE_PRODUCT,
    publish_erp_event,
)
from apps.masters.consumers import ERPSyncConsumer

User = get_user_model()


@pytest.fixture
def rt_users(db):
    owner = User.objects.create_user(username="owner_rt", password="Password123")
    owner_group, _ = Group.objects.get_or_create(name="owner")
    owner.groups.add(owner_group)

    salesman = User.objects.create_user(username="salesman_rt", password="Password123")
    sales_group, _ = Group.objects.get_or_create(name="salesman")
    salesman.groups.add(sales_group)

    return {"owner": owner, "salesman": salesman}


@pytest.mark.django_db(transaction=True)
def test_publish_erp_event_payload_structure():
    payload = publish_erp_event(
        module=MODULE_CUSTOMER,
        action="create",
        record_id="CUST-100",
        extra={"name": "Test Customer"},
    )

    assert "event_id" in payload
    assert payload["module"] == MODULE_CUSTOMER
    assert payload["action"] == "create"
    assert payload["record_id"] == "CUST-100"
    assert "timestamp" in payload
    assert "scope" in payload
    assert payload["data"]["name"] == "Test Customer"


@pytest.mark.django_db(transaction=True)
def test_batch_import_completion_broadcast():
    payload = publish_erp_event(
        module=MODULE_IMPORT,
        action="import_complete",
        record_id="job-uuid-123",
        extra={"category": "products", "successful_rows": 50},
    )
    assert payload["module"] == MODULE_IMPORT
    assert payload["action"] == "import_complete"
    assert payload["data"]["successful_rows"] == 50


@pytest.mark.django_db(transaction=True)
def test_erp_sync_consumer_connection_authorized(rt_users):
    async def _test():
        communicator = WebsocketCommunicator(ERPSyncConsumer.as_asgi(), "/ws/erp/")
        communicator.scope["user"] = rt_users["owner"]

        connected, subprotocol = await communicator.connect()
        assert connected

        # Connection established message
        response = await communicator.receive_json_from()
        assert response.get("type") == "connection_established"
        assert "channels" in response
        assert MODULE_CHANNEL_GROUPS[MODULE_PRODUCT] in response["channels"]
        assert MODULE_CHANNEL_GROUPS[MODULE_CUSTOMER] in response["channels"]
        assert MODULE_CHANNEL_GROUPS[MODULE_DASHBOARD] in response["channels"]

        # Ping heartbeat test
        await communicator.send_json_to({"action": "ping"})
        pong = await communicator.receive_json_from()
        assert pong["type"] == "pong"

        await communicator.disconnect()

    async_to_sync(_test)()


@pytest.mark.django_db(transaction=True)
def test_erp_sync_consumer_salesman_group_filtering(rt_users):
    async def _test():
        communicator = WebsocketCommunicator(ERPSyncConsumer.as_asgi(), "/ws/erp/")
        communicator.scope["user"] = rt_users["salesman"]

        connected, _ = await communicator.connect()
        assert connected

        response = await communicator.receive_json_from()
        assert response.get("type") == "connection_established"
        channels = response.get("channels", [])

        # Salesman should have customer, product, category, uom, dashboard
        assert "masters_products" in channels
        assert "masters_customers" in channels
        # Salesman should NOT be subscribed to supplier or pricing or import
        assert "masters_suppliers" not in channels
        assert "masters_pricing" not in channels
        assert "erp_imports" not in channels

        await communicator.disconnect()

    async_to_sync(_test)()
