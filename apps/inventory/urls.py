"""
URL configuration for Kaveri Foods ERP Inventory Management.
"""

from django.urls import path

from apps.inventory import views

app_name = "inventory"

urlpatterns = [
    # Dashboard & Stock Balances
    path("", views.inventory_dashboard, name="dashboard"),
    path("overview/", views.stock_overview, name="stock_overview"),
    path("ledger/", views.stock_ledger_list, name="stock_ledger_list"),
    # Warehouses & Locations
    path("warehouses/", views.warehouse_list, name="warehouse_list"),
    path("warehouses/new/", views.warehouse_create, name="warehouse_create"),
    path("warehouses/<int:pk>/edit/", views.warehouse_edit, name="warehouse_edit"),
    path("locations/", views.location_list, name="location_list"),
    path("locations/new/", views.location_create, name="location_create"),
    path("locations/<int:pk>/edit/", views.location_edit, name="location_edit"),
    # Opening Stock
    path("opening-stock/", views.opening_stock_list, name="opening_stock_list"),
    path("opening-stock/new/", views.opening_stock_create, name="opening_stock_create"),
    path("opening-stock/<int:pk>/approve/", views.opening_stock_approve, name="opening_stock_approve"),
    # Stock Movements
    path("movements/", views.movement_list, name="movement_list"),
    path("movements/new/<str:movement_type>/", views.movement_create, name="movement_create"),
    path("movements/<int:pk>/approve/", views.movement_approve, name="movement_approve"),
    # Stock Adjustments
    path("adjustments/", views.adjustment_list, name="adjustment_list"),
    path("adjustments/new/", views.adjustment_create, name="adjustment_create"),
    # Batches & Expiry (FIFO)
    path("batches/", views.batch_list, name="batch_list"),
    # Alerts
    path("alerts/", views.alert_list, name="alert_list"),
    path("alerts/<int:pk>/resolve/", views.alert_resolve, name="alert_resolve"),
    # Exports
    path("export/overview/<str:format>/", views.export_stock_overview, name="export_stock_overview"),
    path("export/ledger/<str:format>/", views.export_stock_ledger, name="export_stock_ledger"),
]
