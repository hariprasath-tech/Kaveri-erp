"""
Tests for F3.2 Role Dashboards and 14-Module Navigation.
Validates:
- 4 Role Dashboards (Executive, Salesman, Plant Supervisor, Financial Auditor)
- Role-based dispatching in role_landing
- Preview fixtures isolation and Decimal formatting
- Access control and PermissionDenied for unauthorized roles
- Sidebar navigation integrity and template rendering
"""

from decimal import Decimal
import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client

from apps.accounts.groups import ensure_roles_exist
from apps.core import fixtures

User = get_user_model()


@pytest.fixture(autouse=True)
def setup_roles(db):
    """Ensure standard roles exist for all tests."""
    ensure_roles_exist()


@pytest.fixture
def owner_user(db):
    user = User.objects.create_user(username="test_owner", password="Password@123")
    user.groups.add(Group.objects.get(name="owner"))
    return user


@pytest.fixture
def salesman_user(db):
    user = User.objects.create_user(username="test_salesman", password="Password@123")
    user.groups.add(Group.objects.get(name="salesman"))
    return user


@pytest.fixture
def production_user(db):
    user = User.objects.create_user(username="test_production", password="Password@123")
    user.groups.add(Group.objects.get(name="production"))
    return user


@pytest.fixture
def accountant_user(db):
    user = User.objects.create_user(username="test_accountant", password="Password@123")
    user.groups.add(Group.objects.get(name="accountant"))
    return user


@pytest.fixture
def admin_desk_user(db):
    user = User.objects.create_user(username="test_admin_desk", password="Password@123")
    user.groups.add(Group.objects.get(name="admin_desk"))
    return user


# ==============================================================================
# 1. Preview Fixtures Unit Tests
# ==============================================================================


def test_executive_fixtures():
    data = fixtures.get_executive_preview_data()
    assert isinstance(data, dict)
    assert data["is_preview"] is True
    assert "sales_pipeline" in data
    assert "procurement_pipeline" in data
    assert "production_pipeline" in data
    assert "financial_summary" in data
    assert "monthly_target_inr" in data["sales_pipeline"]
    assert "open_po_count" in data["procurement_pipeline"]


def test_salesman_fixtures():
    data = fixtures.get_salesman_preview_data()
    assert isinstance(data, dict)
    assert data["is_preview"] is True
    assert "daily_target_inr" in data
    assert "today_achieved_inr" in data
    assert "beat_schedule" in data
    assert len(data["beat_schedule"]) >= 4
    for stop in data["beat_schedule"]:
        assert "shop_name" in stop
        assert "area" in stop


def test_plant_supervisor_fixtures():
    data = fixtures.get_plant_supervisor_preview_data()
    assert isinstance(data, dict)
    assert data["is_preview"] is True
    assert "shift" in data
    assert "shift_target_packets" in data
    assert "machine_status" in data
    assert len(data["machine_status"]) >= 3


def test_financial_auditor_fixtures():
    data = fixtures.get_financial_auditor_preview_data()
    assert isinstance(data, dict)
    assert data["is_preview"] is True
    assert "reconciliation_status" in data
    assert "reconciliation_variance_inr" in data
    assert data["reconciliation_variance_inr"] == "0.00"
    assert "audit_checkpoints" in data
    assert "receivables_summary" in data


# ==============================================================================
# 2. Role Dashboard Integration Tests
# ==============================================================================


@pytest.mark.django_db
def test_executive_dashboard_access(client: Client, owner_user):
    client.force_login(owner_user)
    resp = client.get("/accounts/owner/")
    assert resp.status_code == 200
    content = resp.content.decode()
    assert "Executive Control Centre" in content
    assert "Active Products" in content
    assert "Total Stock Qty" in content
    assert "Inventory Valuation" in content
    assert "Phase B3-B7 Planned" in content


