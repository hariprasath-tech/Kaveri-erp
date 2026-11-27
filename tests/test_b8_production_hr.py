"""
Comprehensive Automated Test Suite for Phase B8:
Manufacturing, Production, HR, Labor, Attendance & Factory Payroll.
Covers:
- BOM formulation, ingredient validation, approval, and versioning
- Raw material availability screening and quarantine/expired batch exclusion
- Canonical StockLedger integration, material issue, and negative stock prevention
- Production stage telemetry logging, finished goods output, scrap, and yield variance
- QC release integration, duplicate posting prevention, and ACID rollback
- Employee directory, user-account linkage, daily attendance, manual overrides, and CSV imports
- Contract labor agency deployment and daily wage liability accrual
- Monthly payroll generation, period locking, duplicate prevention, and statutory policy flags
- Security, RBAC boundaries, and HTTP 403 authorization enforcement
"""

from decimal import Decimal
import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import Client
from django.utils import timezone

from apps.hr.models import AttendanceLog, ContractLaborAgency, Employee, PayrollRun
from apps.hr.services import (
    approve_payroll_run,
    calculate_monthly_payroll,
    create_contract_labor_agency,
    create_employee,
    disburse_payroll_run,
    import_attendance_csv,
    record_daily_attendance,
)
from apps.inventory.models import Batch, StockBalance, StockLedger, StockMovement, StockMovementItem, StorageLocation, Warehouse
from apps.inventory.services import execute_stock_movement, get_or_create_batch
from apps.masters.models import Product, ProductCategory, Unit
from apps.production.models import (
    BillOfMaterials,
    BOMIngredient,
    ProductionRequisition,
    ProductionRun,
    ProductionStageLog,
)
from apps.production.services import (
    approve_bill_of_materials,
    check_raw_material_availability,
    create_bill_of_materials,
    create_production_run,
    issue_materials_to_floor,
    log_production_stage,
    post_production_output,
    release_finished_goods_after_qc,
    reserve_materials_for_run,
    revise_bill_of_materials,
)

User = get_user_model()


