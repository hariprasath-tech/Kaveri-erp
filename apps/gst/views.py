"""
Views for GST & Statutory Compliance module.
Integrates with live GSTTaxConfiguration models and authoritative preview filings.
"""

from django.shortcuts import render
from apps.accounts.decorators import role_required
from apps.core.fixtures import (
    get_einvoice_register_preview,
    get_eway_bills_preview,
    get_gst_dashboard_metrics_preview,
    get_gstr1_summary_preview,
    get_gstr3b_worksheet_preview,
)
from apps.masters.models import GSTTaxConfiguration


@role_required("owner", "accountant")
def gst_dashboard(request):
    """Monthly tax liability, ITC utilization, and return filing schedule."""
    metrics = get_gst_dashboard_metrics_preview()
    live_rates = list(GSTTaxConfiguration.objects.all()[:6]) if GSTTaxConfiguration.objects.exists() else []

    return render(
        request,
        "gst/dashboard.html",
        {
            "title": "GST & Statutory Compliance",
            "active_nav": "gst",
            "is_preview": True,
            "metrics": metrics,
            "live_rates": live_rates,
        },
    )


@role_required("owner", "accountant")
def gstr1_report(request):
    """GSTR-1 Outward Supply Return (Table 4 B2B, Table 7 B2C, Table 12 HSN)."""
    gstr1_data = get_gstr1_summary_preview()

    return render(
        request,
        "gst/gstr1.html",
        {
            "title": "GSTR-1 Outward Supplies Return",
            "active_nav": "gst",
            "is_preview": True,
            "gstr1": gstr1_data,
        },
    )


@role_required("owner", "accountant")
def gstr3b_worksheet(request):
    """GSTR-3B monthly tax computation and cash payment calculation worksheet."""
    gstr3b_data = get_gstr3b_worksheet_preview()

    return render(
        request,
        "gst/gstr3b.html",
        {
            "title": "GSTR-3B Monthly Return Worksheet",
            "active_nav": "gst",
            "is_preview": True,
            "gstr3b": gstr3b_data,
        },
    )


@role_required("admin_desk", "accountant", "owner")
def eway_bill_list(request):
    """E-Way Bill register for outbound consignments with validity tracking."""
    eway_bills = get_eway_bills_preview()
    search_q = request.GET.get("q", "").strip().lower()

    if search_q:
        eway_bills = [
            b for b in eway_bills
            if search_q in b.get("eway_bill_no", "").lower()
            or search_q in b.get("customer_name", "").lower()
            or search_q in b.get("vehicle_no", "").lower()
            or search_q in b.get("invoice_ref", "").lower()
        ]

    return render(
        request,
        "gst/eway_list.html",
        {
            "title": "E-Way Bill Tracking Register",
            "active_nav": "gst",
            "is_preview": True,
            "eway_bills": eway_bills,
            "search_q": search_q,
        },
    )


@role_required("accountant", "owner")
def einvoice_register(request):
    """NIC E-Invoice portal IRN generation and signed QR code register."""
    einvoices = get_einvoice_register_preview()
    search_q = request.GET.get("q", "").strip().lower()

    if search_q:
        einvoices = [
            inv for inv in einvoices
            if search_q in inv.get("invoice_number", "").lower()
            or search_q in inv.get("customer", "").lower()
            or search_q in inv.get("irn", "").lower()
            or search_q in inv.get("gstin", "").lower()
        ]

    return render(
        request,
        "gst/einvoice_list.html",
        {
            "title": "E-Invoice & IRN Lifecycle Register",
            "active_nav": "gst",
            "is_preview": True,
            "einvoices": einvoices,
            "search_q": search_q,
        },
    )
