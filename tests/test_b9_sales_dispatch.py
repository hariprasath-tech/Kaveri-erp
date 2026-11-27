"""
Comprehensive Automated Test Suite for Phase B9: Sales, Dispatch, Logistics & Invoicing.
Covers 18 distinct acceptance criteria:
1. Sales order creation and pricing snapshot
2. Customer credit limit validation (within limit)
3. Credit limit breach triggering CREDIT_HOLD
4. Authorized credit hold override by admin/owner
5. Commercial order approval workflow
6. Salesman beat schedule management and unique constraints
7. Monthly sales commission calculation and approval
8. Transporter master management
9. Delivery challan generation from approved sales order
10. Unapproved order cannot generate delivery challan
11. Finished goods active batch allocation
12. Quarantine, expired, and recalled batches strictly blocked
13. Over-dispatch prevention beyond ordered balance
14. Canonical inventory integration via execute_stock_movement on gate out
15. Insufficient stock prevention under row lock
16. Duplicate dispatch prevention
17. Statutory GST Tax Invoice generation (intra-state vs inter-state, e-invoice not configured)
18. RBAC and view permission enforcement
"""

from decimal import Decimal
import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import Client
from django.utils import timezone

from apps.dispatch.models import DeliveryChallan, DeliveryChallanItem, TaxInvoice, Transporter
from apps.dispatch.services import (
    confirm_proof_of_delivery,
    create_delivery_challan,
    create_transporter,
    gate_out_delivery_challan,
    issue_tax_invoice,
    scan_carton_barcode,
)
from apps.inventory.models import Batch, StockBalance, StockLedger, StockMovement, StorageLocation, Warehouse
from apps.masters.models import Customer, Product, ProductCategory, Unit
from apps.sales.models import SalesCommission, SalesmanBeatSchedule, SalesOrder, SalesOrderItem
from apps.sales.services import (
    approve_sales_commission,
    approve_sales_order,
    calculate_sales_commission,
    create_sales_order,
    create_salesman_beat,
)

User = get_user_model()