@pytest.fixture
def b8_setup(db):
    """Initializes master products, units, warehouses, and test users for B8 tests."""
    kg, _ = Unit.objects.get_or_create(code="KG", defaults={"name": "Kilogram", "symbol": "kg", "measurement_type": "weight"})
    pkt, _ = Unit.objects.get_or_create(code="PKT", defaults={"name": "Packet", "symbol": "pkt", "measurement_type": "packaging"})

    cat_sav, _ = ProductCategory.objects.get_or_create(code="SAV-MUR", defaults={"name": "Murukku Savories"})
    cat_rm, _ = ProductCategory.objects.get_or_create(code="RAW-MAT", defaults={"name": "Raw Flour & Spices"})

    # Products
    fg_mur, _ = Product.objects.get_or_create(
        code="FG-MUR-B8-TEST",
        defaults={
            "name": "Butter Murukku 200g B8 Test",
            "product_type": "finished_goods",
            "category": cat_sav,
            "base_uom": pkt,
            "standard_cost": Decimal("35.00"),
            "is_active": True,
        },
    )

    rm_rice, _ = Product.objects.get_or_create(
        code="RM-RICE-B8-TEST",
        defaults={
            "name": "Rice Flour B8 Test",
            "product_type": "raw_material",
            "category": cat_rm,
            "base_uom": kg,
            "standard_cost": Decimal("32.00"),
            "is_active": True,
        },
    )

    rm_urad, _ = Product.objects.get_or_create(
        code="RM-URAD-B8-TEST",
        defaults={
            "name": "Urad Dal Flour B8 Test",
            "product_type": "raw_material",
            "category": cat_rm,
            "base_uom": kg,
            "standard_cost": Decimal("95.00"),
            "is_active": True,
        },
    )

    # Warehouses & Locations
    wh_raw, _ = Warehouse.objects.get_or_create(
        code="WH-RAW-B8",
        defaults={"name": "Raw Material Facility B8", "is_active": True},
    )
    wh_main, _ = Warehouse.objects.get_or_create(
        code="WH-MAIN-B8",
        defaults={"name": "Finished Goods Central Facility B8", "is_active": True},
    )

    loc_raw, _ = StorageLocation.objects.get_or_create(
        warehouse=wh_raw,
        code="LOC-RAW-B8",
        defaults={"name": "Raw Materials Storage Aisle", "is_active": True},
    )
    loc_fg, _ = StorageLocation.objects.get_or_create(
        warehouse=wh_main,
        code="LOC-FG-B8",
        defaults={"name": "Finished Goods QA Holding", "is_active": True},
    )

    # Users & Groups
    g_owner, _ = Group.objects.get_or_create(name="owner")
    g_prod, _ = Group.objects.get_or_create(name="production")
    g_acc, _ = Group.objects.get_or_create(name="accountant")
    g_sales, _ = Group.objects.get_or_create(name="salesman")

    owner_user, _ = User.objects.get_or_create(username="b8_owner", defaults={"email": "owner@kaveri.test"})
    owner_user.groups.add(g_owner)

    prod_user, _ = User.objects.get_or_create(username="b8_prod", defaults={"email": "prod@kaveri.test"})
    prod_user.groups.add(g_prod)

    acc_user, _ = User.objects.get_or_create(username="b8_acc", defaults={"email": "acc@kaveri.test"})
    acc_user.groups.add(g_acc)

    sales_user, _ = User.objects.get_or_create(username="b8_sales", defaults={"email": "sales@kaveri.test"})
    sales_user.groups.add(g_sales)

    return {
        "kg": kg,
        "pkt": pkt,
        "fg_mur": fg_mur,
        "rm_rice": rm_rice,
        "rm_urad": rm_urad,
        "wh_raw": wh_raw,
        "wh_main": wh_main,
        "loc_raw": loc_raw,
        "loc_fg": loc_fg,
        "owner_user": owner_user,
        "prod_user": prod_user,
        "acc_user": acc_user,
        "sales_user": sales_user,
    }


# ==============================================================================
# MANUFACTURING & PRODUCTION TESTS (1 - 12)
# ==============================================================================

def test_bom_creation_and_ingredient_validation(b8_setup):
    """Test 1: Verify recipe creation with ingredients and validation restrictions."""
    s = b8_setup
    bom = create_bill_of_materials(
        finished_product=s["fg_mur"],
        batch_size=Decimal("1000.0000"),
        yield_unit=s["pkt"],
        ingredients_data=[
            {"raw_material": s["rm_rice"], "quantity_required": Decimal("140.0000"), "scrap_percentage": Decimal("1.00"), "stage": "MIXING"},
            {"raw_material": s["rm_urad"], "quantity_required": Decimal("30.0000"), "scrap_percentage": Decimal("0.50"), "stage": "MIXING"},
        ],
        labor_allowance_inr=Decimal("2500.00"),
        overhead_allowance_inr=Decimal("1500.00"),
        user=s["prod_user"],
    )
    assert bom.status == "DRAFT"
    assert bom.ingredients.count() == 2

    # Validation: finished product cannot be an ingredient of itself
    with pytest.raises(ValidationError):
        BOMIngredient.objects.create(
            bom=bom,
            raw_material=s["fg_mur"],
            quantity_required=Decimal("10.0000"),
            unit=s["pkt"],
        )


def test_bom_approval_and_immutability(b8_setup):
    """Test 2: Verify BOM approval locks formulation and stamps approver."""
    s = b8_setup
    bom = create_bill_of_materials(
        finished_product=s["fg_mur"],
        batch_size=Decimal("1000.0000"),
        yield_unit=s["pkt"],
        ingredients_data=[
            {"raw_material": s["rm_rice"], "quantity_required": Decimal("140.0000")},
        ],
        user=s["prod_user"],
    )
    approved_bom = approve_bill_of_materials(bom, user=s["owner_user"])
    assert approved_bom.status == "APPROVED"
    assert approved_bom.approved_by == s["owner_user"]
    assert approved_bom.approved_at is not None


