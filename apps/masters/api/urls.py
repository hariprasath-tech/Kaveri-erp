"""
DRF URL routing for Master Data.
"""

from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.masters.api.views import (
    CustomerViewSet,
    DashboardMetricsAPIView,
    GSTTaxConfigurationViewSet,
    ProductCategoryViewSet,
    ProductPriceViewSet,
    ProductViewSet,
    SupplierViewSet,
    UnitViewSet,
)

app_name = "masters_api"

router = DefaultRouter()
router.register(r"products", ProductViewSet, basename="product")
router.register(r"categories", ProductCategoryViewSet, basename="category")
router.register(r"units", UnitViewSet, basename="unit")
router.register(r"customers", CustomerViewSet, basename="customer")
router.register(r"suppliers", SupplierViewSet, basename="supplier")
router.register(r"pricing", ProductPriceViewSet, basename="pricing")
router.register(r"gst", GSTTaxConfigurationViewSet, basename="gst")

urlpatterns = [
    path("dashboard/metrics/", DashboardMetricsAPIView.as_view(), name="dashboard_metrics"),
    *router.urls,
]
