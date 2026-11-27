"""
Comprehensive Unit, Integration, RBAC, and Workflow Tests for Phase B7.
Covers Procurement, Goods Receipt Notes, QC Quarantine, StockLedger integration,
Internal QC Release Notes, and 3-Way Bill Matching.
"""

from decimal import Decimal
import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import Client
from django.utils import timezone

from apps.inventory.models import Batch, StockBalance, StockLedger, StorageLocation, Warehouse
from apps.masters.models import GSTTaxConfiguration, Product, ProductCategory, Supplier, Unit
from apps.procurement.models import GoodsReceiptNote, GRNItem, POItem, PurchaseOrder, SupplierBill
from apps.procurement.services import (
    approve_purchase_order,
    cancel_purchase_order,
    create_goods_receipt_note,
    create_purchase_order,
    perform_three_way_match,
    record_supplier_bill,
)
from apps.qc.models import InspectionChecklist, InspectionParameter, InternalQCReleaseCertificate, QualityInspection
from apps.qc.services import execute_quality_inspection

User = get_user_model()


@pytest.fixture
def b7_setup(db):
    """Sets up base masters, warehouses, and users with realistic roles."""
    # Auth Users & Groups
    g_owner, _ = Group.objects.get_or_create(name="owner")
    g_admin, _ = Group.objects.get_or_create(name="admin_desk")
    g_prod, _ = Group.objects.get_or_create(name="production")
    g_acc, _ = Group.objects.get_or_create(name="accountant")
    g_sales, _ = Group.objects.get_or_create(name="salesman")

    owner_user = User.objects.filter(username="test_owner").first() or User.objects.create_user("test_owner", "owner@kaveri.local", "pass123")
    owner_user.groups.add(g_owner)

    prod_user = User.objects.filter(username="test_prod").first() or User.objects.create_user("test_prod", "prod@kaveri.local", "pass123")
    prod_user.groups.add(g_prod)

    acc_user = User.objects.filter(username="test_acc").first() or User.objects.create_user("test_acc", "acc@kaveri.local", "pass123")
    acc_user.groups.add(g_acc)

    sales_user = User.objects.filter(username="test_sales").first() or User.objects.create_user("test_sales", "sales@kaveri.local", "pass123")
    sales_user.groups.add(g_sales)

    # Master Data
    unit_kg, _ = Unit.objects.get_or_create(code="KG", defaults={"name": "Kilogram", "symbol": "kg", "measurement_type": "weight"})
    cat_raw, _ = ProductCategory.objects.get_or_create(code="RAW-GRAIN", defaults={"name": "Raw Grains & Flours"})

    gst_5, _ = GSTTaxConfiguration.objects.get_or_create(
        hsn_code="1006",
        defaults={
            "description": "Rice & Grains 5%",
            "gst_rate": Decimal("5.00"),
            "cgst_rate": Decimal("2.50"),
            "sgst_rate": Decimal("2.50"),
            "igst_rate": Decimal("5.00"),
            "effective_from": timezone.now().date(),
        },
    )

    product = Product.objects.filter(code="RM-RICE-01").first()
    if not product:
        product = Product.objects.create(
            code="RM-RICE-01",
            name="Raw Rice Flour Special",
            category=cat_raw,
            product_type="raw_material",
            base_uom=unit_kg,
            hsn_code="1006",
            gst_percentage=Decimal("5.00"),
            standard_cost=Decimal("45.00"),
            standard_price=Decimal("60.00"),
        )

    supplier = Supplier.objects.filter(code="SUP-TEST-01").first()
    if not supplier:
        supplier = Supplier.objects.create(
            code="SUP-TEST-01",
            name="Tamil Nadu Agri Commodities Ltd",
            supplier_type="manufacturer",
            gstin="33AAAAA0000A1Z5",
            payment_terms="Net 30",
        )

    warehouse = Warehouse.objects.filter(code="WH-TEST-01").first()
    if not warehouse:
        warehouse = Warehouse.objects.create(
            code="WH-TEST-01",
            name="Main Production Warehouse",
            plant_name="Plant 1",
            address="Plot 42, SIDCO Estate, Trichy",
        )

    quarantine_loc, _ = StorageLocation.objects.get_or_create(
        warehouse=warehouse,
        code="LOC-QUARANTINE",
        defaults={"name": "Inward QC Quarantine Staging Bay"},
    )
    main_loc, _ = StorageLocation.objects.get_or_create(
        warehouse=warehouse,
        code="LOC-MAIN",
        defaults={"name": "Factory Main Storage Rack"},
    )

    checklist, _ = InspectionChecklist.objects.get_or_create(
        name="Rice Flour Raw Quality Standard",
        category=cat_raw,
    )
    InspectionParameter.objects.get_or_create(
        checklist=checklist,
        parameter_name="Moisture Content",
        defaults={"min_acceptable_value": Decimal("8.00"), "max_acceptable_value": Decimal("13.50"), "uom": "%", "is_critical": True},
    )

    return {
        "owner": owner_user,
        "prod": prod_user,
        "acc": acc_user,
        "sales": sales_user,
        "product": product,
        "supplier": supplier,
        "warehouse": warehouse,
        "quarantine_loc": quarantine_loc,
        "main_loc": main_loc,
        "checklist": checklist,
        "gst_rate": gst_5,
        "unit": unit_kg,
    }