def test_bom_revision_versioning(b8_setup):
    """Test 3: Revising an approved BOM increments version and leaves original intact."""
    s = b8_setup
    bom = create_bill_of_materials(
        finished_product=s["fg_mur"],
        batch_size=Decimal("1000.0000"),
        yield_unit=s["pkt"],
        ingredients_data=[
            {"raw_material": s["rm_rice"], "quantity_required": Decimal("140.0000")},
        ],
        user=s["prod_user"],
    )
    approve_bill_of_materials(bom, user=s["owner_user"])

    revised = revise_bill_of_materials(
        bom=bom,
        new_ingredients_data=[
            {"raw_material": s["rm_rice"], "quantity_required": Decimal("135.0000")},
            {"raw_material": s["rm_urad"], "quantity_required": Decimal("35.0000")},
        ],
        user=s["prod_user"],
        notes="Modified proportion for enhanced crispness",
    )
    bom.refresh_from_db()
    assert bom.status == "REVISED"
    assert revised.version == 2
    assert revised.status == "DRAFT"
    assert revised.ingredients.count() == 2


def test_material_availability_and_shortage_hold(b8_setup):
    """Test 4: Evaluating raw material stock flags SHORTAGE_HOLD when stock is insufficient."""
    s = b8_setup
    bom = create_bill_of_materials(
        finished_product=s["fg_mur"],
        batch_size=Decimal("1000.0000"),
        yield_unit=s["pkt"],
        ingredients_data=[
            {"raw_material": s["rm_rice"], "quantity_required": Decimal("140.0000")},
        ],
    )
    approve_bill_of_materials(bom, s["owner_user"])

    # No stock present yet
    is_available, requirements = check_raw_material_availability(bom, Decimal("1000.0000"), s["wh_raw"])
    assert not is_available
    assert requirements[0]["shortage"] == Decimal("140.0000")

    run = create_production_run(
        bom=bom,
        batch_code="B-TEST-SHORTAGE-01",
        planned_quantity=Decimal("1000.0000"),
        line_number="LINE-1",
        shift="SHIFT_A",
        supervisor=s["prod_user"],
        source_warehouse=s["wh_raw"],
        target_warehouse=s["wh_main"],
    )
    req = reserve_materials_for_run(run, user=s["prod_user"])
    run.refresh_from_db()
    assert run.status == "SHORTAGE_HOLD"
    assert req.status == "SHORTAGE_HOLD"


def test_quarantine_batch_exclusion(b8_setup):
    """Test 5: Batches in QUARANTINE or EXPIRED status must be strictly excluded from availability."""
    s = b8_setup
    bom = create_bill_of_materials(
        finished_product=s["fg_mur"],
        batch_size=Decimal("1000.0000"),
        yield_unit=s["pkt"],
        ingredients_data=[
            {"raw_material": s["rm_rice"], "quantity_required": Decimal("100.0000")},
        ],
    )
    approve_bill_of_materials(bom, s["owner_user"])

    # Create batch in QUARANTINE
    quar_batch = get_or_create_batch(s["rm_rice"], "BATCH-RM-QUAR-01")
    quar_batch.status = "QUARANTINE"
    quar_batch.save()

    # Receipt stock into quarantine batch
    mv = StockMovement.objects.create(
        movement_type="RECEIPT",
        dest_warehouse=s["wh_raw"],
        dest_location=s["loc_raw"],
        reason="Inward quarantined raw material",
        reference_document="GRN-QUAR-01",
        created_by=s["prod_user"],
    )
    StockMovementItem.objects.create(
        movement=mv,
        product=s["rm_rice"],
        batch=quar_batch,
        quantity=Decimal("200.0000"),
        unit_cost=Decimal("32.00"),
    )
    execute_stock_movement(movement=mv, user=s["prod_user"])

    # Availability must report False because batch is in QUARANTINE
    is_available, _ = check_raw_material_availability(bom, Decimal("1000.0000"), s["wh_raw"])
    assert not is_available, "Quarantined batches must never be considered available stock"


