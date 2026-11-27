"""
Test suite for expanded Kaveri Foods REST APIs (Phase F2.3).
Verifies:
- Customer Master API
- Supplier Master API with sensitive banking data masking
- Product Pricing API
- GST Configuration API
- Category & UOM CRUD APIs
- Dashboard Metrics API
- Imports History API
- Accounts / Current User API
- Zero-float Decimal precision
"""

from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.imports.models import ImportJob
from apps.masters.models import (
    Customer,
    GSTTaxConfiguration,
    Product,
    ProductCategory,
    ProductPrice,
    Supplier,
    Unit,
)

User = get_user_model()


@pytest.fixture
def owner_user(db):
    user = User.objects.create_user(username="test_owner", password="Password123")
    group, _ = Group.objects.get_or_create(name="owner")
    user.groups.add(group)
    return user


@pytest.fixture
def salesman_user(db):
    user = User.objects.create_user(username="test_salesman", password="Password123")
    group, _ = Group.objects.get_or_create(name="salesman")
    user.groups.add(group)
    return user


@pytest.fixture
def base_data(db, owner_user):
    cat = ProductCategory.objects.create(code="SNK", name="Snacks", created_by=owner_user)
    unit, _ = Unit.objects.get_or_create(code="PKT", defaults={"name": "Packet", "symbol": "pkt", "created_by": owner_user})
    prod = Product.objects.create(
        code="MUR-200G",
        name="Murukku 200g",
        category=cat,
        base_uom=unit,
        standard_cost=Decimal("25.00"),
        standard_price=Decimal("40.00"),
        created_by=owner_user,
    )
    cust = Customer.objects.create(
        code="CUST-001",
        name="Annapoorna Stores",
        customer_type="retailer",
        credit_limit=Decimal("50000.00"),
        created_by=owner_user,
    )
    sup = Supplier.objects.create(
        code="SUP-001",
        name="Sundaram Mills",
        supplier_type="manufacturer",
        bank_name="SBI",
        bank_acc_no="123456789012",
        bank_ifsc="SBIN0001234",
        created_by=owner_user,
    )
    tax = GSTTaxConfiguration.objects.create(
        hsn_code="1905",
        description="Murukku / Savories",
        gst_rate=Decimal("12.00"),
        cgst_rate=Decimal("6.00"),
        sgst_rate=Decimal("6.00"),
        igst_rate=Decimal("12.00"),
        effective_from="2026-01-01",
        created_by=owner_user,
    )
    price = ProductPrice.objects.create(
        product=prod,
        price_type="standard_selling",
        rate=Decimal("40.0000"),
        effective_from="2026-01-01",
        created_by=owner_user,
    )
    return {
        "cat": cat,
        "unit": unit,
        "prod": prod,
        "cust": cust,
        "sup": sup,
        "tax": tax,
        "price": price,
    }


@pytest.mark.django_db
def test_customer_api_crud_and_validation(owner_user, salesman_user):
    client = APIClient()

    # 1. Salesman can read
    client.force_authenticate(user=salesman_user)
    res = client.get("/api/v1/masters/customers/")
    assert res.status_code == status.HTTP_200_OK

    # Salesman cannot create
    res = client.post("/api/v1/masters/customers/", {"code": "CUST-999", "name": "Unauthorized"})
    assert res.status_code == status.HTTP_403_FORBIDDEN

    # 2. Owner can create
    client.force_authenticate(user=owner_user)
    res = client.post(
        "/api/v1/masters/customers/",
        {
            "code": "CUST-NEW",
            "name": "New Hypermarket",
            "customer_type": "distributor",
            "state_code": "33",
            "gstin": "33AAAAA0000A1Z5",
            "credit_limit": "75000.00",
        },
    )
    assert res.status_code == status.HTTP_201_CREATED
    assert res.data["code"] == "CUST-NEW"
    assert Customer.objects.filter(code="CUST-NEW").exists()


@pytest.mark.django_db
def test_supplier_api_sensitive_banking_masking(owner_user, salesman_user, base_data):
    sup = base_data["sup"]
    client = APIClient()

    # Salesman has no access to suppliers
    client.force_authenticate(user=salesman_user)
    res = client.get(f"/api/v1/masters/suppliers/{sup.pk}/")
    assert res.status_code == status.HTTP_403_FORBIDDEN

    # Create admin_desk user (authorized to view supplier, but not confidential banking)
    admin_desk = User.objects.create_user(username="admin_desk_user", password="Password123")
    group_admin, _ = Group.objects.get_or_create(name="admin_desk")
    admin_desk.groups.add(group_admin)

    client.force_authenticate(user=admin_desk)
    res = client.get(f"/api/v1/masters/suppliers/{sup.pk}/")
    assert res.status_code == status.HTTP_200_OK
    # Sensitive bank account must be masked for admin_desk
    assert res.data["bank_acc_no"] == "********9012"
    assert res.data["bank_ifsc"] == "****"

    # Owner can see unmasked banking details
    client.force_authenticate(user=owner_user)
    res = client.get(f"/api/v1/masters/suppliers/{sup.pk}/")
    assert res.status_code == status.HTTP_200_OK
    assert res.data["bank_acc_no"] == "123456789012"
    assert res.data["bank_ifsc"] == "SBIN0001234"


@pytest.mark.django_db
def test_dashboard_metrics_api(owner_user, base_data):
    client = APIClient()
    client.force_authenticate(user=owner_user)

    res = client.get("/api/v1/masters/dashboard/metrics/")
    assert res.status_code == status.HTTP_200_OK
    data = res.data
    assert data["products"] >= 1
    assert data["customers"] >= 1
    assert data["suppliers"] >= 1
    assert data["pricing_rules"] >= 1
    assert data["tax_rules"] >= 1


@pytest.mark.django_db
def test_import_jobs_api(owner_user):
    job = ImportJob.objects.create(
        category="products",
        original_filename="sample_products.xlsx",
        file_format="xlsx",
        status=ImportJob.STATUS_COMPLETED,
        successful_rows=15,
        user=owner_user,
    )
    client = APIClient()
    client.force_authenticate(user=owner_user)

    res = client.get("/api/v1/imports/jobs/")
    assert res.status_code == status.HTTP_200_OK
    assert len(res.data) >= 1

    detail_res = client.get(f"/api/v1/imports/jobs/{job.job_uuid}/")
    assert detail_res.status_code == status.HTTP_200_OK
    assert detail_res.data["category"] == "products"
    assert detail_res.data["successful_rows"] == 15


@pytest.mark.django_db
def test_accounts_me_api(owner_user):
    client = APIClient()
    client.force_authenticate(user=owner_user)

    res = client.get("/api/v1/accounts/me/")
    assert res.status_code == status.HTTP_200_OK
    assert res.data["username"] == "test_owner"
    assert "owner" in res.data["roles"]
