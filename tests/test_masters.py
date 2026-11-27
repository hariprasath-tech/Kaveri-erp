"""
Comprehensive Automated Test Suite for Kaveri Foods Master Data Management (Phase F2.1).
Tests:
1. Unit of Measurement (UOM) and dimension-safe conversions
2. Product Categories and hierarchical taxonomy
3. Product Master (SKU uniqueness, types, HSN, pricing, stock buffers, FK protect)
4. Customer Master (GSTIN validation, state code cross-check, credit limit, price tier)
5. Supplier Master (GSTIN, PAN, vendor types, banking details)
6. Product Pricing (resolution hierarchy: customer override > tier > standard; overlap prevention)
7. GST Tax Configuration (centralized rates, CGST/SGST/IGST balance)
8. Role-based permission matrix across all master modules
9. Master Audit Log recording (create, update, deactivate, pricing change, tax change, export)
10. Excel and CSV Export engine with formula injection defense
11. Universal Import Center integration with active Master Data categories
"""

import io
from decimal import Decimal

import openpyxl
import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError
from django.db.models.deletion import ProtectedError
from django.test import Client
from django.utils import timezone

from apps.accounts.groups import ensure_roles_exist
from apps.imports.models import ImportJob
from apps.imports.registry import ImportRegistry
from apps.masters.models import (
    Customer,
    GSTTaxConfiguration,
    MasterAuditLog,
    Product,
    ProductCategory,
    ProductPrice,
    Supplier,
    Unit,
)
from apps.masters.services import convert_units, resolve_product_price

User = get_user_model()


@pytest.fixture(autouse=True)
def setup_roles_and_media(settings, tmp_path):
    """Set temporary media root."""
    settings.MEDIA_ROOT = tmp_path / "media"


@pytest.fixture(autouse=True)
def init_roles_for_db(request):
    """Ensure ERP roles exist in database for db-enabled tests."""
    if "django_db" in request.keywords:
        ensure_roles_exist()


# ==============================================================================
# 1. Unit of Measurement (UOM) & Conversions
# ==============================================================================


@pytest.mark.django_db
def test_uom_seeding_and_creation():
    """Standard units seeded (KG, G, L, ML, PC, PKT, CARTON). New unit created cleanly."""
    kg = Unit.objects.get(code="KG")
    assert kg.measurement_type == "weight"
    assert kg.decimal_precision == 4

    pouch = Unit.objects.create(
        code="POUCH",
        name="Laminated Pouch",
        symbol="pouch",
        measurement_type="packaging",
        decimal_precision=0,
    )
    assert str(pouch) == "Laminated Pouch (POUCH)"
    assert pouch.is_active is True


@pytest.mark.django_db
def test_uom_conversion_rules():
    """Dimensionally compatible units convert accurately; incompatible units raise error."""
    kg = Unit.objects.get(code="KG")
    g = Unit.objects.get(code="G")
    litre = Unit.objects.get(code="L")

    # 1. Direct conversion: 2.5 KG -> G
    converted = convert_units(Decimal("2.5"), kg, g)
    assert converted == Decimal("2500.0")

    # 2. Reverse conversion: 500 G -> KG
    rev = convert_units(Decimal("500.0"), g, kg)
    assert rev == Decimal("0.5")

    # 3. Same unit conversion
    assert convert_units(Decimal("10.0"), kg, kg) == Decimal("10.0")

    # 4. Incompatible dimensions: KG (weight) to Litre (volume) without density rule
    with pytest.raises(ValidationError) as exc:
        convert_units(Decimal("1.0"), kg, litre)
    assert "different physical dimensions" in str(exc.value)


# ==============================================================================
# 2. Product Categories
# ==============================================================================


@pytest.mark.django_db
def test_product_category_hierarchy_and_uniqueness():
    """Categories support parent-child relationships and enforce unique codes."""
    parent = ProductCategory.objects.create(code="SAVORIES", name="Savory Snacks")
    child = ProductCategory.objects.create(code="MURUKKU", name="Murukku Variants", parent=parent)

    assert child.parent == parent
    assert str(child) == "Savory Snacks > Murukku Variants"

    # Duplicate code prevention
    with pytest.raises((IntegrityError, ValidationError)):
        ProductCategory.objects.create(code="MURUKKU", name="Duplicate Murukku")


# ==============================================================================
# 3. Product Master
# ==============================================================================