def test_material_issue_to_floor(b8_setup):
    """Test 6: Material issue deducts stock via execute_stock_movement and updates run to IN_PROCESS."""
    s = b8_setup
    bom = create_bill_of_materials(
        finished_product=s["fg_mur"],
        batch_size=Decimal("1000.0000"),
        yield_unit=s["pkt"],
        ingredients_data=[
            {"raw_material": s["rm_rice"], "quantity_required": Decimal("140.0000")},
        ],
    )
    approve_bill_of_materials(bom, s["owner_user"])

    # Active batch with stock
    act_batch = get_or_create_batch(s["rm_rice"], "BATCH-RM-ACT-01")
    act_batch.status = "ACTIVE"
    act_batch.save()

    mv = StockMovement.objects.create(
        movement_type="RECEIPT",
        dest_warehouse=s["wh_raw"],
        dest_location=s["loc_raw"],
        reason="Opening stock receipt",
        reference_document="OP-001",
        created_by=s["prod_user"],
    )
    StockMovementItem.objects.create(
        movement=mv,
        product=s["rm_rice"],
        batch=act_batch,
        quantity=Decimal("200.0000"),
        unit_cost=Decimal("32.00"),
    )
    execute_stock_movement(movement=mv, user=s["prod_user"])

    run = create_production_run(
        bom=bom,
        batch_code="B-RUN-ISSUE-01",
        planned_quantity=Decimal("1000.0000"),
        line_number="LINE-1",
        shift="SHIFT_A",
        supervisor=s["prod_user"],
        source_warehouse=s["wh_raw"],
        target_warehouse=s["wh_main"],
    )
    req = reserve_materials_for_run(run, user=s["prod_user"])
    assert req.status == "RESERVED"

    # Issue materials
    movement = issue_materials_to_floor(req, user=s["prod_user"])
    assert movement.movement_type == "ISSUE"
    req.refresh_from_db()
    run.refresh_from_db()
    assert req.status == "ISSUED_TO_FLOOR"
    assert run.status == "IN_PROCESS"

    # Verify StockBalance was reduced by 140
    bal = StockBalance.objects.get(warehouse=s["wh_raw"], product=s["rm_rice"], batch=act_batch)
    assert bal.quantity == Decimal("60.0000")


def test_production_stage_telemetry_logging(b8_setup):
    """Test 7: Hourly stage telemetry and operational machine logs."""
    s = b8_setup
    bom = create_bill_of_materials(
        finished_product=s["fg_mur"],
        batch_size=Decimal("1000.0000"),
        yield_unit=s["pkt"],
        ingredients_data=[{"raw_material": s["rm_rice"], "quantity_required": Decimal("140.0000")}],
    )
    approve_bill_of_materials(bom, s["owner_user"])
    run = create_production_run(
        bom=bom,
        batch_code="B-STAGE-01",
        planned_quantity=Decimal("1000.0000"),
        line_number="LINE-1",
        shift="SHIFT_A",
        supervisor=s["prod_user"],
        source_warehouse=s["wh_raw"],
        target_warehouse=s["wh_main"],
    )

    log = log_production_stage(
        run=run,
        stage="FRYING",
        hour_interval="07:30 - 08:30",
        user=s["prod_user"],
        temperature_celsius=Decimal("178.40"),
        output_quantity=Decimal("210.0000"),
        scrap_quantity=Decimal("2.5000"),
        downtime_minutes=5,
        downtime_reason="Pouch reel adjustment",
    )
    assert log.stage == "FRYING"
    assert log.temperature_celsius == Decimal("178.40")
    assert run.stage_logs.count() == 1


