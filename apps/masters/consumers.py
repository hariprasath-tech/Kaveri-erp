"""
WebSocket Consumers for Master Data real-time synchronization.
"""

import asyncio
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.utils import timezone

from apps.masters.permissions import can_view_master


"""
WebSocket Consumers for Enterprise Real-Time Synchronization across all ERP modules.
"""

import asyncio
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.utils import timezone

from apps.core.events import MODULE_CHANNEL_GROUPS, MODULE_ROLES
from apps.masters.permissions import can_view_master, user_roles


class ERPSyncConsumer(AsyncJsonWebsocketConsumer):
    """
    Unified, multiplexed WebSocket consumer for all Kaveri Foods ERP modules.
    Connects both Desktop and Mobile PWA clients.
    Automatically assigns channel groups based on user's authorized role privileges.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.subscribed_groups = set()

    async def connect(self):
        user = self.scope.get("user")
        if not user or not user.is_authenticated:
            await self.close(code=4001)
            return

        roles = await database_sync_to_async(user_roles)(user)
        is_superuser = user.is_superuser

        # 1. Base groups accessible to all authenticated ERP users
        base_modules = ["dashboard", "notification"]
        for mod in base_modules:
            grp = MODULE_CHANNEL_GROUPS.get(mod)
            if grp:
                await self.channel_layer.group_add(grp, self.channel_name)
                self.subscribed_groups.add(grp)

        # Personal user alert channel
        user_grp = f"user_{user.id}"
        await self.channel_layer.group_add(user_grp, self.channel_name)
        self.subscribed_groups.add(user_grp)

        # 2. Role-authorized module groups
        for mod, allowed in MODULE_ROLES.items():
            if is_superuser or (roles & allowed):
                grp = MODULE_CHANNEL_GROUPS.get(mod)
                if grp and grp not in self.subscribed_groups:
                    await self.channel_layer.group_add(grp, self.channel_name)
                    self.subscribed_groups.add(grp)

        await self.accept()

        await self.send_json({
            "type": "connection_established",
            "endpoint": "erp_sync",
            "user": user.username,
            "roles": list(roles),
            "groups": list(self.subscribed_groups),
            "channels": list(self.subscribed_groups),
            "timestamp": timezone.now().isoformat(),
        })

    async def disconnect(self, close_code):
        try:
            for grp in list(self.subscribed_groups):
                await self.channel_layer.group_discard(grp, self.channel_name)
        except (Exception, asyncio.CancelledError):
            pass
        finally:
            self.subscribed_groups.clear()

    async def receive_json(self, content):
        """Handle incoming client requests (e.g. heartbeat ping)."""
        msg_action = content.get("action")
        if msg_action == "ping":
            await self.send_json({
                "type": "pong",
                "timestamp": timezone.now().isoformat(),
            })

    async def erp_event(self, event):
        """Handler for unified 'erp.event' group broadcasts."""
        await self.send_json(event.get("payload", {}))

    async def master_event(self, event):
        """Backward-compatible handler for 'master.event' group broadcasts."""
        await self.send_json(event.get("payload", {}))


class ProductSyncConsumer(AsyncJsonWebsocketConsumer):
    """
    Dedicated pilot endpoint for /ws/masters/products/ maintaining backwards compatibility.
    """

    GROUP_NAME = "masters_products"

    async def connect(self):
        user = self.scope.get("user")
        if not user or not user.is_authenticated:
            await self.close(code=4001)
            return

        authorized = await database_sync_to_async(can_view_master)(user, "product")
        if not authorized:
            await self.close(code=4003)
            return

        await self.channel_layer.group_add(self.GROUP_NAME, self.channel_name)
        await self.accept()

        await self.send_json({
            "type": "connection_established",
            "channel": self.GROUP_NAME,
            "user": user.username,
            "timestamp": timezone.now().isoformat(),
        })

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.GROUP_NAME, self.channel_name)

    async def receive_json(self, content):
        msg_action = content.get("action")
        if msg_action == "ping":
            await self.send_json({
                "type": "pong",
                "timestamp": timezone.now().isoformat(),
            })

    async def erp_event(self, event):
        await self.send_json(event.get("payload", {}))

    async def master_event(self, event):
        await self.send_json(event.get("payload", {}))