@pytest.mark.django_db
def test_salesman_terminal_access(client: Client, salesman_user):
    client.force_login(salesman_user)
    resp = client.get("/accounts/salesman/")
    assert resp.status_code == 200
    content = resp.content.decode()
    assert "Salesman Order Terminal" in content
    assert "Today's Booking Performance" in content
    assert "Today's Route Beat" in content
    assert "Recent Sales Bookings" in content


@pytest.mark.django_db
def test_plant_operations_access(client: Client, production_user):
    client.force_login(production_user)
    resp = client.get("/accounts/production/")
    assert resp.status_code == 200
    content = resp.content.decode()
    assert "Plant Supervisor Operations Desk" in content
    assert "Process Scrap Rate" in content
    assert "Shift Target" in content


@pytest.mark.django_db
def test_auditor_control_center_access(client: Client, accountant_user):
    client.force_login(accountant_user)
    resp = client.get("/accounts/accountant/")
    assert resp.status_code == 200
    content = resp.content.decode()
    assert "Financial Auditor & Control Center" in content
    assert "Reconciliation Status" in content
    assert "Continuous Audit Checkpoints" in content


@pytest.mark.django_db
def test_admin_desk_landing_access(client: Client, admin_desk_user):
    client.force_login(admin_desk_user)
    resp = client.get("/accounts/admin-desk/")
    assert resp.status_code == 200
    content = resp.content.decode()
    assert "Executive Control Centre" in content


# ==============================================================================
# 3. Role Dispatching & Guard Tests
# ==============================================================================


@pytest.mark.django_db
def test_role_landing_redirects(client: Client, owner_user, salesman_user, production_user, accountant_user):
    # Owner
    client.force_login(owner_user)
    resp = client.get("/accounts/landing/")
    assert resp.status_code == 302
    assert resp.url == "/accounts/owner/"

    # Salesman
    client.force_login(salesman_user)
    resp = client.get("/accounts/landing/")
    assert resp.status_code == 302
    assert resp.url == "/accounts/salesman/"

    # Production
    client.force_login(production_user)
    resp = client.get("/accounts/landing/")
    assert resp.status_code == 302
    assert resp.url == "/accounts/production/"

    # Accountant
    client.force_login(accountant_user)
    resp = client.get("/accounts/landing/")
    assert resp.status_code == 302
    assert resp.url == "/accounts/accountant/"


@pytest.mark.django_db
def test_unauthenticated_redirect_to_login(client: Client):
    resp = client.get("/accounts/landing/")
    assert resp.status_code == 302
    assert "/accounts/login/" in resp.url


@pytest.mark.django_db
def test_cross_role_access_denial(client: Client, salesman_user):
    client.force_login(salesman_user)
    # Salesman attempting to access owner dashboard
    resp = client.get("/accounts/owner/")
    assert resp.status_code == 403

    # Salesman attempting to access accountant portal
    resp = client.get("/accounts/accountant/")
    assert resp.status_code == 403


# ==============================================================================
# 4. Sidebar 14-Module Navigation Tests
# ==============================================================================


@pytest.mark.django_db
def test_sidebar_rendering_links(client: Client, owner_user):
    client.force_login(owner_user)
    resp = client.get("/accounts/owner/")
    assert resp.status_code == 200
    content = resp.content.decode()

    # Verifies presence of navigation groups
    assert "Operations & Plant" in content
    assert "Commerce & Orders" in content
    assert "Finance & Audit" in content
    assert "Administration" in content

    # Verifies functional module links
    assert "/masters/" in content
    assert "/imports/" in content
    assert "/inventory/" in content
    assert "/accounts/salesman/" in content
    assert "/accounts/admin-desk/" in content
    assert "/accounts/production/" in content
    assert "/accounts/accountant/" in content
    assert "/styleguide/" in content
    assert "/healthz" in content

    # Verifies visual planned badges without broken links
    assert "Phase B3" in content
    assert "Phase B5" in content
    assert "Phase B6" in content
    assert "Phase B7" in content
    assert "Phase B8" in content
    assert "Phase B9" in content
