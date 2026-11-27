"""
Role and Group setup utilities for Kaveri Foods ERP.
Standard 5 roles:
- salesman: Sales order creation and customer views
- admin_desk: Verification, approval, GST invoices, dispatch, payments
- production: Receipts, issues, batch runs, output, variance
- accountant: Read-only reports, audit ledger, exports
- owner: Executive dashboard, metrics, read-only
"""

from django.contrib.auth.models import Group

ROLES = [
    "salesman",
    "admin_desk",
    "production",
    "accountant",
    "owner",
]


def ensure_roles_exist():
    """Idempotently creates all standard ERP groups."""
    groups = {}
    for role in ROLES:
        group, _ = Group.objects.get_or_create(name=role)
        groups[role] = group
    return groups