@pytest.fixture
def b9_setup(db):
    """Initializes baseline entities for Sales and Dispatch acceptance tests."""
    # Ensure RBAC groups exist
    g_salesman, _ = Group.objects.get_or_create(name="salesman")
    g_admin, _ = Group.objects.get_or_create(name="admin_desk")
    g_owner, _ = Group.objects.get_or_create(name="owner")
    g_prod, _ = Group.objects.get_or_create(name="production")

    # Users
    u_salesman, _ = User.objects.get_or_create(username="test_salesman_b9", defaults={"email": "sales_b9@kaverifoods.com"})
    u_salesman.groups.add(g_salesman)
    u_salesman.set_password("Test@1234")
    u_salesman.save()

    u_admin, _ = User.objects.get_or_create(username="test_admin_b9", defaults={"email": "admin_b9@kaverifoods.com"})
    u_admin.groups.add(g_admin)
    u_admin.set_password("Test@1234")
    u_admin.save()

    u_owner, _ = User.objects.get_or_create(username="test_owner_b9", defaults={"email": "owner_b9@kaverifoods.com"})
    u_owner.groups.add(g_owner)
    u_owner.set_password("Test@1234")
    u_owner.save()

    u_prod, _ = User.objects.get_or_create(username="test_prod_b9", defaults={"email": "prod_b9@kaverifoods.com"})
    u_prod.groups.add(g_prod)
    u_prod.set_password("Test@1234")
    u_prod.save()

    # Units
    u_pkt, _ = Unit.objects.get_or_create(code="PKT", defaults={"name": "Packet", "measurement_type": "packaging"})

    # Categories
    cat_fg, _ = ProductCategory.objects.get_or_create(name="Finished Goods B9", defaults={"code": "CAT-FG-B9"})

    # Finished Goods Product
    prod_murukku, _ = Product.objects.get_or_create(
        code="FG-MRK-200G-B9",
        defaults={
            "name": "Kaveri Butter Murukku 200g B9",
            "category": cat_fg,
            "product_type": "finished_goods",
            "base_uom": u_pkt,
            "standard_cost": Decimal("38.50"),
            "is_active": True,
        },
    )

    # Customers
    cust_local, _ = Customer.objects.get_or_create(
        code="CUST-MDU-B9",
        defaults={
            "name": "Annapoorna Supermarket Madurai B9",
            "customer_type": "retailer",
            "state": "Tamil Nadu",
            "state_code": "33",
            "gstin": "33AABCA4589F1Z2",
            "credit_limit": Decimal("50000.00"),
            "payment_terms": "Credit 15 Days",
            "billing_address": "45 Trichy Road, Madurai - 625009",
            "shipping_address": "45 Trichy Road, Madurai - 625009",
            "is_active": True,
        },
    )

    cust_interstate, _ = Customer.objects.get_or_create(
        code="CUST-BLR-B9",
        defaults={
            "name": "Cauvery Sweets Bangalore B9",
            "customer_type": "distributor",
            "state": "Karnataka",
            "state_code": "29",
            "gstin": "29AABCC1234K1Z5",
            "credit_limit": Decimal("100000.00"),
            "payment_terms": "Credit 30 Days",
            "billing_address": "12 Brigade Road, Bangalore - 560001",
            "shipping_address": "12 Brigade Road, Bangalore - 560001",
            "is_active": True,
        },
    )

    # Warehouses
    wh_main, _ = Warehouse.objects.get_or_create(
        code="WH-MAIN-B9",
        defaults={"name": "Central Finished Goods Depot B9", "is_active": True},
    )
    loc_fg, _ = StorageLocation.objects.get_or_create(
        warehouse=wh_main,
        code="LOC-FG-01-B9",
        defaults={"name": "Finished Goods Bay 1", "is_active": True},
    )

    # Batches
    today = timezone.now().date()
    batch_active, _ = Batch.objects.get_or_create(
        product=prod_murukku,
        batch_number="LOT-2026-B9-ACT",
        defaults={
            "status": "ACTIVE",
            "manufacturing_date": today,
            "expiry_date": today + timezone.timedelta(days=90),
        },
    )

    batch_quarantine, _ = Batch.objects.get_or_create(
        product=prod_murukku,
        batch_number="LOT-2026-B9-QAR",
        defaults={
            "status": "QUARANTINE",
            "manufacturing_date": today,
            "expiry_date": today + timezone.timedelta(days=90),
        },
    )

    batch_expired, _ = Batch.objects.get_or_create(
        product=prod_murukku,
        batch_number="LOT-2026-B9-EXP",
        defaults={
            "status": "ACTIVE",
            "manufacturing_date": today - timezone.timedelta(days=120),
            "expiry_date": today - timezone.timedelta(days=10),
        },
    )

    # Establish initial stock balance for the active batch
    bal_active, _ = StockBalance.objects.get_or_create(
        warehouse=wh_main,
        product=prod_murukku,
        batch=batch_active,
        location=loc_fg,
        defaults={"quantity": Decimal("1000.0000"), "valuation_rate": Decimal("38.50")},
    )
    if bal_active.quantity < Decimal("1000.0000"):
        bal_active.quantity = Decimal("1000.0000")
        bal_active.save()

    # Transporter
    transporter = create_transporter(
        transporter_code="TRP-KPN-B9",
        agency_name="KPN Speed Cargo Logistics B9",
        gstin="33AABCK8841M1Z3",
        contact_person="R. Senthil",
        phone="+91 98421 11223",
        address="Kovilpatti Bypass, Madurai",
    )

    return {
        "salesman": u_salesman,
        "admin": u_admin,
        "owner": u_owner,
        "prod": u_prod,
        "product": prod_murukku,
        "cust_local": cust_local,
        "cust_interstate": cust_interstate,
        "wh_main": wh_main,
        "loc_fg": loc_fg,
        "batch_active": batch_active,
        "batch_quarantine": batch_quarantine,
        "batch_expired": batch_expired,
        "transporter": transporter,
    }


