"""URL patterns for Sales & Commercial Order Booking module."""

from django.urls import path
from apps.sales import views

app_name = "sales"

urlpatterns = [
    # Dashboard
    path("", views.sales_dashboard, name="dashboard"),
    # Sales Orders
    path("orders/", views.sales_order_list, name="order_list"),
    path("orders/new/", views.sales_order_create, name="order_create"),
    path("orders/<int:pk>/", views.sales_order_detail, name="order_detail"),
    path("orders/<int:pk>/approve/", views.sales_order_approve, name="order_approve"),
    # Visual Mobile SKU Catalog
    path("catalog/", views.sales_catalog, name="catalog"),
    # Commissions & Performance
    path("commissions/", views.sales_commissions, name="commissions"),
]