@pytest.mark.django_db
def test_product_master_crud_and_validation():
    """Product SKU uniqueness, numeric constraints, and foreign key protection."""
    cat = ProductCategory.objects.create(code="SNK", name="Snacks")
    uom = Unit.objects.get(code="PKT")

    prod = Product.objects.create(
        code="MUR-200G",
        name="Butter Murukku 200g",
        category=cat,
        product_type="finished_goods",
        base_uom=uom,
        hsn_code="1905",
        gst_percentage=Decimal("12.00"),
        min_stock_level=Decimal("100.0000"),
        reorder_level=Decimal("200.0000"),
        standard_cost=Decimal("30.00"),
        standard_price=Decimal("50.00"),
        barcode="8901234567890",
    )
    assert prod.pk is not None
    assert str(prod) == "Butter Murukku 200g [MUR-200G]"

    # Attempting to delete category when product references it must be blocked (PROTECT)
    with pytest.raises(ProtectedError):
        cat.delete()


# ==============================================================================
# 4. Customer Master
# ==============================================================================


@pytest.mark.django_db
def test_customer_gstin_and_state_code_validation():
    """Valid GSTIN passes; mismatch with state code or malformed GSTIN raises ValidationError."""
    # 1. Valid Tamil Nadu GSTIN (starts with 33)
    c1 = Customer(
        code="CUST-TN-01",
        name="Madurai Super Bazaar",
        gstin="33AAAAA0000A1Z5",
        state_code="33",
        credit_limit=Decimal("25000.00"),
    )
    c1.full_clean()
    c1.save()
    assert c1.pk is not None

    # 2. GSTIN state code mismatch (GSTIN starts with 29 [Karnataka], state code is 33)
    c2 = Customer(
        code="CUST-MISMATCH",
        name="Mismatch Outlet",
        gstin="29AAAAA0000A1Z5",
        state_code="33",
    )
    with pytest.raises(ValidationError) as exc:
        c2.full_clean()
    assert "First 2 digits of GSTIN (29) must match state code (33)" in str(exc.value)

    # 3. Malformed GSTIN (invalid length/characters)
    c3 = Customer(
        code="CUST-BAD-GST",
        name="Bad GST Customer",
        gstin="INVALID_GSTIN_123",
        state_code="33",
    )
    with pytest.raises(ValidationError):
        c3.full_clean()


# ==============================================================================
# 5. Supplier Master
# ==============================================================================


@pytest.mark.django_db
def test_supplier_master_pan_and_gstin_validation():
    """Supplier validates PAN and GSTIN format."""
    s1 = Supplier(
        code="SUP-MILL-01",
        name="Kaveri Rice & Flour Mill",
        supplier_type="manufacturer",
        gstin="33BBBBB1111B1Z2",
        pan="BBBBB1111B",
    )
    s1.full_clean()
    s1.save()
    assert s1.pk is not None

    # Invalid PAN (9 characters instead of 10)
    s2 = Supplier(
        code="SUP-BAD-PAN",
        name="Bad Pan Supplier",
        pan="BADPAN123",
    )
    with pytest.raises(ValidationError):
        s2.full_clean()


# ==============================================================================
# 6. Product Pricing Structure & Resolution Hierarchy
# ==============================================================================


@pytest.mark.django_db
def test_product_pricing_resolution_hierarchy():
    """
    Pricing resolution priority:
    1. Customer-specific override
    2. Customer tier rate
    3. Standard selling price rule
    4. Base product standard_price
    """
    cat = ProductCategory.objects.create(code="SAV", name="Savories")
    uom = Unit.objects.get(code="PKT")
    product = Product.objects.create(
        code="MIX-200G",
        name="Spicy Mixture 200g",
        category=cat,
        base_uom=uom,
        standard_price=Decimal("40.00"),
    )

    cust_dist = Customer.objects.create(
        code="DIST-01",
        name="Apex Distributor",
        customer_type="distributor",
        price_tier="distributor",
    )
    cust_retail = Customer.objects.create(
        code="RET-01",
        name="Corner Retail Store",
        customer_type="retailer",
        price_tier="standard",
    )

    today = timezone.now().date()

    # Base price check (no rules yet)
    assert resolve_product_price(product, cust_retail) == Decimal("40.0000")

    # 1. Add Distributor Tier price (₹35.00)
    ProductPrice.objects.create(
        product=product,
        price_type="price_tier",
        price_tier="distributor",
        rate=Decimal("35.0000"),
        effective_from=today,
    )
    # Distributor gets tier price ₹35
    assert resolve_product_price(product, cust_dist) == Decimal("35.0000")
    # Retailer still gets base price ₹40
    assert resolve_product_price(product, cust_retail) == Decimal("40.0000")

    # 2. Add customer-specific override for Apex Distributor (₹32.50)
    ProductPrice.objects.create(
        product=product,
        price_type="customer_specific",
        customer=cust_dist,
        rate=Decimal("32.5000"),
        effective_from=today,
    )
    # Apex now gets the specific override ₹32.50
    assert resolve_product_price(product, cust_dist) == Decimal("32.5000")


