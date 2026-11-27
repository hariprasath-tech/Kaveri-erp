"""
Tests for F3.2 Batch 3 Views: Procurement, Quality Control, and Production Planning.
Verifies contract compliance, role authorization, filtering, search, and cost scoping.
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
            username=f"test_{r}",
            defaults={"email": f"{r}@kaverifoods.local", "is_active": True},
        )
        user.set_password("TestPass@123")
        user.save()
        user.groups.add(group)
        created_users[r] = user
    return created_users


@pytest.mark.django_db
def test_procurement_dashboard_access(users_and_roles):
    """Procurement dashboard accessible to owner/admin/production, denied to salesman."""
    client = Client()

    # Owner: 200 OK
    client.force_login(users_and_roles["owner"])
    res = client.get("/procurement/")
    assert res.status_code == 200
    assert "Procurement & Inward Supply Chain" in res.content.decode()

    # Salesman: 403 Forbidden
    client.force_login(users_and_roles["salesman"])
    res = client.get("/procurement/")
    assert res.status_code == 403


@pytest.mark.django_db
def test_purchase_orders_list_and_search(users_and_roles):
    """Purchase orders list supports filtering and searching."""
    client = Client()
    client.force_login(users_and_roles["owner"])

    res = client.get("/procurement/orders/")
    assert res.status_code == 200
    assert "PREVIEW-PO-2026-0811" in res.content.decode()

    # Filter by status
    res_filter = client.get("/procurement/orders/?status=APPROVED")
    assert res_filter.status_code == 200
    assert "APPROVED" in res_filter.content.decode()

    # Search query
    res_search = client.get("/procurement/orders/?q=Murugan")
    assert res_search.status_code == 200
    assert "Sri Murugan" in res_search.content.decode()


@pytest.mark.django_db
def test_purchase_order_detail_and_approval_permissions(users_and_roles):
    """Only owner and admin_desk can access po_approve view."""
    client = Client()

    # Owner can access approval view
    client.force_login(users_and_roles["owner"])
    res = client.get("/procurement/orders/101/approve/")
    assert res.status_code == 200

    # Production cannot access approval view (403)
    client.force_login(users_and_roles["production"])
    res = client.get("/procurement/orders/101/approve/")
    assert res.status_code == 403


@pytest.mark.django_db
def test_goods_receipt_notes_and_detail(users_and_roles):
    """GRN register renders and provides lot inspection view."""
    client = Client()
    client.force_login(users_and_roles["production"])

    res = client.get("/procurement/receipts/")
    assert res.status_code == 200
    assert "PREVIEW-GRN-2026-0201" in res.content.decode()

    res_detail = client.get("/procurement/receipts/201/")
    assert res_detail.status_code == 200
    assert "DC-MURUGAN-9842" in res_detail.content.decode()


@pytest.mark.django_db
def test_purchase_bills_3way_match(users_and_roles):
    """Vendor bills view restricted to owner and accountant."""
    client = Client()

    # Accountant: allowed
    client.force_login(users_and_roles["accountant"])
    res = client.get("/procurement/bills/")
    assert res.status_code == 200
    assert "PREVIEW-BILL-2026-0301" in res.content.decode()

    # 3-Way match create view
    res_match = client.get("/procurement/bills/new/")
    assert res_match.status_code == 200

    # Production: denied (403)
    client.force_login(users_and_roles["production"])
    res = client.get("/procurement/bills/")
    assert res.status_code == 403


@pytest.mark.django_db
def test_qc_dashboard_and_inward_inspection(users_and_roles):
    """QC dashboard and inward lab test slips."""
    client = Client()
    client.force_login(users_and_roles["production"])

    res = client.get("/qc/")
    assert res.status_code == 200
    assert "Quality Assurance & Lab Testing Hub" in res.content.decode()

    res_inward = client.get("/qc/inward/")
    assert res_inward.status_code == 200
    assert "PREVIEW-QC-IN-2026-0112" in res_inward.content.decode()

    res_test = client.get("/qc/inward/301/test/")
    assert res_test.status_code == 200
    assert "FSSAI & In-House Quality Parameters" in res_test.content.decode()


@pytest.mark.django_db
def test_qc_inprocess_and_finished_release(users_and_roles):
    """In-process frying logs and finished release certificates."""
    client = Client()
    client.force_login(users_and_roles["production"])

    res_ip = client.get("/qc/inprocess/")
    assert res_ip.status_code == 200
    assert "PREVIEW-QC-IP-2026-0045" in res_ip.content.decode()

    res_fg = client.get("/qc/finished/")
    assert res_fg.status_code == 200
    assert "PREVIEW-QC-FG-2026-0089" in res_fg.content.decode()

    res_quar = client.get("/qc/quarantine/")
    assert res_quar.status_code == 200
    assert "PREVIEW-QUAR-2026-0012" in res_quar.content.decode()


@pytest.mark.django_db
def test_production_dashboard_and_bom_scoping(users_and_roles):
    """Production dashboard and cost scoping on BOM detail."""
    client = Client()

    # Production user: can see BOM detail, but cost rollup is scoped
    client.force_login(users_and_roles["production"])
    res_dash = client.get("/production/")
    assert res_dash.status_code == 200

    res_bom = client.get("/production/bom/")
    assert res_bom.status_code == 200
    assert "PREVIEW-BOM-MRK-001" in res_bom.content.decode()

    res_detail = client.get("/production/bom/401/")
    assert res_detail.status_code == 200
    content_prod = res_detail.content.decode()
    assert "CONFIDENTIAL (Role Restricted)" in content_prod
    assert "Costing Rollup & Price Guidance" not in content_prod

    # Owner user: can see full cost rollup
    client.force_login(users_and_roles["owner"])
    res_owner = client.get("/production/bom/401/")
    assert res_owner.status_code == 200
    content_owner = res_owner.content.decode()
    assert "Costing Rollup & Price Guidance" in content_owner
    assert "Recommended Wholesale Price" in content_owner or "Wholesale Rate" in content_owner


@pytest.mark.django_db
def test_production_runs_and_requisitions(users_and_roles):
    """Batch run tracking, telemetry, and output posting."""
    client = Client()
    client.force_login(users_and_roles["production"])

    res_runs = client.get("/production/runs/")
    assert res_runs.status_code == 200
    assert "PREVIEW-RUN-2026-0104" in res_runs.content.decode()

    res_detail = client.get("/production/runs/501/")
    assert res_detail.status_code == 200
    assert "Frying" in res_detail.content.decode()
    assert "Line 1" in res_detail.content.decode()

    res_output = client.get("/production/runs/501/output/")
    assert res_output.status_code == 200
    assert "Post Batch Yield & Scrap" in res_output.content.decode()

    res_req = client.get("/production/requisitions/")
    assert res_req.status_code == 200
    assert "PREVIEW-REQ-2026-0088" in res_req.content.decode()