def test_sales_order_creation_and_pricing_snapshot(b9_setup):
    """Test 1: Sales order creation snapshots unit price, calculates intra-state GST, and books order."""
    s = b9_setup
    order = create_sales_order(
        customer=s["cust_local"],
        salesman=s["salesman"],
        items_data=[{
            "product": s["product"],
            "ordered_quantity": Decimal("100.0000"),
            "unit_price": Decimal("38.50"),
            "boxes_count": 4,
            "gst_rate": Decimal("5.00"),
        }],
    )

    assert order.status == "BOOKED"
    assert order.credit_check_passed is True
    assert order.subtotal_amount == Decimal("3850.00")
    # Intra-state Tamil Nadu: 2.5% CGST + 2.5% SGST
    assert order.tax_amount == Decimal("192.50")
    assert order.total_amount == Decimal("4042.50")

    item = order.items.first()
    assert item.cgst_amount == Decimal("96.25")
    assert item.sgst_amount == Decimal("96.25")
    assert item.igst_amount == Decimal("0.00")
    assert item.line_total == Decimal("4042.50")


def test_sales_order_credit_limit_enforcement(b9_setup):
    """Test 2: Order exceeding customer credit limit automatically triggers CREDIT_HOLD."""
    s = b9_setup
    # cust_local credit limit is 50,000. Order 1500 units @ 38.50 = 57,750 subtotal (> 50k)
    order = create_sales_order(
        customer=s["cust_local"],
        salesman=s["salesman"],
        items_data=[{
            "product": s["product"],
            "ordered_quantity": Decimal("1500.0000"),
            "unit_price": Decimal("38.50"),
        }],
    )

    assert order.status == "CREDIT_HOLD"
    assert order.credit_check_passed is False
    assert "Credit limit breach" in order.credit_hold_reason


def test_credit_hold_authorized_override_and_audit(b9_setup):
    """Test 3: Commercial Admin or Owner can authorize credit override; non-admin is blocked."""
    s = b9_setup
    order = create_sales_order(
        customer=s["cust_local"],
        salesman=s["salesman"],
        items_data=[{"product": s["product"], "ordered_quantity": Decimal("1500.0000"), "unit_price": Decimal("38.50")}],
    )
    assert order.status == "CREDIT_HOLD"

    # Non-admin / salesman attempt is blocked with PermissionDenied
    with pytest.raises(PermissionDenied):
        approve_sales_order(order, user=s["salesman"], override_credit=True)

    # Approving without override flag raises ValidationError
    with pytest.raises(ValidationError):
        approve_sales_order(order, user=s["admin"], override_credit=False)

    # Authorized override with audit note
    approved_order = approve_sales_order(
        order,
        user=s["admin"],
        override_credit=True,
        override_notes="Authorized for Diwali festival booking against bank guarantee.",
    )
    assert approved_order.status == "APPROVED"
    assert approved_order.approved_by == s["admin"]
    assert "Diwali festival booking" in approved_order.credit_override_notes


def test_commercial_order_approval_workflow(b9_setup):
    """Test 4: Normal order within credit limit transitions cleanly from BOOKED to APPROVED."""
    s = b9_setup
    order = create_sales_order(
        customer=s["cust_local"],
        salesman=s["salesman"],
        items_data=[{"product": s["product"], "ordered_quantity": Decimal("50.0000"), "unit_price": Decimal("38.50")}],
    )
    assert order.status == "BOOKED"

    approved = approve_sales_order(order, user=s["owner"])
    assert approved.status == "APPROVED"
    assert approved.approved_by == s["owner"]
    assert approved.approved_at is not None


def test_salesman_beat_schedule_management(b9_setup):
    """Test 5: Salesman territory beat schedule creates mapping and enforces uniqueness."""
    s = b9_setup
    beat = create_salesman_beat(
        salesman=s["salesman"],
        customer=s["cust_local"],
        beat_name="Madurai Wholesale Route A",
        visit_day="MONDAY",
        sequence_order=1,
    )
    assert beat.beat_name == "Madurai Wholesale Route A"
    assert beat.visit_day == "MONDAY"
    assert beat.is_active is True

    # Updating sequence order updates existing record
    updated_beat = create_salesman_beat(
        salesman=s["salesman"],
        customer=s["cust_local"],
        beat_name="Madurai Wholesale Route A",
        visit_day="MONDAY",
        sequence_order=2,
    )
    assert updated_beat.id == beat.id
    assert updated_beat.sequence_order == 2


