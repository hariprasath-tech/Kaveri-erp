"""
Tests for F3.2 Batch 5 Views:
- Module 9: Finance & Accounting (/finance/) — 8 routes
- Module 10: GST & Tax Compliance (/gst/) — 5 routes
- Module 12: Reports, BI & Audit Trails (/reports/) — 6 routes

Verifies contract compliance, role authorization, filtering, search, and preview integrity.
"""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client

User = get_user_model()


@pytest.fixture
def users_and_roles(db):
    """Sets up standard role users for testing authorization."""
    roles = ["owner", "admin_desk", "salesman", "production", "accountant"]
    created_users = {}
    for r in roles:
        group, _ = Group.objects.get_or_create(name=r)
        user, _ = User.objects.get_or_create(
            username=f"test_b5_{r}",
            defaults={"email": f"{r}@kaverifoods.local", "is_active": True},
        )
        user.set_password("TestPass@123")
        user.save()
        user.groups.add(group)
        created_users[r] = user
    return created_users


# ==========================================
# MODULE 9: FINANCE & ACCOUNTING TESTS (8 Routes)
# ==========================================

@pytest.mark.django_db
def test_finance_dashboard_access(users_and_roles):
    """Finance dashboard accessible to accountant/owner, denied to production."""
    client = Client()

    client.force_login(users_and_roles["accountant"])
    res = client.get("/finance/")
    assert res.status_code == 200
    assert "Finance &amp; Accounting Hub" in res.content.decode() or "Finance & Accounting Hub" in res.content.decode()

    client.force_login(users_and_roles["owner"])
    res = client.get("/finance/")
    assert res.status_code == 200

    client.force_login(users_and_roles["production"])
    res = client.get("/finance/")
    assert res.status_code == 403


@pytest.mark.django_db
def test_finance_chart_of_accounts(users_and_roles):
    """Chart of Accounts displays hierarchy and supports text search."""
    client = Client()
    client.force_login(users_and_roles["accountant"])

    res = client.get("/finance/coa/")
    assert res.status_code == 200
    assert "Chart of Accounts" in res.content.decode()
    assert "Assets (1000s)" in res.content.decode()
    assert "1110" in res.content.decode()

    # Search filter
    res_search = client.get("/finance/coa/?q=Bank")
    assert res_search.status_code == 200
    assert "Bank" in res_search.content.decode()


@pytest.mark.django_db
def test_finance_daybook_and_filter(users_and_roles):
    """General Ledger daybook supports voucher type filtering and query."""
    client = Client()
    client.force_login(users_and_roles["accountant"])

    res = client.get("/finance/daybook/")
    assert res.status_code == 200
    assert "General Ledger" in res.content.decode()

    # Filter by voucher type
    res_vtype = client.get("/finance/daybook/?voucher_type=RECEIPT")
    assert res_vtype.status_code == 200
    assert "RECEIPT" in res_vtype.content.decode()

    # Query search
    res_q = client.get("/finance/daybook/?q=Annapoorna")
    assert res_q.status_code == 200
    assert "Annapoorna" in res_q.content.decode()


@pytest.mark.django_db
def test_finance_receivables_and_payables(users_and_roles):
    """Accounts receivable and payable schedules with aging analysis."""
    client = Client()
    client.force_login(users_and_roles["accountant"])

    # Receivables
    res_ar = client.get("/finance/receivables/")
    assert res_ar.status_code == 200
    assert "Accounts Receivable" in res_ar.content.decode()
    assert "Annapoorna Supermarket" in res_ar.content.decode()

    # Search receivables
    res_ar_search = client.get("/finance/receivables/?q=Krishna")
    assert res_ar_search.status_code == 200
    assert "Sri Krishna Sweets" in res_ar_search.content.decode()

    # Payables
    res_ap = client.get("/finance/payables/")
    assert res_ap.status_code == 200
    assert "Accounts Payable" in res_ap.content.decode()
    assert "Sri Murugan Modern Rice" in res_ap.content.decode() or "Salem Groundnut Oil" in res_ap.content.decode()


@pytest.mark.django_db
def test_finance_payments_and_create(users_and_roles):
    """Payment vouchers list, creation GET, and simulated POST."""
    client = Client()
    client.force_login(users_and_roles["accountant"])

    # List
    res_list = client.get("/finance/payments/")
    assert res_list.status_code == 200
    assert "Payment &amp; Receipt Vouchers" in res_list.content.decode() or "Payment & Receipt Vouchers" in res_list.content.decode()

    # Create GET
    res_form = client.get("/finance/payments/new/")
    assert res_form.status_code == 200
    assert "Record Financial Voucher" in res_form.content.decode()

    # Create POST
    res_post = client.post("/finance/payments/new/", {
        "voucher_type": "PAYMENT",
        "counterparty": "Salem Groundnut Oil Processors",
        "amount": "45000.00",
        "reference_no": "UTR-SBIN-99410294",
        "remarks": "Part settlement of Oil invoice",
    })
    assert res_post.status_code == 302
    assert res_post.url == "/finance/payments/"


@pytest.mark.django_db
def test_finance_bank_reconciliation(users_and_roles):
    """Bank statement reconciliation view."""
    client = Client()
    client.force_login(users_and_roles["accountant"])

    res = client.get("/finance/reconcile/")
    assert res.status_code == 200
    assert "Reconciliation" in res.content.decode()
    assert "State Bank of India" in res.content.decode()


# ==========================================
# MODULE 10: GST & STATUTORY COMPLIANCE TESTS (5 Routes)
# ==========================================

