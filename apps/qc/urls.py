"""URL patterns for Quality Control & Lab Testing module."""

from django.urls import path
from apps.qc import views

app_name = "qc"

urlpatterns = [
    # Dashboard
    path("", views.qc_dashboard, name="dashboard"),
    # Inward Inspections
    path("inward/", views.qc_inward_list, name="inward_list"),
    path("inward/<int:pk>/test/", views.qc_inward_test, name="inward_test"),
    # In-Process Line Tests
    path("inprocess/", views.qc_inprocess_list, name="inprocess_list"),
    # Finished Goods QC Release Certificates
    path("finished/", views.qc_finished_list, name="finished_list"),
    # Quarantine Register
    path("quarantine/", views.qc_quarantine_list, name="quarantine_list"),
]
