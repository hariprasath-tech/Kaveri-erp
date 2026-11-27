"""
Independent Post-Implementation Verification Script for Phase B7.
Performs read-only audit and isolated transactional verification without
persisting permanent dummy records or altering production state.
"""

from decimal import Decimal
import os
import sys
import django

sys.path.insert(0, "/app")
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
django.setup()

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import connection, transaction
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

print("=" * 70)
print("PHASE B7 POST-IMPLEMENTATION COMPREHENSIVE AUDIT")
print(f"Timestamp: {timezone.now().isoformat()}")
print("=" * 70)

# 1. DATABASE TABLES & MIGRATIONS CHECK
print("\n[AUDIT 1] Database Tables & Migrations Audit:")
with connection.cursor() as cursor:
    cursor.execute("""
        SELECT table_name FROM information_schema.tables 
        WHERE table_schema = 'public' 
        ORDER BY table_name;
    """)
    all_tables = [r[0] for r in cursor.fetchall()]
    print(f"Total Public Tables: {len(all_tables)} (Expected: 40)")
    assert len(all_tables) == 40, f"Expected 40 tables, found {len(all_tables)}"

    b7_expected = [
        "procurement_purchaseorder",
        "procurement_poitem",
        "procurement_goodsreceiptnote",
        "procurement_grnitem",
        "procurement_supplierbill",
        "qc_inspectionchecklist",
        "qc_inspectionparameter",
        "qc_qualityinspection",
        "qc_internalqcreleasecertificate",
    ]
    for tbl in b7_expected:
        assert tbl in all_tables, f"Missing expected table {tbl}"
        cursor.execute(f"SELECT count(*) FROM {tbl};")
        cnt = cursor.fetchone()[0]
        print(f"  ✓ {tbl}: Table exists ({cnt} rows)")

    cursor.execute("SELECT app, name, applied FROM django_migrations WHERE app IN ('procurement', 'qc') ORDER BY applied;")
    migrations = cursor.fetchall()
    print("  Applied Migrations:")
    for m in migrations:
        print(f"    - {m[0]}.{m[1]} (applied: {m[2]})")
    assert len(migrations) == 2, f"Expected 2 migrations, found {len(migrations)}"

# 2. BASELINE DATA INTEGRITY CHECK
print("\n[AUDIT 2] Current PostgreSQL Table Record Counts:")
with connection.cursor() as cursor:
    cursor.execute("""
        SELECT table_name FROM information_schema.tables 
        WHERE table_schema = 'public' 
        ORDER BY table_name;
    """)
    for row in cursor.fetchall():
        tbl = row[0]
        cursor.execute(f"SELECT count(*) FROM {tbl};")
        cnt = cursor.fetchone()[0]
        print(f"  ✓ {tbl}: {cnt} rows")

# 3. RBAC & PERMISSIONS AUDIT
print("\n[AUDIT 3] Security & RBAC Enforcement Audit:")
groups = set(Group.objects.values_list("name", flat=True))
expected_groups = {"owner", "admin_desk", "production", "accountant", "salesman"}
print(f"  Database Auth Groups: {groups}")
assert groups == expected_groups, f"Group mismatch: expected {expected_groups}, got {groups}"

client = Client(SERVER_NAME="localhost")
sales_user = User.objects.filter(groups__name="salesman").first()
owner_user = User.objects.filter(groups__name="owner").first()
prod_user = User.objects.filter(groups__name="production").first()
acc_user = User.objects.filter(groups__name="accountant").first()

client.force_login(sales_user)
# Verify Salesman forbidden from procurement & QC
for url in ["/procurement/orders/", "/procurement/orders/new/", "/procurement/receipts/", "/qc/inward/", "/qc/finished/"]:
    res = client.get(url)
    assert res.status_code == 403, f"Salesman unexpectedly allowed access to {url} (code {res.status_code})"
print("  ✓ Salesman role strictly forbidden (HTTP 403) from Procurement & QC")

client.force_login(owner_user)
# Verify Owner allowed access to all
for url in ["/procurement/", "/procurement/orders/", "/procurement/receipts/", "/procurement/bills/", "/qc/", "/qc/inward/", "/qc/quarantine/"]:
    res = client.get(url)
    assert res.status_code == 200, f"Owner denied access to {url} (code {res.status_code})"
print("  ✓ Owner role authorized (HTTP 200) across all Procurement & QC endpoints")