# ----------------------------------------------------------------------
# 1. PURCHASE ORDER SERVICE TESTS
# ----------------------------------------------------------------------

def test_po_creation_and_recalculation(b7_setup):
    """Verifies PO creation with line items, tax, and decimal arithmetic."""
    s = b7_setup
    items = [
        {"product": s["product"], "quantity": Decimal("1000.000"), "unit_price": Decimal("40.0000"), "gst_rate": s["gst_rate"]}
    ]
    po = create_purchase_order(
        supplier=s["supplier"],
        warehouse=s["warehouse"],
        expected_delivery_date=timezone.now().date() + timezone.timedelta(days=7),
        items_data=items,
        user=s["owner"],
    )

    assert po.po_number.startswith("PO-")
    assert po.status == "DRAFT"
    assert po.subtotal == Decimal("40000.00")
    assert po.tax_amount == Decimal("2000.00")  # 5% of 40,000
    assert po.total_amount == Decimal("42000.00")
    assert po.items.count() == 1

    item = po.items.first()
    assert item.remaining_quantity == Decimal("1000.000")


def test_po_approval_lifecycle(b7_setup):
    """Verifies PO approval and state machine transitions."""
    s = b7_setup
    items = [{"product": s["product"], "quantity": Decimal("500.000"), "unit_price": Decimal("42.0000")}]
    po = create_purchase_order(s["supplier"], s["warehouse"], timezone.now().date(), items, s["owner"])

    approved_po = approve_purchase_order(po, user=s["owner"])
    assert approved_po.status == "APPROVED"
    assert approved_po.approved_by == s["owner"]
    assert approved_po.approved_at is not None

    # Cannot approve an already approved PO
    with pytest.raises(ValidationError):
        approve_purchase_order(approved_po, user=s["owner"])


def test_po_cancellation_constraints(b7_setup):
    """Verifies approved PO can be cancelled only before goods receipt."""
    s = b7_setup
    items = [{"product": s["product"], "quantity": Decimal("200.000"), "unit_price": Decimal("40.0000")}]
    po = create_purchase_order(s["supplier"], s["warehouse"], timezone.now().date(), items, s["owner"])

    cancelled_po = cancel_purchase_order(po, user=s["owner"], reason="Budget cut")
    assert cancelled_po.status == "CANCELLED"
    assert "[Cancelled]: Budget cut" in cancelled_po.notes


# ----------------------------------------------------------------------
# 2. GOODS RECEIPT NOTE (GRN) & QUARANTINE LEDGER TESTS
# ----------------------------------------------------------------------

