"""Admin site registration for Dispatch, Logistics & Invoicing models."""

from django.contrib import admin
from apps.dispatch.models import DeliveryChallan, DeliveryChallanItem, TaxInvoice, Transporter


class DeliveryChallanItemInline(admin.TabularInline):
    model = DeliveryChallanItem
    extra = 0
    fields = ("product", "batch", "boxes_count", "quantity_dispatched", "carton_barcode")


@admin.register(Transporter)
class TransporterAdmin(admin.ModelAdmin):
    list_display = ("transporter_code", "agency_name", "gstin", "contact_person", "phone", "is_active")
    search_fields = ("transporter_code", "agency_name", "gstin")
    list_filter = ("is_active",)


@admin.register(DeliveryChallan)
class DeliveryChallanAdmin(admin.ModelAdmin):
    list_display = ("challan_number", "sales_order", "customer", "transporter", "vehicle_number", "dispatch_date", "status")
    list_filter = ("status", "dispatch_date")
    search_fields = ("challan_number", "customer__name", "vehicle_number")
    inlines = [DeliveryChallanItemInline]


@admin.register(TaxInvoice)
class TaxInvoiceAdmin(admin.ModelAdmin):
    list_display = ("invoice_number", "customer", "invoice_date", "total_invoice_amount", "einvoice_status", "payment_status")
    list_filter = ("einvoice_status", "payment_status", "is_interstate", "invoice_date")
    search_fields = ("invoice_number", "customer__name", "irn_hash")
