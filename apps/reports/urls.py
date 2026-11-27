"""URL patterns for Reports, BI & Audit Trails module."""

from django.urls import path
from apps.reports import views

app_name = "reports"

urlpatterns = [
    # Reports Hub
    path("", views.reports_hub, name="hub"),
    # Commercial & Sales
    path("sales-by-sku/", views.report_sales_by_sku, name="sales_by_sku"),
    # Inventory & Aging
    path("stock-ageing/", views.report_stock_ageing, name="stock_ageing"),
    # Manufacturing & Yield
    path("production-yield/", views.report_production_yield, name="production_yield"),
    # Financial Performance & P&L
    path("financials/", views.report_profit_loss, name="financial_summary"),
    path("pnl/", views.report_profit_loss, name="pnl"),
    # Security & Audit Trail
    path("audit-trail/", views.report_audit_trail, name="audit_trail"),
]