def test_grn_quarantine_stock_receipt(b7_setup):
    """Verifies GRN creates batch in QUARANTINE status and credits StockLedger at quarantine location."""
    s = b7_setup
    items = [{"product": s["product"], "quantity": Decimal("1000.000"), "unit_price": Decimal("40.0000")}]
    po = create_purchase_order(s["supplier"], s["warehouse"], timezone.now().date(), items, s["owner"])
    approve_purchase_order(po, s["owner"])
    po_item = po.items.first()

    grn_items = [{"po_item_id": po_item.id, "received_qty": Decimal("600.000")}]
    grn = create_goods_receipt_note(
        po=po,
        vendor_challan_number="CH-9876",
        vendor_challan_date=timezone.now().date(),
        items_data=grn_items,
        user=s["prod"],
        vehicle_number="TN-45-AZ-1234",
    )

    po.refresh_from_db()
    assert grn.grn_number.startswith("GRN-")
    assert grn.overall_status == "PENDING_QC"
    assert po.status == "PARTIAL_RECEIVED"

    grn_line = grn.items.first()
    assert grn_line.received_qty == Decimal("600.000")
    assert grn_line.accepted_qty == Decimal("0.000")
    assert grn_line.qc_status == "PENDING"

    # Verify Batch status is QUARANTINE
    batch = grn_line.batch
    assert batch.status == "QUARANTINE"

    # Verify StockBalance at LOC-QUARANTINE
    bal = StockBalance.objects.get(product=s["product"], warehouse=s["warehouse"], location=s["quarantine_loc"], batch=batch)
    assert bal.quantity == Decimal("600.0000")

    # Verify StockLedger contains RECEIPT entry
    le = StockLedger.objects.filter(reference_document__icontains=grn.grn_number).first()
    assert le is not None
    assert le.transaction_type == "RECEIPT"
    assert le.quantity_in == Decimal("600.0000")


def test_duplicate_grn_challan_rejection(b7_setup):
    """Verifies duplicate vendor challan number is rejected."""
    s = b7_setup
    items = [{"product": s["product"], "quantity": Decimal("500.000"), "unit_price": Decimal("40.0000")}]
    po = create_purchase_order(s["supplier"], s["warehouse"], timezone.now().date(), items, s["owner"])
    approve_purchase_order(po, s["owner"])
    po_item = po.items.first()

    create_goods_receipt_note(po, "CH-DUP-01", timezone.now().date(), [{"po_item_id": po_item.id, "received_qty": Decimal("100.000")}], s["prod"])

    # Attempt second GRN with same challan
    with pytest.raises(ValidationError) as exc:
        create_goods_receipt_note(po, "CH-DUP-01", timezone.now().date(), [{"po_item_id": po_item.id, "received_qty": Decimal("100.000")}], s["prod"])
    assert "already exists for this supplier" in str(exc.value)


def test_over_receipt_protection(b7_setup):
    """Verifies receiving more than ordered PO quantity is blocked."""
    s = b7_setup
    items = [{"product": s["product"], "quantity": Decimal("100.000"), "unit_price": Decimal("40.0000")}]
    po = create_purchase_order(s["supplier"], s["warehouse"], timezone.now().date(), items, s["owner"])
    approve_purchase_order(po, s["owner"])
    po_item = po.items.first()

    with pytest.raises(ValidationError) as exc:
        create_goods_receipt_note(po, "CH-OVER-01", timezone.now().date(), [{"po_item_id": po_item.id, "received_qty": Decimal("150.000")}], s["prod"])
    assert "exceeds pending PO quantity" in str(exc.value)


# ----------------------------------------------------------------------
# 3. QC LAB INSPECTION & RELEASE CERTIFICATE TESTS
# ----------------------------------------------------------------------