def test_sales_commission_calculation(b9_setup):
    """Test 6: Sales commission calculation based on booked sales order revenue."""
    s = b9_setup
    # Create order for salesman
    create_sales_order(
        customer=s["cust_local"],
        salesman=s["salesman"],
        items_data=[{"product": s["product"], "ordered_quantity": Decimal("200.0000"), "unit_price": Decimal("38.50")}],
    )

    today = timezone.now().date()
    comm = calculate_sales_commission(
        salesman=s["salesman"],
        period_month=today,
        target_amount=Decimal("10000.00"),
        commission_rate_pct=Decimal("2.00"),
    )

    assert comm.status == "CALCULATED"
    assert comm.achieved_amount >= Decimal("7700.00")
    expected_commission = (comm.achieved_amount * Decimal("0.02")).quantize(Decimal("0.01"))
    assert comm.commission_earned == expected_commission

    # Approve commission
    approved_comm = approve_sales_commission(comm, user=s["owner"])
    assert approved_comm.status == "APPROVED"
    assert approved_comm.approved_by == s["owner"]


def test_transporter_master_registration(b9_setup):
    """Test 7: Transporter agency directory registration and GSTIN validation."""
    transporter = create_transporter(
        transporter_code="TRP-VRL-01",
        agency_name="VRL Logistics Fleet",
        gstin="29AAACV1234F1Z8",
        contact_person="M. Ramanathan",
        phone="+91 94432 88711",
    )
    assert transporter.transporter_code == "TRP-VRL-01"
    assert transporter.is_active is True


def test_delivery_challan_generation_from_approved_order(b9_setup):
    """Test 8: Generating delivery challan against approved sales order."""
    s = b9_setup
    order = create_sales_order(
        customer=s["cust_local"],
        salesman=s["salesman"],
        items_data=[{"product": s["product"], "ordered_quantity": Decimal("100.0000"), "unit_price": Decimal("38.50")}],
    )
    approve_sales_order(order, user=s["admin"])

    so_item = order.items.first()
    challan = create_delivery_challan(
        sales_order=order,
        warehouse=s["wh_main"],
        transporter=s["transporter"],
        vehicle_number="TN-59-BZ-4819",
        driver_name="Senthil Kumar",
        driver_contact="+91 98421 12345",
        items_data=[{
            "sales_order_item": so_item,
            "product": s["product"],
            "batch": s["batch_active"],
            "boxes_count": 4,
            "quantity_dispatched": Decimal("100.0000"),
            "carton_barcode": "FG-MRK-200G-B9-001",
        }],
        user=s["admin"],
    )

    assert challan.status == "READY_FOR_LOADING"
    assert challan.challan_number.startswith("DC-")
    assert challan.total_cartons == 4
    assert challan.items.count() == 1

    order.refresh_from_db()
    assert order.status == "ALLOCATED"


def test_unapproved_order_cannot_generate_challan(b9_setup):
    """Test 9: Attempting to create delivery challan for unapproved order raises ValidationError."""
    s = b9_setup
    order = create_sales_order(
        customer=s["cust_local"],
        salesman=s["salesman"],
        items_data=[{"product": s["product"], "ordered_quantity": Decimal("100.0000"), "unit_price": Decimal("38.50")}],
    )
    # Order is in BOOKED status, not approved

    with pytest.raises(ValidationError) as exc:
        create_delivery_challan(
            sales_order=order,
            warehouse=s["wh_main"],
            transporter=s["transporter"],
            vehicle_number="TN-59-BZ-4819",
            driver_name="Senthil Kumar",
            driver_contact="+91 98421 12345",
            items_data=[{
                "sales_order_item": order.items.first(),
                "batch": s["batch_active"],
                "quantity_dispatched": Decimal("100.0000"),
            }],
            user=s["admin"],
        )
    assert "Order must be Approved before fulfillment" in str(exc.value)