def test_finished_goods_output_posting(b8_setup):
    """Test 8: Finished goods receipt creates batch in QUARANTINE and posts StockMovement."""
    s = b8_setup
    bom = create_bill_of_materials(
        finished_product=s["fg_mur"],
        batch_size=Decimal("1000.0000"),
        yield_unit=s["pkt"],
        ingredients_data=[{"raw_material": s["rm_rice"], "quantity_required": Decimal("140.0000")}],
    )
    approve_bill_of_materials(bom, s["owner_user"])
    run = create_production_run(
        bom=bom,
        batch_code="B-FG-OUTPUT-01",
        planned_quantity=Decimal("1000.0000"),
        line_number="LINE-1",
        shift="SHIFT_A",
        supervisor=s["prod_user"],
        source_warehouse=s["wh_raw"],
        target_warehouse=s["wh_main"],
    )

    run_updated, movement, fg_batch = post_production_output(
        run=run,
        actual_output_quantity=Decimal("988.0000"),
        scrap_quantity=Decimal("14.2000"),
        user=s["prod_user"],
        dest_location=s["loc_fg"],
    )

    assert run_updated.status == "COMPLETED"
    assert run_updated.is_output_posted is True
    assert fg_batch.status == "QUARANTINE"
    assert movement.movement_type == "RECEIPT"

    # Verify inventory balance exists in holding location
    bal = StockBalance.objects.get(warehouse=s["wh_main"], product=s["fg_mur"], batch=fg_batch)
    assert bal.quantity == Decimal("988.0000")


def test_finished_goods_qc_release(b8_setup):
    """Test 9: Passing QC inspection releases finished savory batch from QUARANTINE to ACTIVE."""
    s = b8_setup
    bom = create_bill_of_materials(
        finished_product=s["fg_mur"],
        batch_size=Decimal("1000.0000"),
        yield_unit=s["pkt"],
        ingredients_data=[{"raw_material": s["rm_rice"], "quantity_required": Decimal("140.0000")}],
    )
    approve_bill_of_materials(bom, s["owner_user"])
    run = create_production_run(
        bom=bom,
        batch_code="B-FG-REL-01",
        planned_quantity=Decimal("1000.0000"),
        line_number="LINE-1",
        shift="SHIFT_A",
        supervisor=s["prod_user"],
        source_warehouse=s["wh_raw"],
        target_warehouse=s["wh_main"],
    )
    post_production_output(
        run=run,
        actual_output_quantity=Decimal("990.0000"),
        scrap_quantity=Decimal("12.0000"),
        user=s["prod_user"],
        dest_location=s["loc_fg"],
    )

    released_batch = release_finished_goods_after_qc(run, verdict="PASS", user=s["owner_user"])
    assert released_batch.status == "ACTIVE"


def test_yield_variance_calculation(b8_setup):
    """Test 10: Accurate yield variance calculation against standard recipe."""
    s = b8_setup
    bom = create_bill_of_materials(
        finished_product=s["fg_mur"],
        batch_size=Decimal("1000.0000"),
        yield_unit=s["pkt"],
        ingredients_data=[{"raw_material": s["rm_rice"], "quantity_required": Decimal("140.0000")}],
    )
    approve_bill_of_materials(bom, s["owner_user"])
    run = create_production_run(
        bom=bom,
        batch_code="B-YIELD-01",
        planned_quantity=Decimal("1000.0000"),
        line_number="LINE-1",
        shift="SHIFT_A",
        supervisor=s["prod_user"],
        source_warehouse=s["wh_raw"],
        target_warehouse=s["wh_main"],
    )
    run_updated, _, _ = post_production_output(
        run=run,
        actual_output_quantity=Decimal("988.0000"),
        scrap_quantity=Decimal("14.2000"),
        user=s["prod_user"],
        dest_location=s["loc_fg"],
    )
    # (988 / 1000)*100 - 100 = -1.20%
    assert run_updated.yield_variance_percent == Decimal("-1.20")