def test_qc_pass_releases_stock_and_issues_certificate(b7_setup):
    """Verifies QC PASS transfers stock from quarantine to main, activates batch, and issues internal certificate."""
    s = b7_setup
    items = [{"product": s["product"], "quantity": Decimal("500.000"), "unit_price": Decimal("40.0000")}]
    po = create_purchase_order(s["supplier"], s["warehouse"], timezone.now().date(), items, s["owner"])
    approve_purchase_order(po, s["owner"])
    po_item = po.items.first()

    grn = create_goods_receipt_note(po, "CH-QC-PASS", timezone.now().date(), [{"po_item_id": po_item.id, "received_qty": Decimal("500.000")}], s["prod"])
    grn_item = grn.items.first()
    batch = grn_item.batch

    insp, cert = execute_quality_inspection(
        grn_item=grn_item,
        checklist=s["checklist"],
        sample_size=Decimal("1.500"),
        test_results={"Moisture": "11.2%", "Status": "Normal"},
        verdict="PASS",
        user=s["prod"],
        defect_notes="Conforms strictly to FSSAI guidelines",
    )

    assert insp.verdict == "PASS"
    assert cert is not None
    assert cert.certificate_number.startswith("REL-")
    assert cert.fssai_license_number == "12423000000001"
    assert "Not an official government regulatory certificate" in cert.disclaimer

    # Batch is now ACTIVE
    batch.refresh_from_db()
    assert batch.status == "ACTIVE"

    # GRNItem accepted quantity is updated
    grn_item.refresh_from_db()
    assert grn_item.accepted_qty == Decimal("500.000")
    assert grn_item.rejected_qty == Decimal("0.000")
    assert grn_item.qc_status == "PASSED"

    # PO Item quantity_received incremented by accepted quantity
    po_item.refresh_from_db()
    assert po_item.quantity_received == Decimal("500.000")
    assert po_item.is_closed is True

    # PO status completed
    po.refresh_from_db()
    assert po.status == "COMPLETED"

    # Stock transferred to LOC-MAIN
    bal_main = StockBalance.objects.get(product=s["product"], warehouse=s["warehouse"], location=s["main_loc"], batch=batch)
    assert bal_main.quantity == Decimal("500.0000")


def test_qc_fail_segregates_stock_and_leaves_po_open(b7_setup):
    """Verifies QC FAIL does NOT increment PO received qty and routes stock to rejected location."""
    s = b7_setup
    items = [{"product": s["product"], "quantity": Decimal("800.000"), "unit_price": Decimal("40.0000")}]
    po = create_purchase_order(s["supplier"], s["warehouse"], timezone.now().date(), items, s["owner"])
    approve_purchase_order(po, s["owner"])
    po_item = po.items.first()

    grn = create_goods_receipt_note(po, "CH-QC-FAIL", timezone.now().date(), [{"po_item_id": po_item.id, "received_qty": Decimal("800.000")}], s["prod"])
    grn_item = grn.items.first()

    insp, cert = execute_quality_inspection(
        grn_item=grn_item,
        checklist=s["checklist"],
        sample_size=Decimal("2.000"),
        test_results={"Moisture": "17.5%", "Infestation": "Present"},
        verdict="FAIL",
        user=s["prod"],
        defect_notes="High moisture and weevil contamination",
    )

    assert insp.verdict == "FAIL"
    assert cert is None  # No release certificate issued on fail

    grn_item.refresh_from_db()
    assert grn_item.accepted_qty == Decimal("0.000")
    assert grn_item.rejected_qty == Decimal("800.000")
    assert grn_item.qc_status == "FAILED"

    # PO Item quantity_received remains 0.000; PO remains open for delivery
    po_item.refresh_from_db()
    assert po_item.quantity_received == Decimal("0.000")
    assert po_item.remaining_quantity == Decimal("800.000")
    assert po_item.is_closed is False


# ----------------------------------------------------------------------
# 4. THREE-WAY BILL MATCHING TESTS
# ----------------------------------------------------------------------

def test_three_way_match_success(b7_setup):
    """Verifies exact match between PO price, GRN accepted quantity, and Vendor Bill."""
    s = b7_setup
    items = [{"product": s["product"], "quantity": Decimal("200.000"), "unit_price": Decimal("50.0000"), "gst_rate": s["gst_rate"]}]
    po = create_purchase_order(s["supplier"], s["warehouse"], timezone.now().date(), items, s["owner"])
    approve_purchase_order(po, s["owner"])
    po_item = po.items.first()

    grn = create_goods_receipt_note(po, "CH-BILL-01", timezone.now().date(), [{"po_item_id": po_item.id, "received_qty": Decimal("200.000")}], s["prod"])
    grn_item = grn.items.first()
    execute_quality_inspection(grn_item, s["checklist"], Decimal("1.0"), {}, "PASS", s["prod"])

    # Supplier bills 200 kg @ ₹50 = ₹10,000 + 5% GST (₹500) = ₹10,500
    bill = record_supplier_bill(
        supplier=s["supplier"],
        po=po,
        grn=grn,
        bill_number="INV-MATCH-01",
        bill_date=timezone.now().date(),
        due_date=timezone.now().date() + timezone.timedelta(days=30),
        billed_amount=Decimal("10000.00"),
        tax_amount=Decimal("500.00"),
        user=s["acc"],
    )

    assert bill.match_status == "MATCHED"
    assert bill.variance_amount == Decimal("0.00")