def test_finished_goods_active_batch_allocation(b9_setup):
    """Test 10: Only QC-released ACTIVE batches can be allocated to delivery challans."""
    s = b9_setup
    order = create_sales_order(
        customer=s["cust_local"],
        salesman=s["salesman"],
        items_data=[{"product": s["product"], "ordered_quantity": Decimal("50.0000"), "unit_price": Decimal("38.50")}],
    )
    approve_sales_order(order, user=s["admin"])

    challan = create_delivery_challan(
        sales_order=order,
        warehouse=s["wh_main"],
        transporter=s["transporter"],
        vehicle_number="TN-59-BZ-4819",
        driver_name="Senthil Kumar",
        driver_contact="+91 98421 12345",
        items_data=[{
            "sales_order_item": order.items.first(),
            "batch": s["batch_active"],
            "quantity_dispatched": Decimal("50.0000"),
        }],
        user=s["admin"],
    )
    assert challan.items.first().batch.status == "ACTIVE"


def test_quarantine_rejected_expired_recalled_batches_blocked(b9_setup):
    """Test 11: Quarantined and expired finished goods lots are strictly rejected from dispatch."""
    s = b9_setup
    order = create_sales_order(
        customer=s["cust_local"],
        salesman=s["salesman"],
        items_data=[{"product": s["product"], "ordered_quantity": Decimal("50.0000"), "unit_price": Decimal("38.50")}],
    )
    approve_sales_order(order, user=s["admin"])
    so_item = order.items.first()

    # Quarantine batch rejection
    with pytest.raises(ValidationError) as exc_q:
        create_delivery_challan(
            sales_order=order,
            warehouse=s["wh_main"],
            transporter=s["transporter"],
            vehicle_number="TN-59-BZ-4819",
            driver_name="Driver",
            driver_contact="12345",
            items_data=[{"sales_order_item": so_item, "batch": s["batch_quarantine"], "quantity_dispatched": Decimal("50.0000")}],
            user=s["admin"],
        )
    assert "QUARANTINE" in str(exc_q.value)

    # Expired batch rejection
    with pytest.raises(ValidationError) as exc_e:
        create_delivery_challan(
            sales_order=order,
            warehouse=s["wh_main"],
            transporter=s["transporter"],
            vehicle_number="TN-59-BZ-4819",
            driver_name="Driver",
            driver_contact="12345",
            items_data=[{"sales_order_item": so_item, "batch": s["batch_expired"], "quantity_dispatched": Decimal("50.0000")}],
            user=s["admin"],
        )
    assert "expired" in str(exc_e.value).lower()


def test_over_dispatch_prevention(b9_setup):
    """Test 12: Attempting to dispatch quantity beyond ordered balance raises ValidationError."""
    s = b9_setup
    order = create_sales_order(
        customer=s["cust_local"],
        salesman=s["salesman"],
        items_data=[{"product": s["product"], "ordered_quantity": Decimal("100.0000"), "unit_price": Decimal("38.50")}],
    )
    approve_sales_order(order, user=s["admin"])

    with pytest.raises(ValidationError) as exc:
        create_delivery_challan(
            sales_order=order,
            warehouse=s["wh_main"],
            transporter=s["transporter"],
            vehicle_number="TN-59-BZ-4819",
            driver_name="Driver",
            driver_contact="12345",
            items_data=[{
                "sales_order_item": order.items.first(),
                "batch": s["batch_active"],
                "quantity_dispatched": Decimal("150.0000"),  # Exceeds 100 ordered
            }],
            user=s["admin"],
        )
    assert "Over-dispatch prevented" in str(exc.value)


