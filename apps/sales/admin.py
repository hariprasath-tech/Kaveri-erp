"""Admin site registration for Sales & Commercial Order Booking models."""

from django.contrib import admin
from apps.sales.models import SalesCommission, SalesmanBeatSchedule, SalesOrder, SalesOrderItem


class SalesOrderItemInline(admin.TabularInline):
    model = SalesOrderItem
    extra = 0
    fields = ("product", "ordered_quantity", "allocated_quantity", "dispatched_quantity", "unit_price", "gst_rate", "line_total")


@admin.register(SalesOrder)
class SalesOrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "customer", "salesman", "status", "order_date", "total_amount", "credit_check_passed")
    list_filter = ("status", "credit_check_passed", "order_date")
    search_fields = ("order_number", "customer__name", "salesman__username")
    inlines = [SalesOrderItemInline]


@admin.register(SalesmanBeatSchedule)
class SalesmanBeatScheduleAdmin(admin.ModelAdmin):
    list_display = ("beat_name", "salesman", "customer", "visit_day", "sequence_order", "is_active")
    list_filter = ("visit_day", "is_active")
    search_fields = ("beat_name", "customer__name", "salesman__username")


@admin.register(SalesCommission)
class SalesCommissionAdmin(admin.ModelAdmin):
    list_display = ("salesman", "period_month", "target_amount", "achieved_amount", "commission_rate_pct", "commission_earned", "status")
    list_filter = ("status", "period_month")
    search_fields = ("salesman__username",)
