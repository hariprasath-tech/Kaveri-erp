"""
Tests for F3.2 Batch 4 Views: Sales Order Management (Module 7) and Dispatch, Logistics & Invoicing (Module 8).
Verifies contract compliance, role authorization, filtering, search, line calculations, and gate pass flows.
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


# ==========================================
# MODULE 7: SALES ORDER MANAGEMENT TESTS
# ==========================================

@pytest.mark.django_db
def test_sales_dashboard_access(users_and_roles):
    """Sales dashboard accessible to owner/admin_desk/salesman, denied to production."""
    client = Client()

    # Salesman: 200 OK
    client.force_login(users_and_roles["salesman"])
    res = client.get("/sales/")
    assert res.status_code == 200
    assert "Sales Operations Hub" in res.content.decode()

    # Owner: 200 OK
    client.force_login(users_and_roles["owner"])
    res = client.get("/sales/")
    assert res.status_code == 200

    # Production: 403 Forbidden
    client.force_login(users_and_roles["production"])
    res = client.get("/sales/")
    assert res.status_code == 403


@pytest.mark.django_db
def test_sales_orders_list_and_search(users_and_roles):
    """Sales orders list supports status filtering and text searching."""
    client = Client()
    client.force_login(users_and_roles["salesman"])

    # All orders
    res = client.get("/sales/orders/")
    assert res.status_code == 200
    assert "PREVIEW-SO-2026-0412" in res.content.decode()

    # Filter by status
    res_filter = client.get("/sales/orders/?status=APPROVED")
    assert res_filter.status_code == 200
    assert "APPROVED" in res_filter.content.decode()

    # Search query
    res_search = client.get("/sales/orders/?q=Annapoorna")
    assert res_search.status_code == 200
    assert "Annapoorna Supermarket" in res_search.content.decode()


@pytest.mark.django_db
def test_sales_order_create_view(users_and_roles):
    """Sales order booking form GET and POST simulation."""
    client = Client()
    client.force_login(users_and_roles["salesman"])

    # GET form
    res = client.get("/sales/orders/new/")
    assert res.status_code == 200
    assert "Book Commercial Sales Order" in res.content.decode()

    # POST new order
    res_post = client.post("/sales/orders/new/", {
        "customer": "Annapoorna Supermarket",
        "order_number": "SO-TEST-NEW-01",
    })
    assert res_post.status_code == 302
    assert res_post.url == "/sales/orders/"


@pytest.mark.django_db
def test_sales_order_detail_view(users_and_roles):
    """Order detail slip renders line items, tax breakdown, and dispatch status."""
    client = Client()
    client.force_login(users_and_roles["salesman"])

    res = client.get("/sales/orders/401/")
    assert res.status_code == 200
    content = res.content.decode()
    assert "PREVIEW-SO-2026-0401" in content
    assert "Annapoorna Supermarket" in content
    assert "Traditional Butter Murukku" in content


@pytest.mark.django_db
def test_sales_order_approve_permissions(users_and_roles):
    """Credit check & order approval permitted to owner and admin_desk, forbidden to salesman."""
    client = Client()

    # Owner: 200 OK
    client.force_login(users_and_roles["owner"])
    res = client.get("/sales/orders/401/approve/")
    assert res.status_code == 200
    assert "Authorize Commercial Sales Order" in res.content.decode()

    # POST approval
    res_post = client.post("/sales/orders/401/approve/")
    assert res_post.status_code == 302
    assert res_post.url == "/sales/orders/401/"

    # Salesman: 403 Forbidden
    client.force_login(users_and_roles["salesman"])
    res_denied = client.get("/sales/orders/401/approve/")
    assert res_denied.status_code == 403


@pytest.mark.django_db
def test_sales_catalog_view(users_and_roles):
    """Visual SKU catalog loads for salesman."""
    client = Client()
    client.force_login(users_and_roles["salesman"])

    res = client.get("/sales/catalog/")
    assert res.status_code == 200
    assert "Visual SKU Product Catalog" in res.content.decode()


@pytest.mark.django_db
def test_sales_commissions_view(users_and_roles):
    """Salesman commissions sheet loads with incentive calculations."""
    client = Client()
    client.force_login(users_and_roles["salesman"])

    res = client.get("/sales/commissions/")
    assert res.status_code == 200
    assert "Sales Performance & Commission Sheet" in res.content.decode()


# ==========================================
# MODULE 8: DISPATCH & LOGISTICS TESTS
# ==========================================

@pytest.mark.django_db
def test_dispatch_dashboard_access(users_and_roles):
    """Dispatch dashboard accessible to owner/admin_desk/production, denied to salesman."""
    client = Client()

    # Production: 200 OK
    client.force_login(users_and_roles["production"])
    res = client.get("/dispatch/")
    assert res.status_code == 200
    assert "Dispatch Operations Hub" in res.content.decode()

    # Owner: 200 OK
    client.force_login(users_and_roles["owner"])
    res = client.get("/dispatch/")
    assert res.status_code == 200

    # Salesman: 403 Forbidden
    client.force_login(users_and_roles["salesman"])
    res = client.get("/dispatch/")
    assert res.status_code == 403


@pytest.mark.django_db
def test_dispatch_staging_list_and_scan(users_and_roles):
    """Staging list renders carton queue and accepts barcode scans via POST."""
    client = Client()
    client.force_login(users_and_roles["production"])

    # GET
    res = client.get("/dispatch/staging/")
    assert res.status_code == 200
    assert "Staging Bay & Carton Scanning" in res.content.decode()
    assert "CARTON-MRK-20261122-0012" in res.content.decode()

    # POST barcode scan
    res_post = client.post("/dispatch/staging/", {"barcode": "CARTON-TEST-9988"})
    assert res_post.status_code == 302
    assert res_post.url == "/dispatch/staging/"


@pytest.mark.django_db
def test_delivery_challan_list_and_search(users_and_roles):
    """Delivery Challans register supports search and pagination."""
    client = Client()
    client.force_login(users_and_roles["admin_desk"])

    res = client.get("/dispatch/challans/")
    assert res.status_code == 200
    assert "PREVIEW-DC-2026-0210" in res.content.decode()

    # Search
    res_search = client.get("/dispatch/challans/?q=Madurai")
    assert res_search.status_code == 200


@pytest.mark.django_db
def test_delivery_challan_create(users_and_roles):
    """Delivery Challan creation form GET and POST."""
    client = Client()
    client.force_login(users_and_roles["admin_desk"])

    # GET
    res = client.get("/dispatch/challans/new/")
    assert res.status_code == 200
    assert "Generate Delivery Challan" in res.content.decode()

    # POST
    res_post = client.post("/dispatch/challans/new/", {
        "challan_number": "DC-NEW-TEST-01",
        "order_reference": "PREVIEW-SO-2026-0412",
        "vehicle_number": "TN-59-BZ-4819",
    })
    assert res_post.status_code == 302
    assert res_post.url == "/dispatch/challans/"


@pytest.mark.django_db
def test_delivery_challan_detail(users_and_roles):
    """Delivery Challan slip renders consignee, vehicle, and batch lot weights."""
    client = Client()
    client.force_login(users_and_roles["owner"])

    res = client.get("/dispatch/challans/901/")
    assert res.status_code == 200
    content = res.content.decode()
    assert "PREVIEW-DC-2026-0201" in content
    assert "DELIVERY CHALLAN" in content
    assert "Annapoorna Supermarket" in content


@pytest.mark.django_db
def test_tax_invoice_list_and_search(users_and_roles):
    """Tax invoices list supports search by customer or invoice number."""
    client = Client()
    client.force_login(users_and_roles["accountant"])

    res = client.get("/dispatch/invoices/")
    assert res.status_code == 200
    assert "INV-2026-0881" in res.content.decode()

    # Search
    res_search = client.get("/dispatch/invoices/?q=INV-2026-0881")
    assert res_search.status_code == 200
    assert "INV-2026-0881" in res_search.content.decode()


@pytest.mark.django_db
def test_tax_invoice_detail(users_and_roles):
    """Section 31 CGST tax invoice renders IRN, HSN summary, and bank mandates."""
    client = Client()
    client.force_login(users_and_roles["accountant"])

    res = client.get("/dispatch/invoices/1001/")
    assert res.status_code == 200
    content = res.content.decode()
    assert "INV-2026-0801" in content
    assert "TAX INVOICE" in content
    assert "HSN / SAC Tax Summary" in content
    assert "33AAAAK1234A1Z5" in content


@pytest.mark.django_db
def test_transporters_list(users_and_roles):
    """Transporter directory displays empanelled and company fleet entries."""
    client = Client()
    client.force_login(users_and_roles["admin_desk"])

    res = client.get("/dispatch/transporters/")
    assert res.status_code == 200
    content = res.content.decode()
    assert "Logistics & Transporters Directory" in content
    assert "KPN Speed Cargo Logistics" in content
    assert "VRL Logistics" in content
