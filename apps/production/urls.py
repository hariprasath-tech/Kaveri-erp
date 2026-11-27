"""URL patterns for Production Planning & Manufacturing module."""

from django.urls import path
from apps.production import views

app_name = "production"

urlpatterns = [
    # Dashboard
    path("", views.production_dashboard, name="dashboard"),
    # Bill of Materials (BOM) & Recipes
    path("bom/", views.bom_list, name="bom_list"),
    path("bom/new/", views.bom_create, name="bom_create"),
    path("bom/<int:pk>/", views.bom_detail, name="bom_detail"),
    # Manufacturing Batch Runs
    path("runs/", views.production_run_list, name="run_list"),
    path("runs/new/", views.production_run_create, name="run_create"),
    path("runs/<int:pk>/", views.production_run_detail, name="run_detail"),
    path("runs/<int:pk>/output/", views.production_run_output, name="run_output"),
    # Floor Raw Material Requisitions
    path("requisitions/", views.material_requisition_list, name="requisition_list"),
]
