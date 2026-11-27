"""URL patterns for Finance, General Ledger & Accounting module."""

from django.urls import path
from apps.finance import views

app_name = "finance"

urlpatterns = [
    # Dashboard
    path("", views.finance_dashboard, name="dashboard"),
    # Chart of Accounts
    path("coa/", views.chart_of_accounts, name="coa"),
    # General Ledger Daybook
    path("daybook/", views.general_ledger_daybook, name="daybook"),
    # Accounts Receivable
    path("receivables/", views.accounts_receivable, name="receivables"),
    # Accounts Payable
    path("payables/", views.accounts_payable, name="payables"),
    # Payments & Receipts
    path("payments/", views.payment_entry_list, name="payment_list"),
    path("payments/new/", views.payment_entry_create, name="payment_create"),
    # Bank Reconciliation
    path("reconcile/", views.bank_reconciliation, name="reconcile"),
]
