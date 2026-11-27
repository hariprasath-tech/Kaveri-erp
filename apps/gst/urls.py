"""URL patterns for GST & Statutory Compliance module."""

from django.urls import path
from apps.gst import views

app_name = "gst"

urlpatterns = [
    # Dashboard
    path("", views.gst_dashboard, name="dashboard"),
    # Returns & Summaries
    path("gstr1/", views.gstr1_report, name="gstr1"),
    path("gstr3b/", views.gstr3b_worksheet, name="gstr3b"),
    # E-Way Bills & E-Invoicing
    path("eway/", views.eway_bill_list, name="eway_list"),
    path("einvoice/", views.einvoice_register, name="einvoice_list"),
    path("einvoice/register/", views.einvoice_register, name="einvoice_register"),
]
