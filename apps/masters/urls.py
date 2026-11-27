"""
URL Configuration for Kaveri Foods Master Data Management module.
"""

from django.urls import path

from apps.masters import views

app_name = "masters"

urlpatterns = [
    path("", views.masters_dashboard_view, name="dashboard"),
    # Categories
    path("categories/", views.category_list_view, name="category_list"),
    path("categories/new/", views.category_create_view, name="category_create"),
    path("categories/<int:pk>/edit/", views.category_edit_view, name="category_edit"),
    path("categories/<int:pk>/toggle/", views.category_toggle_active_view, name="category_toggle"),
    # Units of Measurement (UOM)
    path("uom/", views.uom_list_view, name="uom_list"),
    path("uom/new/", views.uom_create_view, name="uom_create"),
    path("uom/<int:pk>/edit/", views.uom_edit_view, name="uom_edit"),
    path("uom/conversions/new/", views.uom_conversion_create_view, name="uom_conversion_create"),
    # Products
    path("products/", views.product_list_view, name="product_list"),
    path("products/new/", views.product_create_view, name="product_create"),
    path("products/<int:pk>/", views.product_detail_view, name="product_detail"),
    path("products/<int:pk>/edit/", views.product_edit_view, name="product_edit"),
    path("products/<int:pk>/toggle/", views.product_toggle_active_view, name="product_toggle"),
    # Customers
    path("customers/", views.customer_list_view, name="customer_list"),
    path("customers/new/", views.customer_create_view, name="customer_create"),
    path("customers/<int:pk>/", views.customer_detail_view, name="customer_detail"),
    path("customers/<int:pk>/edit/", views.customer_edit_view, name="customer_edit"),
    path("customers/<int:pk>/toggle/", views.customer_toggle_active_view, name="customer_toggle"),
    # Suppliers
    path("suppliers/", views.supplier_list_view, name="supplier_list"),
    path("suppliers/new/", views.supplier_create_view, name="supplier_create"),
    path("suppliers/<int:pk>/", views.supplier_detail_view, name="supplier_detail"),
    path("suppliers/<int:pk>/edit/", views.supplier_edit_view, name="supplier_edit"),
    path("suppliers/<int:pk>/toggle/", views.supplier_toggle_active_view, name="supplier_toggle"),
    # Product Pricing
    path("pricing/", views.pricing_list_view, name="pricing_list"),
    path("pricing/new/", views.pricing_create_view, name="pricing_create"),
    path("pricing/<int:pk>/edit/", views.pricing_edit_view, name="pricing_edit"),
    # GST Tax Configuration
    path("gst/", views.gst_list_view, name="gst_list"),
    path("gst/new/", views.gst_create_view, name="gst_create"),
    path("gst/<int:pk>/edit/", views.gst_edit_view, name="gst_edit"),
    # Audit Trail
    path("audit/", views.audit_log_list_view, name="audit_list"),
    # Master Exports
    path("export/<str:module>/<str:fmt>/", views.master_export_view, name="export"),
]
