"""URL patterns for Procurement & Vendor Management module."""

from django.urls import path
from apps.procurement import views

app_name = "procurement"

urlpatterns = [
    # Dashboard
    path("", views.procurement_dashboard, name="dashboard"),
    # Purchase Orders
    path("orders/", views.purchase_order_list, name="po_list"),
    path("orders/new/", views.purchase_order_create, name="po_create"),
    path("orders/<int:pk>/", views.purchase_order_detail, name="po_detail"),
    path("orders/<int:pk>/edit/", views.purchase_order_edit, name="po_edit"),
    path("orders/<int:pk>/approve/", views.purchase_order_approve, name="po_approve"),
    # Goods Receipt Notes (GRN)
    path("receipts/", views.goods_receipt_list, name="grn_list"),
    path("receipts/new/", views.goods_receipt_create, name="grn_create"),
    path("receipts/<int:pk>/", views.goods_receipt_detail, name="grn_detail"),
    # Vendor Commercial Invoices / 3-Way Match
    path("bills/", views.purchase_invoice_list, name="bill_list"),
    path("bills/new/", views.purchase_invoice_create, name="bill_create"),
]