# 4. BUSINESS WORKFLOW AUDIT (TRANSACTIONAL ROLLBACK SAFE)
print("\n[AUDIT 4] End-to-End Business Workflow Simulation (Isolated Rollback):")
try:
    with transaction.atomic():
        product = Product.objects.first()
        supplier, _ = Supplier.objects.get_or_create(
            code="SUP-AUDIT-01",
            defaults={"name": "Audit Vendor Agro Ltd", "gstin": "33AAAAA0000A1Z5", "payment_terms": "Net 30"},
        )
        warehouse = Warehouse.objects.first()
        gst_rate = GSTTaxConfiguration.objects.first()

        # 4.1 Create PO
        po = create_purchase_order(
            supplier=supplier,
            warehouse=warehouse,
            expected_delivery_date=timezone.now().date() + timezone.timedelta(days=5),
            items_data=[{"product": product, "quantity": Decimal("500.000"), "unit_price": Decimal("50.0000"), "gst_rate": gst_rate}],
            user=owner_user,
        )
        assert po.status == "DRAFT"
        assert po.total_amount > Decimal("0.00")
        print(f"  ✓ PO Creation: #{po.po_number} with total ₹{po.total_amount}")

        # 4.2 Approve PO
        po = approve_purchase_order(po, user=owner_user)
        assert po.status == "APPROVED"
        print(f"  ✓ PO Approval: #{po.po_number} approved by {po.approved_by.username}")

        # 4.3 Goods Receipt (Quarantine)
        po_item = po.items.first()
        grn = create_goods_receipt_note(
            po=po,
            vendor_challan_number="CH-AUDIT-001",
            vendor_challan_date=timezone.now().date(),
            items_data=[{"po_item_id": po_item.id, "received_qty": Decimal("300.000")}],
            user=prod_user,
        )
        assert grn.overall_status == "PENDING_QC"
        grn_item = grn.items.first()
        assert grn_item.batch.status == "QUARANTINE"
        print(f"  ✓ GRN Receipt: #{grn.grn_number} batch {grn_item.batch.batch_number} in QUARANTINE")

        # 4.4 Duplicate GRN rejection check
        dup_failed = False
        try:
            create_goods_receipt_note(
                po=po,
                vendor_challan_number="CH-AUDIT-001",
                vendor_challan_date=timezone.now().date(),
                items_data=[{"po_item_id": po_item.id, "received_qty": Decimal("100.000")}],
                user=prod_user,
            )
        except ValidationError:
            dup_failed = True
        assert dup_failed, "Duplicate GRN with same vendor challan was not rejected"
        print("  ✓ Duplicate GRN protection verified (rejected duplicate vendor challan)")

        # 4.5 QC Inspection (PASS)
        checklist, _ = InspectionChecklist.objects.get_or_create(name="Audit Checklist", category=product.category)
        insp, cert = execute_quality_inspection(
            grn_item=grn_item,
            checklist=checklist,
            sample_size=Decimal("1.000"),
            test_results={"Moisture": "10.0%"},
            verdict="PASS",
            user=prod_user,
        )
        assert insp.verdict == "PASS"
        assert cert is not None
        assert cert.certificate_number.startswith("REL-")
        assert "Not an official government regulatory certificate" in cert.disclaimer
        grn_item.refresh_from_db()
        assert grn_item.batch.status == "ACTIVE"
        assert grn_item.accepted_qty == Decimal("300.000")
        print(f"  ✓ QC Inspection PASS: Released to ACTIVE; Certificate #{cert.certificate_number}")

        # 4.6 Supplier Bill 3-Way Match
        # Matched bill
        billed_amt = Decimal("15000.00")  # 300 * 50
        tax_amt = (billed_amt * (product.gst_percentage / Decimal("100.00"))).quantize(Decimal("0.01"))
        bill_matched = record_supplier_bill(
            supplier=supplier,
            po=po,
            grn=grn,
            bill_number="BILL-MATCH-001",
            bill_date=timezone.now().date(),
            due_date=timezone.now().date() + timezone.timedelta(days=30),
            billed_amount=billed_amt,
            tax_amount=tax_amt,
            user=acc_user,
        )
        assert bill_matched.match_status == "MATCHED"
        assert bill_matched.variance_amount == Decimal("0.00")
        print("  ✓ 3-Way Match SUCCESS: Exact match sets status MATCHED (variance ₹0.00)")

        # Discrepant bill
        bill_variance = record_supplier_bill(
            supplier=supplier,
            po=po,
            grn=grn,
            bill_number="BILL-VAR-001",
            bill_date=timezone.now().date(),
            due_date=timezone.now().date() + timezone.timedelta(days=30),
            billed_amount=Decimal("18000.00"),  # Over-billed
            tax_amount=Decimal("900.00"),
            user=acc_user,
        )
        assert bill_variance.match_status == "VARIANCE_FLAGGED"
        assert bill_variance.variance_amount == Decimal("3900.00")
        print(f"  ✓ 3-Way Match VARIANCE HOLD: Discrepancy flagged VARIANCE_FLAGGED (variance ₹{bill_variance.variance_amount})")

        # Rollback all test insertions cleanly
        raise RuntimeError("Rollback test simulation cleanly")
except RuntimeError as e:
    if "Rollback test simulation cleanly" in str(e):
        print("  ✓ Transaction isolation verified: All test records cleanly rolled back.")
    else:
        raise

print("\n" + "=" * 70)
print("AUDIT RESULT: 100% OF VERIFICATIONS PASSED")
print("=" * 70)
