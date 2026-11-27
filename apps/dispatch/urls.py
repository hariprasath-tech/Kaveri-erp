"""URL patterns for Dispatch, Logistics & Invoicing module."""

from django.urls import path
from apps.dispatch import views

app_name = "dispatch"

urlpatterns = [
    # Dashboard
    path("", views.dispatch_dashboard, name="dashboard"),
    # Staging & Scanning
    path("staging/", views.dispatch_staging_list, name="staging_list"),
    # Delivery Challans
    path("challans/", views.delivery_challan_list, name="challan_list"),
    path("challans/new/", views.delivery_challan_create, name="challan_create"),
    path("challans/<int:pk>/", views.delivery_challan_detail, name="challan_detail"),
    # GST Tax Invoices
    path("invoices/", views.tax_invoice_list, name="invoice_list"),
    path("invoices/<int:pk>/", views.tax_invoice_detail, name="invoice_detail"),
    # Transporters Directory
    path("transporters/", views.transporter_list, name="transporter_list"),
]