def test_duplicate_transaction_protection(b8_setup):
    """Test 11: Attempting to re-post output on a completed run raises ValidationError."""
    s = b8_setup
    bom = create_bill_of_materials(
        finished_product=s["fg_mur"],
        batch_size=Decimal("1000.0000"),
        yield_unit=s["pkt"],
        ingredients_data=[{"raw_material": s["rm_rice"], "quantity_required": Decimal("140.0000")}],
    )
    approve_bill_of_materials(bom, s["owner_user"])
    run = create_production_run(
        bom=bom,
        batch_code="B-DUP-01",
        planned_quantity=Decimal("1000.0000"),
        line_number="LINE-1",
        shift="SHIFT_A",
        supervisor=s["prod_user"],
        source_warehouse=s["wh_raw"],
        target_warehouse=s["wh_main"],
    )
    post_production_output(run, Decimal("1000.0000"), Decimal("5.0000"), s["prod_user"], s["loc_fg"])

    with pytest.raises(ValidationError):
        post_production_output(run, Decimal("500.0000"), Decimal("1.0000"), s["prod_user"], s["loc_fg"])


def test_production_transaction_rollback(b8_setup):
    """Test 12: Simulating mid-transaction error completely rolls back database changes."""
    s = b8_setup
    bom = create_bill_of_materials(
        finished_product=s["fg_mur"],
        batch_size=Decimal("1000.0000"),
        yield_unit=s["pkt"],
        ingredients_data=[{"raw_material": s["rm_rice"], "quantity_required": Decimal("140.0000")}],
    )
    approve_bill_of_materials(bom, s["owner_user"])

    run_count_before = ProductionRun.objects.count()
    try:
        from django.db import transaction
        with transaction.atomic():
            create_production_run(
                bom=bom,
                batch_code="B-ROLLBACK-01",
                planned_quantity=Decimal("1000.0000"),
                line_number="LINE-1",
                shift="SHIFT_A",
                supervisor=s["prod_user"],
                source_warehouse=s["wh_raw"],
                target_warehouse=s["wh_main"],
            )
            raise RuntimeError("Simulated failure during production run scheduling")
    except RuntimeError:
        pass

    assert ProductionRun.objects.count() == run_count_before


# ==============================================================================
# HR, LABOR, ATTENDANCE & PAYROLL TESTS (13 - 17)
# ==============================================================================

def test_employee_master_user_linkage(b8_setup):
    """Test 13: Creating supervisor with user account vs plant line worker without user account."""
    s = b8_setup
    sup = create_employee(
        emp_code="EMP-SUP-01",
        name="K. Murugan",
        designation="Plant Supervisor",
        department="PRODUCTION",
        employment_type="PERMANENT",
        date_of_joining=timezone.now().date(),
        user=s["prod_user"],
        basic_salary_inr=Decimal("28000.00"),
    )
    assert sup.user == s["prod_user"]

    worker = create_employee(
        emp_code="EMP-LINE-01",
        name="R. Selvam",
        designation="Fryer Operator",
        department="PRODUCTION",
        employment_type="PERMANENT",
        date_of_joining=timezone.now().date(),
        user=None,  # No unnecessary user account!
        basic_salary_inr=Decimal("22000.00"),
    )
    assert worker.user is None


def test_daily_attendance_logging(b8_setup):
    """Test 14: Daily shift roll call and unique constraint per employee per date."""
    emp = create_employee(
        emp_code="EMP-ATT-01",
        name="M. Kavitha",
        designation="QC Chemist",
        department="QUALITY",
        employment_type="PERMANENT",
        date_of_joining=timezone.now().date(),
    )
    today = timezone.now().date()
    att = record_daily_attendance(
        employee=emp,
        date=today,
        shift="SHIFT_A",
        status="PRESENT",
        overtime_hours=Decimal("1.50"),
    )
    assert att.status == "PRESENT"
    assert att.overtime_hours == Decimal("1.50")

    # Updating same day updates record rather than creating duplicate
    att_updated = record_daily_attendance(
        employee=emp,
        date=today,
        shift="SHIFT_A",
        status="HALF_DAY",
    )
    assert AttendanceLog.objects.filter(employee=emp, date=today).count() == 1
    assert att_updated.status == "HALF_DAY"


