"""
Views for Reports, Business Intelligence & Audit Trails module.
Provides executive summaries, operational yield variance, inventory ageing, and transaction audit trails.
"""

from django.shortcuts import render
from apps.accounts.decorators import role_required
from apps.core.fixtures import (
    get_audit_trail_preview,
    get_financial_profit_loss_preview,
    get_production_yield_variance_report_preview,
    get_reports_directory_preview,
    get_sales_by_sku_report_preview,
    get_stock_ageing_report_preview,
)
from apps.inventory.models import StockLedger
from apps.masters.models import MasterAuditLog


@role_required("owner", "accountant", "admin_desk")
def reports_hub(request):
    """Centralized business intelligence and reports directory."""
    directory = get_reports_directory_preview()

    return render(
        request,
        "reports/hub.html",
        {
            "title": "Business Intelligence & Reports Hub",
            "active_nav": "reports",
            "is_preview": True,
            "directory": directory,
        },
    )


@role_required("owner", "admin_desk", "accountant")
def report_sales_by_sku(request):
    """Product-wise volume, revenue, and gross contribution margin analysis."""
    report_data = get_sales_by_sku_report_preview()

    return render(
        request,
        "reports/sales_by_sku.html",
        {
            "title": "Sales Volume & Revenue by SKU",
            "active_nav": "reports",
            "is_preview": True,
            "report": report_data,
        },
    )


@role_required("owner", "production", "accountant")
def report_stock_ageing(request):
    """FIFO inventory aging analysis with shelf life and expiry risk tracking."""
    report_data = get_stock_ageing_report_preview()

    return render(
        request,
        "reports/stock_ageing.html",
        {
            "title": "FIFO Stock Ageing & Expiry Analysis",
            "active_nav": "reports",
            "is_preview": True,
            "report": report_data,
        },
    )


@role_required("owner", "production")
def report_production_yield(request):
    """Manufacturing batch recipe theoretical vs actual yield variance analysis."""
    report_data = get_production_yield_variance_report_preview()

    return render(
        request,
        "reports/yield_variance.html",
        {
            "title": "Production Yield & Scrap Variance",
            "active_nav": "reports",
            "is_preview": True,
            "report": report_data,
        },
    )


@role_required("owner", "accountant")
def report_profit_loss(request):
    """Operational Profit & Loss statement with COGS and EBITDA margin breakdown."""
    report_data = get_financial_profit_loss_preview()

    return render(
        request,
        "reports/financial_summary.html",
        {
            "title": "Operational P&L & Contribution Margin",
            "active_nav": "reports",
            "is_preview": True,
            "pnl": report_data,
        },
    )


@role_required("owner", "accountant")
def report_audit_trail(request):
    """Security and transaction audit trail log."""
    logs = get_audit_trail_preview()
    live_stock_ledger_count = StockLedger.objects.count() if StockLedger.objects.exists() else 0
    live_master_audit_count = MasterAuditLog.objects.count() if MasterAuditLog.objects.exists() else 0

    return render(
        request,
        "reports/audit_trail.html",
        {
            "title": "Security & Transaction Audit Trail",
            "active_nav": "audit",
            "is_preview": True,
            "audit_logs": logs,
            "live_stock_ledger_count": live_stock_ledger_count,
            "live_master_audit_count": live_master_audit_count,
        },
    )