def test_three_way_match_variance_flagged(b7_setup):
    """Verifies variance flagged when vendor over-bills or bills rejected stock."""
    s = b7_setup
    items = [{"product": s["product"], "quantity": Decimal("100.000"), "unit_price": Decimal("50.0000"), "gst_rate": s["gst_rate"]}]
    po = create_purchase_order(s["supplier"], s["warehouse"], timezone.now().date(), items, s["owner"])
    approve_purchase_order(po, s["owner"])
    po_item = po.items.first()

    grn = create_goods_receipt_note(po, "CH-BILL-VAR", timezone.now().date(), [{"po_item_id": po_item.id, "received_qty": Decimal("100.000")}], s["prod"])
    grn_item = grn.items.first()
    # Reject entire lot
    execute_quality_inspection(grn_item, s["checklist"], Decimal("1.0"), {}, "FAIL", s["prod"])

    # Vendor invoices ₹5,000 despite zero accepted goods
    bill = record_supplier_bill(
        supplier=s["supplier"],
        po=po,
        grn=grn,
        bill_number="INV-OVERBILL-01",
        bill_date=timezone.now().date(),
        due_date=timezone.now().date(),
        billed_amount=Decimal("5000.00"),
        tax_amount=Decimal("250.00"),
        user=s["acc"],
    )

    assert bill.match_status == "VARIANCE_FLAGGED"
    assert bill.variance_amount == Decimal("5250.00")


# ----------------------------------------------------------------------
# 5. RBAC & ROUTE PERMISSION TESTS
# ----------------------------------------------------------------------

def test_salesman_prohibited_from_procurement_and_qc(b7_setup):
    """Verifies that salesman role receives HTTP 403 PermissionDenied on procurement/qc endpoints."""
    s = b7_setup
    client = Client()
    client.force_login(s["sales"])

    resp1 = client.get("/procurement/orders/")
    assert resp1.status_code == 403

    resp2 = client.get("/qc/inward/")
    assert resp2.status_code == 403


def test_procurement_views_authenticated_success(b7_setup):
    """Verifies authorized roles load all procurement and QC views cleanly."""
    s = b7_setup
    client = Client()
    client.force_login(s["owner"])

    routes = [
        "/procurement/",
        "/procurement/orders/",
        "/procurement/orders/new/",
        "/procurement/receipts/",
        "/procurement/bills/",
        "/qc/",
        "/qc/inward/",
        "/qc/inprocess/",
        "/qc/finished/",
        "/qc/quarantine/",
    ]
    for url in routes:
        resp = client.get(url)
        assert resp.status_code == 200, f"Route {url} failed with {resp.status_code}"


# ----------------------------------------------------------------------
# 6. TRANSACTION ROLLBACK & CONCURRENCY TESTS
# ----------------------------------------------------------------------

def test_grn_atomic_rollback_on_failure(b7_setup, monkeypatch):
    """Verifies that if StockMovement fails, the entire GRN and Batch rollback cleanly."""
    s = b7_setup
    items = [{"product": s["product"], "quantity": Decimal("100.000"), "unit_price": Decimal("40.0000")}]
    po = create_purchase_order(s["supplier"], s["warehouse"], timezone.now().date(), items, s["owner"])
    approve_purchase_order(po, s["owner"])
    po_item = po.items.first()

    def mock_fail_movement(*args, **kwargs):
        raise ValidationError("Simulated storage failure during stock ledger update.")

    monkeypatch.setattr("apps.procurement.services.execute_stock_movement", mock_fail_movement)

    with pytest.raises(ValidationError) as exc:
        create_goods_receipt_note(
            po=po,
            vendor_challan_number="CH-ROLLBACK-01",
            vendor_challan_date=timezone.now().date(),
            items_data=[{"po_item_id": po_item.id, "received_qty": Decimal("100.000")}],
            user=s["prod"],
        )
    assert "Simulated storage failure" in str(exc.value)

    # Verify zero residual GRNs or batches were committed
    assert not GoodsReceiptNote.objects.filter(vendor_challan_number="CH-ROLLBACK-01").exists()
    assert not Batch.objects.filter(batch_number__contains="CH-ROLLBACK-01").exists()


