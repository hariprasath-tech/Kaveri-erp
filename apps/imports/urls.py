"""
URL routing for Kaveri Foods ERP Universal Data Import Center.
"""

from django.urls import path

from apps.imports import views

app_name = "imports"

urlpatterns = [
    # Dashboard & History
    path("", views.import_dashboard_view, name="dashboard"),
    # Step 1: Upload
    path("upload/", views.import_upload_view, name="upload"),
    # Step 2: Mapping
    path("<uuid:job_uuid>/mapping/", views.import_mapping_view, name="mapping"),
    # Step 3 & 4: Preview & Duplicate Policy
    path("<uuid:job_uuid>/preview/", views.import_preview_view, name="preview"),
    # Step 5: Execute
    path("<uuid:job_uuid>/execute/", views.import_execute_view, name="execute"),
    # Step 6: Final Summary Report
    path("<uuid:job_uuid>/report/", views.import_report_view, name="report"),
    # Error Report & Rollback
    path("<uuid:job_uuid>/errors/", views.download_error_report_view, name="errors"),
    path("<uuid:job_uuid>/rollback/", views.import_rollback_view, name="rollback"),
    # Template Downloads
    path(
        "templates/<str:category_id>/",
        views.download_excel_template_view,
        name="template_excel",
    ),
    path(
        "templates/<str:category_id>/csv/",
        views.download_csv_template_view,
        name="template_csv",
    ),
]
