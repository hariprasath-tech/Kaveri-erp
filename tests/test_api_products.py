"""
Automated tests for Master Data Shared REST API v1.
Validates authentication, role gates, zero-float Decimal formatting, audit logging, and CRUD.
"""

from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APIClient

from apps.masters.models import MasterAuditLog, Product, ProductCategory, Unit

User = get_user_model()


@pytest.fixture
def master_data():
    """Sets up standard category, unit, and roles for API testing."""
    cat, _ = ProductCategory.objects.get_or_create(code="SAV-MUR-API", defaults={"name": "Savories & Murukku"})
    uom, _ = Unit.objects.get_or_create(
        code="PKT",
        defaults={"name": "Packet", "symbol": "pkt", "measurement_type": "packaging", "decimal_precision": 0},
    )

    # Roles
    for role_name in ["owner", "admin_desk", "accountant", "production", "salesman"]:
        Group.objects.get_or_create(name=role_name)

    # Admin Desk user (can manage products)
    admin_user = User.objects.create_user(username="api_admin", email="admin@kaveri.local", password="Password123!")
    admin_user.groups.add(Group.objects.get(name="admin_desk"))

    # Salesman user (can view, but cannot manage products)
    sales_user = User.objects.create_user(username="api_sales", email="sales@kaveri.local", password="Password123!")
    sales_user.groups.add(Group.objects.get(name="salesman"))

    # Unauthorized external user (no ERP role)
    no_role_user = User.objects.create_user(username="api_guest", email="guest@kaveri.local", password="Password123!")

    return {
        "category": cat,
        "uom": uom,
        "admin_user": admin_user,
        "sales_user": sales_user,
        "no_role_user": no_role_user,
    }


@pytest.mark.django_db
def test_api_products_unauthenticated_rejected():
    client = APIClient()
    response = client.get("/api/v1/masters/products/")
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_api_products_unauthorized_role_rejected(master_data):
    client = APIClient()
    client.force_authenticate(user=master_data["no_role_user"])
    response = client.get("/api/v1/masters/products/")
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_api_products_salesman_read_only(master_data):
    client = APIClient()
    client.force_authenticate(user=master_data["sales_user"])

    prod = Product.objects.create(
        code="MUR-SAMPLE",
        name="Sample Murukku",
        category=master_data["category"],
        base_uom=master_data["uom"],
        standard_price=Decimal("45.00"),
    )

    # Read allowed
    get_res = client.get("/api/v1/masters/products/")
    assert get_res.status_code == status.HTTP_200_OK
    assert len(get_res.data["results"]) == 1

    detail_res = client.get(f"/api/v1/masters/products/{prod.pk}/")
    assert detail_res.status_code == status.HTTP_200_OK
    assert detail_res.data["code"] == "MUR-SAMPLE"

    # Write rejected
    post_res = client.post("/api/v1/masters/products/", {
        "code": "MUR-NEW",
        "name": "New Murukku",
        "category": master_data["category"].pk,
        "base_uom": master_data["uom"].pk,
        "standard_price": "50.00",
    })
    assert post_res.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_api_products_admin_crud_lifecycle(master_data):
    client = APIClient()
    client.force_authenticate(user=master_data["admin_user"])

    # 1. Create Product
    payload = {
        "code": "mur-garlic",
        "name": "Garlic Ribbon Murukku 200g",
        "category": master_data["category"].pk,
        "product_type": "finished_goods",
        "base_uom": master_data["uom"].pk,
        "hsn_code": "1905",
        "gst_percentage": "12.00",
        "min_stock_level": "50.0000",
        "reorder_level": "100.0000",
        "standard_cost": "24.50",
        "standard_price": "42.00",
        "barcode": "8901234567890",
    }
    create_res = client.post("/api/v1/masters/products/", payload)
    assert create_res.status_code == status.HTTP_201_CREATED
    prod_id = create_res.data["id"]
    assert create_res.data["code"] == "MUR-GARLIC"

    # Verify audit log recorded for creation
    audit_create = MasterAuditLog.objects.filter(module="product", record_id=str(prod_id), action="create").first()
    assert audit_create is not None
    assert audit_create.user == master_data["admin_user"]

    # 2. Update Product (PATCH)
    update_res = client.patch(f"/api/v1/masters/products/{prod_id}/", {
        "standard_price": "45.00",
    })
    assert update_res.status_code == status.HTTP_200_OK
    assert update_res.data["standard_price"] == "45.00"

    # 3. Toggle Active (Custom Action)
    toggle_res = client.post(f"/api/v1/masters/products/{prod_id}/toggle-active/")
    assert toggle_res.status_code == status.HTTP_200_OK
    assert toggle_res.data["is_active"] is False

    # 4. Soft Delete (DELETE)
    # Reactivate first to test DELETE
    prod = Product.objects.get(pk=prod_id)
    prod.is_active = True
    prod.save()

    del_res = client.delete(f"/api/v1/masters/products/{prod_id}/")
    assert del_res.status_code in (status.HTTP_204_NO_CONTENT, status.HTTP_200_OK)

    # Product should still exist in database, but marked inactive
    prod.refresh_from_db()
    assert prod.is_active is False


@pytest.mark.django_db
def test_api_products_filter_and_search(master_data):
    client = APIClient()
    client.force_authenticate(user=master_data["admin_user"])

    cat2 = ProductCategory.objects.create(code="RAW-FLR", name="Raw Flours")

    Product.objects.create(
        code="MUR-01",
        name="Thenkuzhal Murukku",
        category=master_data["category"],
        base_uom=master_data["uom"],
        standard_price=Decimal("40.00"),
        is_active=True,
    )
    Product.objects.create(
        code="FLR-01",
        name="Rice Flour Raw",
        category=cat2,
        base_uom=master_data["uom"],
        standard_price=Decimal("28.00"),
        is_active=False,
    )

    # Search by text
    res_search = client.get("/api/v1/masters/products/?q=Thenkuzhal")
    assert res_search.status_code == status.HTTP_200_OK
    assert len(res_search.data["results"]) == 1

    # Filter by category
    res_cat = client.get(f"/api/v1/masters/products/?category={cat2.pk}")
    assert res_cat.status_code == status.HTTP_200_OK
    assert len(res_cat.data["results"]) == 1
    assert res_cat.data["results"][0]["code"] == "FLR-01"

    # Filter by active status
    res_active = client.get("/api/v1/masters/products/?status=active")
    assert res_active.status_code == status.HTTP_200_OK
    assert len(res_active.data["results"]) == 1
    assert res_active.data["results"][0]["code"] == "MUR-01"