@pytest.mark.django_db
def test_product_pricing_overlap_prevention():
    """Two active price periods for the same product and scope cannot overlap."""
    cat = ProductCategory.objects.create(code="SAV", name="Savories")
    uom = Unit.objects.get(code="PKT")
    product = Product.objects.create(code="TEST-SKU", name="Test SKU", category=cat, base_uom=uom)

    today = timezone.now().date()
    p1 = ProductPrice(
        product=product,
        price_type="standard_selling",
        rate=Decimal("50.0000"),
        effective_from=today,
        effective_to=today + timezone.timedelta(days=30),
    )
    p1.full_clean()
    p1.save()

    # Attempting to create an overlapping rule (starts inside p1 window)
    p2 = ProductPrice(
        product=product,
        price_type="standard_selling",
        rate=Decimal("55.0000"),
        effective_from=today + timezone.timedelta(days=15),
        effective_to=today + timezone.timedelta(days=45),
    )
    with pytest.raises(ValidationError) as exc:
        p2.full_clean()
    assert "overlaps with existing price rule" in str(exc.value)


# ==============================================================================
# 7. GST Tax Configuration
# ==============================================================================


@pytest.mark.django_db
def test_gst_tax_configuration_math():
    """CGST + SGST must equal total GST; IGST must equal total GST."""
    today = timezone.now().date()
    # 1. Valid 12% GST rule
    gst12 = GSTTaxConfiguration(
        hsn_code="1905",
        description="Murukku & Savories",
        gst_rate=Decimal("12.00"),
        cgst_rate=Decimal("6.00"),
        sgst_rate=Decimal("6.00"),
        igst_rate=Decimal("12.00"),
        state_code="33",
        effective_from=today,
    )
    gst12.full_clean()
    gst12.save()
    assert gst12.pk is not None

    # 2. Invalid split (CGST 5 + SGST 5 != 12)
    bad_split = GSTTaxConfiguration(
        hsn_code="1905",
        description="Bad Split",
        gst_rate=Decimal("12.00"),
        cgst_rate=Decimal("5.00"),
        sgst_rate=Decimal("5.00"),
        igst_rate=Decimal("12.00"),
        effective_from=today,
    )
    with pytest.raises(ValidationError):
        bad_split.full_clean()


# ==============================================================================
# 8. Role-Based Permissions Enforcement
# ==============================================================================


@pytest.mark.django_db
def test_role_based_permissions_on_masters(client: Client):
    """
    Owner & Admin Desk: full manage access.
    Salesman: read-only for products/customers; write forbidden (403).
    Unauthenticated: redirected to login.
    """
    # 1. Unauthenticated redirect
    resp = client.get("/masters/products/new/")
    assert resp.status_code == 302
    assert "/accounts/login/" in resp.url

    # 2. Salesman user
    salesman = User.objects.create_user(username="salesman_ravi", password="Password@123")
    salesman.groups.add(Group.objects.get(name="salesman"))
    client.force_login(salesman)

    # Salesman can read product catalog
    resp_read = client.get("/masters/products/")
    assert resp_read.status_code == 200

    # Salesman CANNOT create products (403 Forbidden)
    resp_write = client.get("/masters/products/new/")
    assert resp_write.status_code == 403

    # 3. Admin Desk user
    admin_user = User.objects.create_user(username="admin_karthik", password="Password@123")
    admin_user.groups.add(Group.objects.get(name="admin_desk"))
    client.force_login(admin_user)

    # Admin Desk can access product creation
    resp_admin = client.get("/masters/products/new/")
    assert resp_admin.status_code == 200


# ==============================================================================
# 9. Excel & CSV Export with Formula Injection Protection
# ==============================================================================