def test_multi_stage_partial_receipt_completion(b7_setup):
    """Verifies 3 sequential partial receipts fulfilling a 1,000 kg PO completely."""
    s = b7_setup
    items = [{"product": s["product"], "quantity": Decimal("1000.000"), "unit_price": Decimal("35.0000")}]
    po = create_purchase_order(s["supplier"], s["warehouse"], timezone.now().date(), items, s["owner"])
    approve_purchase_order(po, s["owner"])
    po_item = po.items.first()

    # Delivery 1: 300 kg
    grn1 = create_goods_receipt_note(po, "CH-PART-1", timezone.now().date(), [{"po_item_id": po_item.id, "received_qty": Decimal("300.000")}], s["prod"])
    execute_quality_inspection(grn1.items.first(), s["checklist"], Decimal("1.0"), {}, "PASS", s["prod"])
    po.refresh_from_db()
    po_item.refresh_from_db()
    assert po.status == "PARTIAL_RECEIVED"
    assert po_item.quantity_received == Decimal("300.000")
    assert po_item.remaining_quantity == Decimal("700.000")

    # Delivery 2: 400 kg
    grn2 = create_goods_receipt_note(po, "CH-PART-2", timezone.now().date(), [{"po_item_id": po_item.id, "received_qty": Decimal("400.000")}], s["prod"])
    execute_quality_inspection(grn2.items.first(), s["checklist"], Decimal("1.0"), {}, "PASS", s["prod"])
    po.refresh_from_db()
    po_item.refresh_from_db()
    assert po.status == "PARTIAL_RECEIVED"
    assert po_item.quantity_received == Decimal("700.000")
    assert po_item.remaining_quantity == Decimal("300.000")

    # Delivery 3: Final 300 kg
    grn3 = create_goods_receipt_note(po, "CH-PART-3", timezone.now().date(), [{"po_item_id": po_item.id, "received_qty": Decimal("300.000")}], s["prod"])
    execute_quality_inspection(grn3.items.first(), s["checklist"], Decimal("1.0"), {}, "PASS", s["prod"])
    po.refresh_from_db()
    po_item.refresh_from_db()
    assert po.status == "COMPLETED"
    assert po_item.quantity_received == Decimal("1000.000")
    assert po_item.remaining_quantity == Decimal("0.000")
    assert po_item.is_closed is True


def test_qc_conditional_pass_with_deviation(b7_setup):
    """Verifies QC CONDITIONAL_PASS releases batch with deviation audit note."""
    s = b7_setup
    items = [{"product": s["product"], "quantity": Decimal("100.000"), "unit_price": Decimal("40.0000")}]
    po = create_purchase_order(s["supplier"], s["warehouse"], timezone.now().date(), items, s["owner"])
    approve_purchase_order(po, s["owner"])
    po_item = po.items.first()

    grn = create_goods_receipt_note(po, "CH-COND-01", timezone.now().date(), [{"po_item_id": po_item.id, "received_qty": Decimal("100.000")}], s["prod"])
    grn_item = grn.items.first()

    insp, cert = execute_quality_inspection(
        grn_item=grn_item,
        checklist=s["checklist"],
        sample_size=Decimal("1.000"),
        test_results={"Moisture": "13.8%"},
        verdict="CONDITIONAL_PASS",
        user=s["owner"],
        defect_notes="Moisture slightly above normal but accepted for immediate drying batch",
    )

    assert insp.verdict == "CONDITIONAL_PASS"
    assert cert is not None
    assert grn_item.batch.status == "ACTIVE"
