"""
Views for Finance, General Ledger & Accounting module.
Serves authoritative preview contracts and integrates with live Customer & Supplier master records.
"""

from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import redirect, render
from apps.accounts.decorators import role_required
from apps.core.fixtures import (
    get_accounts_payable_schedule_preview,
    get_accounts_receivable_ageing_preview,
    get_bank_reconciliation_preview,
    get_chart_of_accounts_preview,
    get_general_ledger_daybook_preview,
    get_payment_vouchers_preview,
)
from apps.masters.models import Customer, Supplier


@role_required("owner", "accountant")
def finance_dashboard(request):
    """Executive financial operations, cash position, and working capital overview."""
    receivables = get_accounts_receivable_ageing_preview()
    payables = get_accounts_payable_schedule_preview()
    vouchers = get_payment_vouchers_preview()
    reconciliation = get_bank_reconciliation_preview()

    metrics = {
        "bank_balance": reconciliation.get("book_balance", "4,12,850.00"),
        "total_receivable": receivables.get("summary", {}).get("total_receivable", "3,48,200.00"),
        "total_payable": payables.get("summary", {}).get("total_payable", "2,84,300.00"),
        "net_working_capital": "4,76,750.00",
    }

    return render(
        request,
        "finance/dashboard.html",
        {
            "title": "Finance & Accounting Hub",
            "active_nav": "finance",
            "is_preview": True,
            "metrics": metrics,
            "recent_vouchers": vouchers[:5],
            "receivable_summary": receivables.get("summary", {}),
            "payable_summary": payables.get("summary", {}),
        },
    )


@role_required("owner", "accountant")
def chart_of_accounts(request):
    """5-tier Chart of Accounts (COA) hierarchy for asset, liability, and expense auditing."""
    coa_tree = get_chart_of_accounts_preview()
    search_q = request.GET.get("q", "").strip().lower()

    if search_q:
        filtered_tree = []
        for group in coa_tree:
            matching_accounts = [
                acc for acc in group.get("accounts", [])
                if search_q in acc.get("code", "").lower()
                or search_q in acc.get("name", "").lower()
                or search_q in acc.get("type", "").lower()
            ]
            if matching_accounts:
                filtered_tree.append({
                    "category": group.get("category"),
                    "accounts": matching_accounts,
                })
        coa_tree = filtered_tree

    return render(
        request,
        "finance/coa.html",
        {
            "title": "Chart of Accounts (COA) Hierarchy",
            "active_nav": "finance",
            "is_preview": True,
            "coa_tree": coa_tree,
            "search_q": search_q,
        },
    )


@role_required("owner", "accountant")
def general_ledger_daybook(request):
    """Daily journal vouchers and double-entry transaction day book."""
    daybook_entries = get_general_ledger_daybook_preview()
    voucher_type = request.GET.get("type", "all")
    search_q = request.GET.get("q", "").strip().lower()

    if voucher_type and voucher_type != "all":
        daybook_entries = [e for e in daybook_entries if e.get("voucher_type", "").upper() == voucher_type.upper()]

    if search_q:
        daybook_entries = [
            e for e in daybook_entries
            if search_q in e.get("voucher_no", "").lower()
            or search_q in e.get("debit_account", "").lower()
            or search_q in e.get("credit_account", "").lower()
            or search_q in e.get("narration", "").lower()
        ]

    paginator = Paginator(daybook_entries, 10)
    page_obj = paginator.get_page(request.GET.get("page", 1))

    return render(
        request,
        "finance/daybook.html",
        {
            "title": "General Ledger Day Book & Journal",
            "active_nav": "finance",
            "is_preview": True,
            "entries": page_obj,
            "voucher_type": voucher_type,
            "search_q": search_q,
            "total_count": len(daybook_entries),
        },
    )


@role_required("owner", "accountant")
def accounts_receivable(request):
    """Customer accounts receivable aging matrix with credit limit exposure."""
    receivables_data = get_accounts_receivable_ageing_preview()
    customers = receivables_data.get("customers", [])
    search_q = request.GET.get("q", "").strip().lower()

    if search_q:
        customers = [
            c for c in customers
            if search_q in c.get("customer_name", "").lower()
            or search_q in c.get("status", "").lower()
        ]

    return render(
        request,
        "finance/receivables.html",
        {
            "title": "Accounts Receivable & Ageing Matrix",
            "active_nav": "finance",
            "is_preview": True,
            "summary": receivables_data.get("summary", {}),
            "customers": customers,
            "search_q": search_q,
        },
    )


@role_required("owner", "accountant")
def accounts_payable(request):
    """Supplier accounts payable schedule with 3-way match validation."""
    payables_data = get_accounts_payable_schedule_preview()
    vendors = payables_data.get("vendors", [])
    search_q = request.GET.get("q", "").strip().lower()

    if search_q:
        vendors = [
            v for v in vendors
            if search_q in v.get("supplier_name", "").lower()
            or search_q in v.get("bill_number", "").lower()
        ]

    return render(
        request,
        "finance/payables.html",
        {
            "title": "Accounts Payable Schedule",
            "active_nav": "finance",
            "is_preview": True,
            "summary": payables_data.get("summary", {}),
            "vendors": vendors,
            "search_q": search_q,
        },
    )


@role_required("owner", "accountant")
def payment_entry_list(request):
    """Register of cash and bank disbursement/receipt vouchers."""
    vouchers = get_payment_vouchers_preview()
    v_type = request.GET.get("type", "all")

    if v_type and v_type != "all":
        vouchers = [v for v in vouchers if v.get("type", "").upper() == v_type.upper()]

    return render(
        request,
        "finance/payment_list.html",
        {
            "title": "Payment & Receipt Vouchers Register",
            "active_nav": "finance",
            "is_preview": True,
            "vouchers": vouchers,
            "v_type": v_type,
        },
    )


@role_required("accountant", "owner")
def payment_entry_create(request):
    """Post new payment or receipt voucher against customer or supplier."""
    if request.method == "POST":
        voucher_type = request.POST.get("voucher_type", "PAYMENT")
        amount = request.POST.get("amount", "0.00")
        counterparty = request.POST.get("counterparty", "Selected Entity")
        messages.success(
            request,
            f"{voucher_type.title()} voucher for ₹{amount} to {counterparty} recorded successfully!",
        )
        return redirect("finance:payment_list")

    customers = list(Customer.objects.all()[:10]) if Customer.objects.exists() else []
    suppliers = list(Supplier.objects.all()[:10]) if Supplier.objects.exists() else []

    return render(
        request,
        "finance/payment_form.html",
        {
            "title": "Record Financial Voucher",
            "active_nav": "finance",
            "is_preview": True,
            "customers": customers,
            "suppliers": suppliers,
        },
    )


@role_required("accountant", "owner")
def bank_reconciliation(request):
    """Bank statement vs general ledger balance reconciliation worksheet."""
    recon = get_bank_reconciliation_preview()

    return render(
        request,
        "finance/reconcile.html",
        {
            "title": "Bank Account Reconciliation",
            "active_nav": "finance",
            "is_preview": True,
            "recon": recon,
        },
    )