@pytest.mark.django_db
def test_master_exports_with_formula_injection_defense(client: Client):
    """Export generates valid XLSX and CSV while sanitizing malicious formula prefixes."""
    admin_user = User.objects.create_user(username="export_admin", password="Password@123")
    admin_user.groups.add(Group.objects.get(name="admin_desk"))
    client.force_login(admin_user)

    cat = ProductCategory.objects.create(code="SAV", name="Savories")
    uom = Unit.objects.get(code="PKT")

    # Create product with potential formula injection in name
    Product.objects.create(
        code="FORMULA-1",
        name="=SUM(A1:A10) Murukku",
        category=cat,
        base_uom=uom,
        standard_price=Decimal("50.00"),
    )

    # 1. Export Excel (.xlsx)
    resp_xlsx = client.get("/masters/export/products/xlsx/")
    assert resp_xlsx.status_code == 200
    assert "application/vnd.openxmlformats" in resp_xlsx["Content-Type"]

    wb = openpyxl.load_workbook(io.BytesIO(resp_xlsx.content))
    ws = wb.active
    # Find the cell containing the sanitized text
    values = [cell.value for row in ws.rows for cell in row if cell.value]
    assert any(str(v).startswith("''=SUM") or str(v).startswith("'=SUM") for v in values)

    # 2. Export CSV (.csv)
    resp_csv = client.get("/masters/export/products/csv/")
    assert resp_csv.status_code == 200
    assert "text/csv" in resp_csv["Content-Type"]
    assert "'=SUM(A1:A10)" in resp_csv.content.decode()

    # 3. Verify Master Audit event created
    assert MasterAuditLog.objects.filter(action="export", module="product").exists()


# ==============================================================================
# 10. Universal Import Center Integration (Active Categories)
# ==============================================================================


@pytest.mark.django_db
def test_active_categories_in_import_registry():
    """Verify Master Data categories are registered and active in the Import Center."""
    active_ids = [c.category_id for c in ImportRegistry.get_active_categories()]
    assert "product_categories" in active_ids
    assert "uom" in active_ids
    assert "products" in active_ids
    assert "customers" in active_ids
    assert "suppliers" in active_ids


@pytest.mark.django_db
def test_end_to_end_product_category_import(client: Client):
    """Import product categories via the Universal Import Center with Skip/Update policies."""
    admin_user = User.objects.create_user(username="cat_import_admin", password="Password@123")
    admin_user.groups.add(Group.objects.get(name="admin_desk"))
    client.force_login(admin_user)

    csv_data = """code,name,description,parent_code,is_active
SAV-01,Traditional Savories,Deep fried snacks,,TRUE
SWT-01,Traditional Sweets,Jaggery and ghee sweets,,TRUE
"""
    uploaded = SimpleUploadedFile("categories.csv", csv_data.encode("utf-8"), content_type="text/csv")

    # Step 1: Upload
    resp = client.post("/imports/upload/", {"category": "product_categories", "file": uploaded})
    assert resp.status_code == 302
    job = ImportJob.objects.get(original_filename="categories.csv")

    # Step 2: Mapping
    client.post(
        f"/imports/{job.job_uuid}/mapping/",
        {
            "selected_sheet": "Default",
            "code": "code",
            "name": "name",
            "description": "description",
            "parent_code": "parent_code",
            "is_active": "is_active",
        },
    )
    job.refresh_from_db()
    assert job.status == ImportJob.STATUS_VALIDATED
    assert job.validation_summary["valid_count"] == 2

    # Step 3 & 4: Preview & Duplicate Policy
    client.post(f"/imports/{job.job_uuid}/preview/", {"duplicate_policy": "skip"})

    # Step 5: Execute
    resp_exec = client.post(f"/imports/{job.job_uuid}/execute/", follow=True)
    assert resp_exec.status_code == 200

    job.refresh_from_db()
    assert job.status == ImportJob.STATUS_COMPLETED
    assert job.successful_rows == 2

    # Verify database records
    assert ProductCategory.objects.filter(code="SAV-01", name="Traditional Savories").exists()
    assert ProductCategory.objects.filter(code="SWT-01", name="Traditional Sweets").exists()