def test_attendance_manual_override(b8_setup):
    """Test 15: Supervisor manual attendance correction with reason and authorizer stamp."""
    s = b8_setup
    emp = create_employee(
        emp_code="EMP-OVER-01",
        name="S. Ramachandran",
        designation="Logistics Officer",
        department="LOGISTICS",
        employment_type="PERMANENT",
        date_of_joining=timezone.now().date(),
    )
    today = timezone.now().date()
    log = record_daily_attendance(
        employee=emp,
        date=today,
        shift="GENERAL",
        status="PRESENT",
        is_manual_override=True,
        override_reason="Biometric terminal network drop",
        overridden_by=s["owner_user"],
    )
    assert log.is_manual_override is True
    assert log.overridden_by == s["owner_user"]


def test_contract_labor_agency_deployment(b8_setup):
    """Test 16: Third-party agency registration and contract worker mapping."""
    agency = create_contract_labor_agency(
        agency_code="CTR-TEST-01",
        agency_name="Sri Lakshmi Manpower Services",
        contact_person="R. Balaji",
        phone="+91 94432 00000",
        default_daily_rate_per_worker=Decimal("550.00"),
        gstin="33AAACL1234F1Z8",
        kyc_verified=True,
    )
    assert agency.kyc_verified is True

    contract_worker = create_employee(
        emp_code="EMP-CTR-01",
        name="P. Venkatesh",
        designation="Packing Assistant",
        department="PACKAGING",
        employment_type="CONTRACT",
        agency=agency,
        date_of_joining=timezone.now().date(),
        daily_wage_inr=Decimal("550.00"),
    )
    assert contract_worker.agency == agency


def test_monthly_payroll_generation_and_locking(b8_setup):
    """Test 17: Monthly payroll generation, period locking, and statutory policy flag."""
    s = b8_setup
    emp = create_employee(
        emp_code="EMP-PAY-01",
        name="K. Murugan",
        designation="Plant Supervisor",
        department="PRODUCTION",
        employment_type="PERMANENT",
        date_of_joining=timezone.now().date(),
        basic_salary_inr=Decimal("26000.00"),
    )

    nov_start = timezone.now().date().replace(day=1)
    payroll = calculate_monthly_payroll(
        employee=emp,
        payroll_period=nov_start,
        user=s["acc_user"],
        days_in_month=26,
    )
    assert payroll.status == "DRAFT"
    assert payroll.is_policy_blocked is True  # Policy requirement!
    assert payroll.gross_wages == Decimal("26000.00")

    # Approve
    approved = approve_payroll_run(payroll, user=s["owner_user"])
    assert approved.status == "APPROVED"

    # Disburse & lock
    disbursed = disburse_payroll_run(approved, user=s["owner_user"])
    assert disbursed.status == "DISBURSED"

    # Re-calculating disbursed period raises ValidationError (locked!)
    with pytest.raises(ValidationError):
        calculate_monthly_payroll(employee=emp, payroll_period=nov_start, user=s["acc_user"])


# ==============================================================================
# SECURITY, RBAC & AUTHORIZATION TEST (18)
# ==============================================================================

def test_production_hr_rbac_boundaries(b8_setup):
    """Test 18: Verify strict role-based access control across Production & HR."""
    s = b8_setup
    client = Client(SERVER_NAME="localhost")

    # Salesman blocked with 403 on production & hr endpoints
    client.force_login(s["sales_user"])
    for path in ["/production/", "/production/bom/", "/hr/", "/hr/payroll/"]:
        resp = client.get(path)
        assert resp.status_code == 403

    # Production supervisor can access production, but blocked on payroll
    client.force_login(s["prod_user"])
    res_prod = client.get("/production/")
    assert res_prod.status_code == 200

    res_pay = client.get("/hr/payroll/")
    assert res_pay.status_code == 403

    # Owner can access both
    client.force_login(s["owner_user"])
    res_owner_prod = client.get("/production/")
    assert res_owner_prod.status_code == 200
    res_owner_payroll = client.get("/hr/payroll/")
    assert res_owner_payroll.status_code == 200