@pytest.mark.django_db
def test_gst_dashboard_access(users_and_roles):
    """GST dashboard access allowed for accountant/owner, denied for salesman."""
    client = Client()

    client.force_login(users_and_roles["accountant"])
    res = client.get("/gst/")
    assert res.status_code == 200
    assert "GST &amp; Statutory Compliance" in res.content.decode() or "GST & Statutory Compliance" in res.content.decode()
    assert "33AAAAK1234A1Z5" in res.content.decode()

    client.force_login(users_and_roles["salesman"])
    res = client.get("/gst/")
    assert res.status_code == 403


@pytest.mark.django_db
def test_gstr1_report_view(users_and_roles):
    """GSTR-1 Outward Supplies return summary tables."""
    client = Client()
    client.force_login(users_and_roles["accountant"])

    res = client.get("/gst/gstr1/")
    assert res.status_code == 200
    assert "GSTR-1 Outward Supplies" in res.content.decode()
    assert "Table 4" in res.content.decode()
    assert "Table 7" in res.content.decode()
    assert "Table 12" in res.content.decode()


@pytest.mark.django_db
def test_gstr3b_worksheet_view(users_and_roles):
    """GSTR-3B tax computation and cash payment worksheet."""
    client = Client()
    client.force_login(users_and_roles["accountant"])

    res = client.get("/gst/gstr3b/")
    assert res.status_code == 200
    assert "GSTR-3B Return Worksheet" in res.content.decode()
    assert "Section 3.1" in res.content.decode()
    assert "Section 6.1" in res.content.decode()


@pytest.mark.django_db
def test_eway_bill_register_and_search(users_and_roles):
    """E-Way bill tracking register with search filtering."""
    client = Client()
    client.force_login(users_and_roles["admin_desk"])

    res = client.get("/gst/eway/")
    assert res.status_code == 200
    assert "E-Way Bill Tracking Register" in res.content.decode()
    assert "111829104829" in res.content.decode()

    # Search filter
    res_search = client.get("/gst/eway/?q=Madurai")
    assert res_search.status_code == 200
    assert "Annapoorna Supermarket" in res_search.content.decode()


@pytest.mark.django_db
def test_einvoice_register_and_search(users_and_roles):
    """E-Invoice IRN lifecycle register with search filtering."""
    client = Client()
    client.force_login(users_and_roles["accountant"])

    res = client.get("/gst/einvoice/")
    assert res.status_code == 200
    assert "E-Invoice &amp; IRN Register" in res.content.decode() or "E-Invoice & IRN Register" in res.content.decode()
    assert "INV-2026-0881" in res.content.decode()

    # Search filter
    res_search = client.get("/gst/einvoice/?q=Ganga")
    assert res_search.status_code == 200
    assert "Ganga Retail Chains" in res_search.content.decode()


# ==========================================
# MODULE 12: REPORTS & AUDIT TRAILS TESTS (6 Routes)
# ==========================================

@pytest.mark.django_db
def test_reports_hub_access(users_and_roles):
    """Reports hub accessible to owner/admin_desk/accountant."""
    client = Client()

    client.force_login(users_and_roles["owner"])
    res = client.get("/reports/")
    assert res.status_code == 200
    assert "Business Intelligence &amp; Reports" in res.content.decode() or "Business Intelligence & Reports" in res.content.decode()

    client.force_login(users_and_roles["salesman"])
    res = client.get("/reports/")
    assert res.status_code == 403


@pytest.mark.django_db
def test_report_sales_by_sku(users_and_roles):
    """Sales volume and revenue by SKU report."""
    client = Client()
    client.force_login(users_and_roles["owner"])

    res = client.get("/reports/sales-by-sku/")
    assert res.status_code == 200
    assert "Sales by SKU Analytics" in res.content.decode()
    assert "FG-MRK-200G" in res.content.decode()
    assert "Traditional Butter Murukku" in res.content.decode()


@pytest.mark.django_db
def test_report_stock_ageing(users_and_roles):
    """Stock ageing and FIFO shelf life report."""
    client = Client()
    client.force_login(users_and_roles["production"])

    res = client.get("/reports/stock-ageing/")
    assert res.status_code == 200
    assert "Stock Ageing &amp; Expiry" in res.content.decode() or "Stock Ageing & Expiry" in res.content.decode()
    assert "Central Finished Goods Depot" in res.content.decode()


@pytest.mark.django_db
def test_report_yield_variance(users_and_roles):
    """Production recipe theoretical vs actual yield variance."""
    client = Client()
    client.force_login(users_and_roles["production"])

    res = client.get("/reports/production-yield/")
    assert res.status_code == 200
    assert "Yield &amp; Scrap Variance" in res.content.decode() or "Yield & Scrap Variance" in res.content.decode()
    assert "RUN-2026-0501" in res.content.decode()


@pytest.mark.django_db
def test_report_profit_and_loss(users_and_roles):
    """Operational P&L and contribution margin breakdown."""
    client = Client()
    client.force_login(users_and_roles["accountant"])

    res = client.get("/reports/pnl/")
    assert res.status_code == 200
    assert "Operational Profit &amp; Loss" in res.content.decode() or "Operational Profit & Loss" in res.content.decode()
    assert "Cost of Goods Sold (COGS)" in res.content.decode()
    assert "Operating EBITDA" in res.content.decode()

    # Also test /reports/financials/
    res_fin = client.get("/reports/financials/")
    assert res_fin.status_code == 200


@pytest.mark.django_db
def test_report_audit_trail(users_and_roles):
    """Security and transaction immutable audit trail."""
    client = Client()
    client.force_login(users_and_roles["owner"])

    res = client.get("/reports/audit-trail/")
    assert res.status_code == 200
    assert "Security &amp; Audit Trail" in res.content.decode() or "Security & Audit Trail" in res.content.decode()
    assert "AUTH_SUCCESS" in res.content.decode()
    assert "admin_desk" in res.content.decode()
