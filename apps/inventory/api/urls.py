"""
API v1 routing for Kaveri Foods ERP Inventory module.
"""

from rest_framework.routers import DefaultRouter

from apps.inventory.api.views import (
    BatchViewSet,
    OpeningStockViewSet,
    StockAlertViewSet,
    StockBalanceViewSet,
    StockLedgerViewSet,
    StockMovementViewSet,
    StorageLocationViewSet,
    WarehouseViewSet,
)

router = DefaultRouter()
router.register("warehouses", WarehouseViewSet, basename="warehouse")
router.register("locations", StorageLocationViewSet, basename="location")
router.register("batches", BatchViewSet, basename="batch")
router.register("balances", StockBalanceViewSet, basename="balance")
router.register("ledger", StockLedgerViewSet, basename="ledger")
router.register("opening-stock", OpeningStockViewSet, basename="opening-stock")
router.register("movements", StockMovementViewSet, basename="movement")
router.register("alerts", StockAlertViewSet, basename="alert")

urlpatterns = router.urls
