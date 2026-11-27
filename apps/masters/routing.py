"""
WebSocket URL routing for Master Data.
"""

from django.urls import path

from apps.masters.consumers import ERPSyncConsumer, ProductSyncConsumer

websocket_urlpatterns = [
    path("ws/erp/", ERPSyncConsumer.as_asgi()),
    path("ws/masters/products/", ProductSyncConsumer.as_asgi()),
]