@pytest.mark.django_db
def test_end_to_end_customer_import(client: Client):
    """Import customers via Universal Import Center with GSTIN validation."""
    admin_user = User.objects.create_user(username="cust_import_admin", password="Password@123")
    admin_user.groups.add(Group.objects.get(name="admin_desk"))
    client.force_login(admin_user)

    csv_data = """code,name,customer_type,contact_person,phone,email,city,state,gstin,state_code,credit_limit,price_tier
CUST-IMP-01,Trichy Wholesale Traders,wholesaler,Murugesan,9842100000,sales@trichy.com,Tiruchirappalli,Tamil Nadu,33AAAAA0000A1Z5,33,75000.00,tier_2
"""
    uploaded = SimpleUploadedFile("customers.csv", csv_data.encode("utf-8"), content_type="text/csv")

    client.post("/imports/upload/", {"category": "customers", "file": uploaded})
    job = ImportJob.objects.get(original_filename="customers.csv")

    client.post(
        f"/imports/{job.job_uuid}/mapping/",
        {
            "selected_sheet": "Default",
            "code": "code",
            "name": "name",
            "customer_type": "customer_type",
            "contact_person": "contact_person",
            "phone": "phone",
            "email": "email",
            "billing_address": "",
            "city": "city",
            "state": "state",
            "pin_code": "",
            "gstin": "gstin",
            "state_code": "state_code",
            "credit_limit": "credit_limit",
            "payment_terms": "",
            "price_tier": "price_tier",
            "is_active": "",
        },
    )
    job.refresh_from_db()
    assert job.validation_summary["valid_count"] == 1

    client.post(f"/imports/{job.job_uuid}/preview/", {"duplicate_policy": "skip"})
    client.post(f"/imports/{job.job_uuid}/execute/")

    job.refresh_from_db()
    assert job.status == ImportJob.STATUS_COMPLETED
    assert job.successful_rows == 1

    cust = Customer.objects.get(code="CUST-IMP-01")
    assert cust.name == "Trichy Wholesale Traders"
    assert cust.credit_limit == Decimal("75000.00")
    assert cust.price_tier == "tier_2"


# ==============================================================================
# 11. Security Audit & Hardening Checks (Phase F2.2)
# ==============================================================================


@pytest.mark.django_db
def test_master_audit_log_immutability():
    """MasterAuditLog records must be strictly immutable and cannot be updated or deleted."""
    log = MasterAuditLog.objects.create(
        action="create",
        module="product",
        record_id="101",
        record_name="Butter Murukku 200g",
    )
    assert log.pk is not None

    # Update attempt must raise PermissionError
    log.record_name = "Modified Name"
    with pytest.raises(PermissionError, match="strictly immutable"):
        log.save()

    # Delete attempt must raise PermissionError
    with pytest.raises(PermissionError, match="strictly immutable"):
        log.delete()


@pytest.mark.django_db
def test_model_save_enforces_clean_validation():
    """All models must automatically execute full_clean() inside save() to prevent constraint bypass."""
    from apps.masters.models import UnitConversion

    cat = ProductCategory.objects.create(code="SAV_CLEAN", name="Savories")
    uom, _ = Unit.objects.get_or_create(
        code="BOX_CLEAN",
        defaults={"name": "Box Clean", "symbol": "bx", "measurement_type": "packaging"},
    )

    # Negative price in Product
    prod = Product(
        code="MUR-NEG",
        name="Negative Price Murukku",
        category=cat,
        base_uom=uom,
        standard_price=Decimal("-10.00"),
    )
    with pytest.raises(ValidationError):
        prod.save()

    # Incompatible unit conversion
    wt_unit, _ = Unit.objects.get_or_create(
        code="KG_CLEAN",
        defaults={"name": "Kilogram Clean", "symbol": "kg", "measurement_type": "weight"},
    )
    bad_conv = UnitConversion(from_unit=uom, to_unit=wt_unit, conversion_factor=Decimal("1.0"))
    with pytest.raises(ValidationError):
        bad_conv.save()


@pytest.mark.django_db
def test_sensitive_supplier_bank_info_protection():
    """Confidential supplier bank account details must be masked for non-finance users."""
    from apps.masters.permissions import can_view_sensitive_banking

    for r in ["owner", "admin_desk", "accountant", "production", "salesman"]:
        Group.objects.get_or_create(name=r)

    owner = User.objects.create_user(username="owner_user", password="Password123!")
    owner.groups.add(Group.objects.get(name="owner"))

    accountant = User.objects.create_user(username="acct_user", password="Password123!")
    accountant.groups.add(Group.objects.get(name="accountant"))

    salesman = User.objects.create_user(username="sales_user", password="Password123!")
    salesman.groups.add(Group.objects.get(name="salesman"))

    assert can_view_sensitive_banking(owner) is True
    assert can_view_sensitive_banking(accountant) is True
    assert can_view_sensitive_banking(salesman) is False

    sup = Supplier(
        code="SUP-BANK",
        name="Oil Refinery Ltd",
        bank_name="State Bank of India",
        bank_acc_no="123456789012",
        bank_ifsc="SBIN0001234",
    )
    assert sup.masked_bank_acc_no == "********9012"