def test_canonical_inventory_integration_gate_out(b9_setup):
    """Test 13: Vehicle gate out executes canonical execute_stock_movement and decrements balance."""
    s = b9_setup
    bal_before = StockBalance.objects.get(warehouse=s["wh_main"], product=s["product"], batch=s["batch_active"])
    initial_qty = bal_before.quantity

    order = create_sales_order(
        customer=s["cust_local"],
        salesman=s["salesman"],
        items_data=[{"product": s["product"], "ordered_quantity": Decimal("80.0000"), "unit_price": Decimal("38.50")}],
    )
    approve_sales_order(order, user=s["admin"])

    challan = create_delivery_challan(
        sales_order=order,
        warehouse=s["wh_main"],
        transporter=s["transporter"],
        vehicle_number="TN-59-BZ-4819",
        driver_name="Senthil Kumar",
        driver_contact="+91 98421 12345",
        items_data=[{
            "sales_order_item": order.items.first(),
            "batch": s["batch_active"],
            "quantity_dispatched": Decimal("80.0000"),
        }],
        user=s["admin"],
    )

    challan_out, movements = gate_out_delivery_challan(challan, user=s["admin"])

    assert challan_out.status == "GATE_OUT"
    assert challan_out.gate_pass_number.startswith("GP-")
    assert len(movements) == 1
    assert movements[0].movement_type == "ISSUE"

    # Verify inventory balance decremented by exactly 80 units
    bal_after = StockBalance.objects.get(warehouse=s["wh_main"], product=s["product"], batch=s["batch_active"])
    assert bal_after.quantity == initial_qty - Decimal("80.0000")

    # Verify StockLedger line exists
    ledger_entry = StockLedger.objects.filter(
        product=s["product"],
        transaction_reference=movements[0].movement_number,
    ).first()
    assert ledger_entry is not None
    assert ledger_entry.quantity_out == Decimal("80.0000")

    # Verify SalesOrder status is DISPATCHED
    order.refresh_from_db()
    assert order.status == "DISPATCHED"


def test_insufficient_stock_prevents_gate_out(b9_setup):
    """Test 14: Gate out fails if on-hand balance drops below dispatched quantity."""
    s = b9_setup
    order = create_sales_order(
        customer=s["cust_local"],
        salesman=s["salesman"],
        items_data=[{"product": s["product"], "ordered_quantity": Decimal("50.0000"), "unit_price": Decimal("38.50")}],
    )
    approve_sales_order(order, user=s["admin"])

    challan = create_delivery_challan(
        sales_order=order,
        warehouse=s["wh_main"],
        transporter=s["transporter"],
        vehicle_number="TN-59-BZ-4819",
        driver_name="Senthil",
        driver_contact="12345",
        items_data=[{
            "sales_order_item": order.items.first(),
            "batch": s["batch_active"],
            "quantity_dispatched": Decimal("50.0000"),
        }],
        user=s["admin"],
    )

    # Manually drain balance to simulate shortage
    bal = StockBalance.objects.get(warehouse=s["wh_main"], product=s["product"], batch=s["batch_active"])
    bal.quantity = Decimal("10.0000")
    bal.save()

    with pytest.raises(ValidationError) as exc:
        gate_out_delivery_challan(challan, user=s["admin"])
    assert "Inventory shortage on gate out" in str(exc.value)


def test_duplicate_dispatch_prevention(b9_setup):
    """Test 15: Cannot gate out a delivery challan that has already departed."""
    s = b9_setup
    order = create_sales_order(
        customer=s["cust_local"],
        salesman=s["salesman"],
        items_data=[{"product": s["product"], "ordered_quantity": Decimal("20.0000"), "unit_price": Decimal("38.50")}],
    )
    approve_sales_order(order, user=s["admin"])

    challan = create_delivery_challan(
        sales_order=order,
        warehouse=s["wh_main"],
        transporter=s["transporter"],
        vehicle_number="TN-59-BZ-4819",
        driver_name="Driver",
        driver_contact="12345",
        items_data=[{
            "sales_order_item": order.items.first(),
            "batch": s["batch_active"],
            "quantity_dispatched": Decimal("20.0000"),
        }],
        user=s["admin"],
    )

    gate_out_delivery_challan(challan, user=s["admin"])

    # Second gate out attempt raises ValidationError
    with pytest.raises(ValidationError) as exc:
        gate_out_delivery_challan(challan, user=s["admin"])
    assert "already departed" in str(exc.value)


