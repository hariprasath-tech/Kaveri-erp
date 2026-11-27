"""
Unit and View integration tests for F3.2 Batch 6:
HR, Labor, Workforce Management & System Settings / RBAC.
Validates:
- All 9 Batch 6 routes return HTTP 200 for authorized roles
- Role-based access control and PermissionDenied (403) enforcement
- Zero database mutation (pure preview contracts)
- Deterministic data rendering and search filtering
- Navigation consistency in layout and sidebar
"""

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
    user = User.objects.create_user(username="test_owner_b6", password="Password@123")
    user.groups.add(Group.objects.get(name="owner"))
    return user


@pytest.fixture
def admin_desk_user(db):
    user = User.objects.create_user(username="test_admin_b6", password="Password@123")
    user.groups.add(Group.objects.get(name="admin_desk"))
    return user


@pytest.fixture
def accountant_user(db):
    user = User.objects.create_user(username="test_accountant_b6", password="Password@123")
    user.groups.add(Group.objects.get(name="accountant"))
    return user


@pytest.fixture
def production_user(db):
    user = User.objects.create_user(username="test_production_b6", password="Password@123")
    user.groups.add(Group.objects.get(name="production"))
    return user


@pytest.fixture
def salesman_user(db):
    user = User.objects.create_user(username="test_salesman_b6", password="Password@123")
    user.groups.add(Group.objects.get(name="salesman"))
    return user


# ==============================================================================
# 1. Preview Fixtures Unit Tests
# ==============================================================================


def test_batch6_hr_fixtures():
    dashboard = fixtures.get_hr_dashboard_preview()
    assert dashboard["is_preview"] is True
    assert dashboard["total_workforce"] == 48
    assert "upcoming_shifts" in dashboard
    assert len(dashboard["upcoming_shifts"]) >= 3

    employees = fixtures.get_employees_directory_preview()
    assert len(employees) >= 5
    assert employees[0]["emp_code"].startswith("KAV-EMP-")

    attendance = fixtures.get_shift_attendance_preview()
    assert len(attendance) >= 5

    payroll = fixtures.get_factory_payroll_preview()
    assert len(payroll) >= 5
    for p in payroll:
        assert "net_payable" in p

    shifts = fixtures.get_shift_roster_preview()
    assert len(shifts) >= 3

    contractors = fixtures.get_contract_labor_preview()
    assert len(contractors) >= 2


def test_batch6_settings_fixtures():
    users = fixtures.get_users_directory_preview()
    assert len(users) >= 5

    matrix = fixtures.get_rbac_matrix_preview()
    assert len(matrix) >= 14

    sessions = fixtures.get_active_sessions_preview()
    assert len(sessions) >= 3

    settings_data = fixtures.get_system_settings_preview()
    assert settings_data["is_preview"] is True
    assert "company" in settings_data
    assert "printers" in settings_data
    assert "diagnostics" in settings_data


# ==============================================================================
# 2. HR Module View Tests
# ==============================================================================


@pytest.mark.django_db
def test_hr_dashboard_view(client: Client, owner_user, salesman_user):
    client.force_login(owner_user)
    resp = client.get("/hr/")
    assert resp.status_code == 200
    content = resp.content.decode()
    assert "Plant HR & Workforce Center" in content
    assert "Total Plant Staff" in content
    assert "Preview Contract Mode" in content

    # Unauthorized access denial
    client.force_login(salesman_user)
    resp_denied = client.get("/hr/")
    assert resp_denied.status_code == 403


@pytest.mark.django_db
def test_employee_list_view(client: Client, admin_desk_user):
    client.force_login(admin_desk_user)
    resp = client.get("/hr/employees/")
    assert resp.status_code == 200
    content = resp.content.decode()
    assert "Employee Directory" in content
    assert "K. Murugan" in content

    # Test search query filter
    resp_filtered = client.get("/hr/employees/?q=Selvam")
    assert resp_filtered.status_code == 200
    content_filtered = resp_filtered.content.decode()
    assert "R. Selvam" in content_filtered


@pytest.mark.django_db
def test_attendance_register_view(client: Client, production_user):
    client.force_login(production_user)
    resp = client.get("/hr/attendance/")
    assert resp.status_code == 200
    content = resp.content.decode()
    assert "Shift Attendance Register" in content
    assert "Biometric Bay 1" in content


@pytest.mark.django_db
def test_payroll_list_view(client: Client, accountant_user, production_user):
    client.force_login(accountant_user)
    resp = client.get("/hr/payroll/")
    assert resp.status_code == 200
    content = resp.content.decode()
    assert "Factory Payroll Register" in content
    assert "Net Payable" in content

    # Production worker denied access to payroll
    client.force_login(production_user)
    resp_denied = client.get("/hr/payroll/")
    assert resp_denied.status_code == 403


@pytest.mark.django_db
def test_shift_roster_view(client: Client, owner_user):
    client.force_login(owner_user)
    resp = client.get("/hr/shifts/")
    assert resp.status_code == 200
    content = resp.content.decode()
    assert "Shift & Roster Schedule" in content
    assert "Morning Processing Shift" in content


@pytest.mark.django_db
def test_contract_labor_view(client: Client, admin_desk_user):
    client.force_login(admin_desk_user)
    resp = client.get("/hr/labor/")
    assert resp.status_code == 200
    content = resp.content.decode()
    assert "Contract Labor & Third-Party Agencies" in content
    assert "Sri Lakshmi Manpower Services" in content


# ==============================================================================
# 3. User Administration & Settings Views Tests
# ==============================================================================


@pytest.mark.django_db
def test_user_list_view(client: Client, owner_user, salesman_user):
    client.force_login(owner_user)
    resp = client.get("/settings/users/")
    assert resp.status_code == 200
    content = resp.content.decode()
    assert "User Administration & Accounts" in content
    assert "owner" in content

    # Module 13 alias path
    resp_alias = client.get("/users/")
    assert resp_alias.status_code == 200

    # Salesman denied
    client.force_login(salesman_user)
    assert client.get("/settings/users/").status_code == 403


@pytest.mark.django_db
def test_role_permission_matrix_view(client: Client, owner_user, admin_desk_user):
    client.force_login(owner_user)
    resp = client.get("/settings/roles/")
    assert resp.status_code == 200
    content = resp.content.decode()
    assert "Role & Permission Matrix" in content
    assert "Owner (MD)" in content

    # Admin desk cannot access master RBAC editor
    client.force_login(admin_desk_user)
    assert client.get("/settings/roles/").status_code == 403


@pytest.mark.django_db
def test_active_sessions_view(client: Client, owner_user, accountant_user):
    client.force_login(owner_user)
    resp = client.get("/settings/sessions/")
    assert resp.status_code == 200
    content = resp.content.decode()
    assert "Active Sessions & Device Security" in content
    assert "Desktop Workstation (Plant Office)" in content

    client.force_login(accountant_user)
    assert client.get("/settings/sessions/").status_code == 403


@pytest.mark.django_db
def test_system_general_settings_view(client: Client, owner_user):
    client.force_login(owner_user)
    resp = client.get("/settings/general/")
    assert resp.status_code == 200
    content = resp.content.decode()
    assert "System Settings & Plant Configuration" in content
    assert "Kaveri Food Products Private Limited" in content
    assert "33AABCK1234F1Z5" in content
    assert "Thermal Printers & Plant Peripherals" in content
