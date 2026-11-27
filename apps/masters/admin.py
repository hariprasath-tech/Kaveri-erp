"""
Django Admin registration for Kaveri Foods Master Data models.
"""

from django.contrib import admin

from apps.masters.models import (
    Customer,
    GSTTaxConfiguration,
    MasterAuditLog,
    Product,
    ProductCategory,
    ProductPrice,
    Supplier,
    Unit,
    UnitConversion,
)


@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "symbol", "measurement_type", "decimal_precision", "is_active")
    list_filter = ("measurement_type", "is_active")
    search_fields = ("code", "name")


@admin.register(UnitConversion)
class UnitConversionAdmin(admin.ModelAdmin):
    list_display = ("from_unit", "conversion_factor", "to_unit", "is_active")
    list_filter = ("is_active",)


@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "parent", "is_active")
    list_filter = ("is_active",)
    search_fields = ("code", "name")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "category", "product_type", "base_uom", "standard_price", "is_active")
    list_filter = ("product_type", "category", "is_active")
    search_fields = ("code", "name", "barcode", "hsn_code")


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "customer_type", "city", "gstin", "credit_limit", "price_tier", "is_active")
    list_filter = ("customer_type", "price_tier", "is_active")
    search_fields = ("code", "name", "phone", "gstin")


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "supplier_type", "city", "gstin", "payment_terms", "is_active")
    list_filter = ("supplier_type", "is_active")
    search_fields = ("code", "name", "phone", "gstin", "pan")


@admin.register(ProductPrice)
class ProductPriceAdmin(admin.ModelAdmin):
    list_display = ("product", "price_type", "customer", "price_tier", "rate", "effective_from", "effective_to", "is_active")
    list_filter = ("price_type", "is_active")
    search_fields = ("product__code", "product__name", "customer__name")


@admin.register(GSTTaxConfiguration)
class GSTTaxConfigurationAdmin(admin.ModelAdmin):
    list_display = ("hsn_code", "description", "gst_rate", "cgst_rate", "sgst_rate", "igst_rate", "state_code", "is_active")
    list_filter = ("is_active",)
    search_fields = ("hsn_code", "description")


@admin.register(MasterAuditLog)
class MasterAuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "user", "action", "module", "record_id", "record_name")
    list_filter = ("action", "module")
    search_fields = ("record_id", "record_name", "user__username")
    readonly_fields = tuple(f.name for f in MasterAuditLog._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False