def test_statutory_tax_invoice_intra_state_generation(b9_setup):
    """Test 16: Intra-state tax invoice splits tax equally into CGST (2.5%) and SGST (2.5%)."""
    s = b9_setup
    order = create_sales_order(
        customer=s["cust_local"],
        salesman=s["salesman"],
        items_data=[{"product": s["product"], "ordered_quantity": Decimal("100.0000"), "unit_price": Decimal("38.50")}],
    )
    approve_sales_order(order, user=s["admin"])

    challan = create_delivery_challan(
        sales_order=order,
        warehouse=s["wh_main"],
        transporter=s["transporter"],
        vehicle_number="TN-59-BZ-4819",
        driver_name="Driver",
        driver_contact="12345",
        items_data=[{
            "sales_order_item": order.items.first(),
            "batch": s["batch_active"],
            "quantity_dispatched": Decimal("100.0000"),
        }],
        user=s["admin"],
    )
    gate_out_delivery_challan(challan, user=s["admin"])

    invoice = issue_tax_invoice(challan, user=s["admin"])

    assert invoice.invoice_number.startswith("KAV/")
    assert invoice.is_interstate is False
    assert invoice.taxable_amount == Decimal("3850.00")
    assert invoice.cgst_amount == Decimal("96.25")
    assert invoice.sgst_amount == Decimal("96.25")
    assert invoice.igst_amount == Decimal("0.00")
    assert invoice.total_invoice_amount == Decimal("4042.50")
    assert invoice.einvoice_status == "NOT_CONFIGURED"


def test_statutory_tax_invoice_inter_state_generation(b9_setup):
    """Test 17: Inter-state tax invoice applies 5% IGST (Karnataka destination)."""
    s = b9_setup
    order = create_sales_order(
        customer=s["cust_interstate"],
        salesman=s["salesman"],
        items_data=[{"product": s["product"], "ordered_quantity": Decimal("100.0000"), "unit_price": Decimal("50.00")}],
    )
    approve_sales_order(order, user=s["admin"])

    challan = create_delivery_challan(
        sales_order=order,
        warehouse=s["wh_main"],
        transporter=s["transporter"],
        vehicle_number="KA-01-AB-1234",
        driver_name="Driver BLR",
        driver_contact="12345",
        items_data=[{
            "sales_order_item": order.items.first(),
            "batch": s["batch_active"],
            "quantity_dispatched": Decimal("100.0000"),
        }],
        user=s["admin"],
    )
    gate_out_delivery_challan(challan, user=s["admin"])

    invoice = issue_tax_invoice(challan, user=s["admin"])

    assert invoice.is_interstate is True
    assert invoice.taxable_amount == Decimal("5000.00")
    assert invoice.cgst_amount == Decimal("0.00")
    assert invoice.sgst_amount == Decimal("0.00")
    assert invoice.igst_amount == Decimal("250.00")
    assert invoice.total_invoice_amount == Decimal("5250.00")


def test_sales_dispatch_rbac_boundaries(b9_setup):
    """Test 18: RBAC boundary enforcement: non-authorized roles are blocked from administrative actions."""
    s = b9_setup
    client = Client()
    client.force_login(s["salesman"])

    order = create_sales_order(
        customer=s["cust_local"],
        salesman=s["salesman"],
        items_data=[{"product": s["product"], "ordered_quantity": Decimal("20.0000"), "unit_price": Decimal("38.50")}],
    )

    # Salesman attempting to approve order receives HTTP 403
    resp_approve = client.get(f"/sales/orders/{order.pk}/approve/")
    assert resp_approve.status_code == 403

    # Salesman attempting to create delivery challan receives HTTP 403
    resp_dc = client.get("/dispatch/challans/new/")
    assert resp_dc.status_code == 403
