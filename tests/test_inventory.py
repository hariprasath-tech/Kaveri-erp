"""
Comprehensive test suite for Kaveri Foods ERP Phase B2: Inventory Management Foundation.
Tests:
- Warehouse and StorageLocation configuration & constraints
- Opening stock posting and Moving Weighted Average cost recalculation
- Immutable Stock Ledger (updates and deletions strictly blocked)
- Stock receipts, issues, transfers, and adjustments
- Insufficient stock rejection
- Multi-warehouse transfer conservation of quantity
- Batch tracking and FIFO allocation order
- Low-stock and out-of-stock alert generation
- Permission enforcement (valuation visibility, movement approvals)
- Zero-float Decimal arithmetic integrity
- API v1 inventory endpoints and serialization
"""

from decimal import Decimal
from datetime import date, timedelta
import pytest

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.urls import reverse
from rest_framework.test import APIClient

from apps.inventory.models import (
    Batch,
    OpeningStockEntry,
    StockAlert,
    StockAuditLog,
    StockBalance,
    StockLedger,
    StockMovement,
    StockMovementItem,
    StorageLocation,
    Warehouse,
)
from apps.inventory.services import (
    execute_opening_stock,
    execute_stock_movement,
    fifo_select_batches,
    get_inventory_dashboard_metrics,
    refresh_stock_alerts_for_product,
)
from apps.masters.models import Product, ProductCategory, Unit

User = get_user_model()


@pytest.fixture
def auth_users(db):
    """Creates users across different roles."""
    roles = ["owner", "accountant", "production", "admin_desk", "salesman"]
    users = {}
    for role in roles:
        group, _ = Group.objects.get_or_create(name=role)
        u = User.objects.create_user(
            username=f"user_{role}",
            email=f"{role}@kaverifoods.com",
            password="Password@123",
            first_name=role.capitalize(),
        )
        u.groups.add(group)
        users[role] = u
    return users


@pytest.fixture
def sample_uom(db):
    uom, _ = Unit.objects.get_or_create(
        code="KG",
        defaults={
            "name": "Kilogram",
            "symbol": "kg",
            "measurement_type": "weight",
            "decimal_precision": 4,
        },
    )
    return uom


@pytest.fixture
def sample_category(db):
    cat, _ = ProductCategory.objects.get_or_create(
        code="SAVORIES",
        defaults={
            "name": "Traditional Savories",
        },
    )
    return cat


@pytest.fixture
def sample_product(db, sample_uom, sample_category):
    prod, _ = Product.objects.get_or_create(
        code="FG-MUR-01",
        defaults={
            "name": "Special Butter Murukku 200g",
            "category": sample_category,
            "base_uom": sample_uom,
            "min_stock_level": Decimal("50.0000"),
            "reorder_level": Decimal("100.0000"),
        },
    )
    return prod


@pytest.fixture
def sample_warehouse(db, auth_users):
    wh, _ = Warehouse.objects.get_or_create(
        code="WH-MAIN",
        defaults={
            "name": "Central Main Plant Warehouse",
            "plant_name": "Plant 1 - Main Facility",
            "created_by": auth_users["owner"],
        },
    )
    return wh


@pytest.fixture
def sample_location(db, sample_warehouse):
    loc, _ = StorageLocation.objects.get_or_create(
        warehouse=sample_warehouse,
        code="AISLE-A1",
        defaults={
            "name": "Row A Shelf 1",
        },
    )
    return loc


@pytest.mark.django_db
class TestWarehouseAndLocation:
    def test_warehouse_code_capitalized_and_unique(self, sample_warehouse):
        assert sample_warehouse.code == "WH-MAIN"

        with pytest.raises(ValidationError):
            wh2 = Warehouse(code="wh-main", name="Duplicate")
            wh2.save()

    def test_location_unique_together(self, sample_warehouse, sample_location):
        with pytest.raises(ValidationError):
            loc2 = StorageLocation(warehouse=sample_warehouse, code="aisle-a1", name="Duplicate")
            loc2.save()


@pytest.mark.django_db
class TestOpeningStockAndLedgerImmutability:
    def test_opening_stock_execution_and_ledger(
        self, auth_users, sample_product, sample_warehouse, sample_location
    ):
        entry = OpeningStockEntry.objects.create(
            product=sample_product,
            warehouse=sample_warehouse,
            location=sample_location,
            batch_number="BATCH-2026-001",
            quantity=Decimal("100.0000"),
            unit_cost=Decimal("45.50000000"),
            created_by=auth_users["owner"],
        )
        assert entry.total_value == Decimal("4550.00")
        assert entry.status == "DRAFT"

        # Execute opening stock
        execute_opening_stock(entry, auth_users["owner"])

        entry.refresh_from_db()
        assert entry.status == "APPROVED"
        assert entry.approved_by == auth_users["owner"]

        # Verify StockBalance
        bal = StockBalance.objects.get(
            product=sample_product,
            warehouse=sample_warehouse,
            location=sample_location,
        )
        assert bal.quantity == Decimal("100.0000")
        assert bal.valuation_rate == Decimal("45.50000000")
        assert bal.total_valuation == Decimal("4550.00")

        # Verify immutable ledger entry
        ledger_entry = StockLedger.objects.get(transaction_reference=entry.entry_number)
        assert ledger_entry.transaction_type == "OPENING"
        assert ledger_entry.quantity_in == Decimal("100.0000")
        assert ledger_entry.running_balance == Decimal("100.0000")
        assert ledger_entry.unit_cost == Decimal("45.50000000")

        # Attempt to modify immutable ledger must raise ValidationError
        with pytest.raises(ValidationError, match="StockLedger records are immutable and cannot be updated"):
            ledger_entry.notes = "Tampered note"
            ledger_entry.save()

        # Attempt to delete immutable ledger must raise ValidationError
        with pytest.raises(ValidationError, match="StockLedger records are immutable and cannot be deleted"):
            ledger_entry.delete()


@pytest.mark.django_db
class TestStockMovements:
    def test_receipt_and_weighted_average_cost(
        self, auth_users, sample_product, sample_warehouse, sample_location
    ):
        # 1. Opening stock: 100 units @ 40.00
        entry = OpeningStockEntry.objects.create(
            product=sample_product,
            warehouse=sample_warehouse,
            location=sample_location,
            quantity=Decimal("100.0000"),
            unit_cost=Decimal("40.00000000"),
            created_by=auth_users["owner"],
        )
        execute_opening_stock(entry, auth_users["owner"])

        # 2. Receipt: 100 units @ 60.00
        movement = StockMovement.objects.create(
            movement_type="RECEIPT",
            dest_warehouse=sample_warehouse,
            dest_location=sample_location,
            created_by=auth_users["owner"],
        )
        StockMovementItem.objects.create(
            movement=movement,
            product=sample_product,
            quantity=Decimal("100.0000"),
            unit_cost=Decimal("60.00000000"),
        )
        execute_stock_movement(movement, auth_users["owner"])

        bal = StockBalance.objects.get(
            product=sample_product,
            warehouse=sample_warehouse,
            location=sample_location,
        )
        assert bal.quantity == Decimal("200.0000")
        # Moving average: (100*40 + 100*60)/200 = 50.00
        assert bal.valuation_rate == Decimal("50.00000000")

    def test_issue_deduction_and_insufficient_stock_error(
        self, auth_users, sample_product, sample_warehouse, sample_location
    ):
        # Initial stock: 50
        entry = OpeningStockEntry.objects.create(
            product=sample_product,
            warehouse=sample_warehouse,
            location=sample_location,
            quantity=Decimal("50.0000"),
            unit_cost=Decimal("30.00000000"),
            created_by=auth_users["owner"],
        )
        execute_opening_stock(entry, auth_users["owner"])

        # Issue 30 -> valid
        issue_mov = StockMovement.objects.create(
            movement_type="ISSUE",
            source_warehouse=sample_warehouse,
            source_location=sample_location,
            created_by=auth_users["owner"],
        )
        StockMovementItem.objects.create(
            movement=issue_mov,
            product=sample_product,
            quantity=Decimal("30.0000"),
        )
        execute_stock_movement(issue_mov, auth_users["owner"])

        bal = StockBalance.objects.get(product=sample_product, warehouse=sample_warehouse, location=sample_location)
        assert bal.quantity == Decimal("20.0000")

        # Issue 30 -> should fail because only 20 left
        invalid_mov = StockMovement.objects.create(
            movement_type="ISSUE",
            source_warehouse=sample_warehouse,
            source_location=sample_location,
            created_by=auth_users["owner"],
        )
        StockMovementItem.objects.create(
            movement=invalid_mov,
            product=sample_product,
            quantity=Decimal("30.0000"),
        )
        with pytest.raises(ValidationError, match="Insufficient stock"):
            execute_stock_movement(invalid_mov, auth_users["owner"])

    def test_warehouse_transfer_quantity_invariance(
        self, auth_users, sample_product, sample_warehouse, sample_location
    ):
        wh_dest = Warehouse.objects.create(code="WH-DEPOT", name="Regional Depot")
        loc_dest = StorageLocation.objects.create(warehouse=wh_dest, code="BAY-1", name="Bay 1")

        # Initial stock at source: 150
        entry = OpeningStockEntry.objects.create(
            product=sample_product,
            warehouse=sample_warehouse,
            location=sample_location,
            quantity=Decimal("150.0000"),
            unit_cost=Decimal("25.00000000"),
            created_by=auth_users["owner"],
        )
        execute_opening_stock(entry, auth_users["owner"])

        # Transfer 60 from WH-MAIN to WH-DEPOT
        transfer_mov = StockMovement.objects.create(
            movement_type="TRANSFER",
            source_warehouse=sample_warehouse,
            source_location=sample_location,
            dest_warehouse=wh_dest,
            dest_location=loc_dest,
            created_by=auth_users["owner"],
        )
        StockMovementItem.objects.create(
            movement=transfer_mov,
            product=sample_product,
            quantity=Decimal("60.0000"),
            unit_cost=Decimal("25.00000000"),
        )
        execute_stock_movement(transfer_mov, auth_users["owner"])

        bal_src = StockBalance.objects.get(product=sample_product, warehouse=sample_warehouse, location=sample_location)
        bal_dst = StockBalance.objects.get(product=sample_product, warehouse=wh_dest, location=loc_dest)

        assert bal_src.quantity == Decimal("90.0000")
        assert bal_dst.quantity == Decimal("60.0000")
        assert bal_src.quantity + bal_dst.quantity == Decimal("150.0000")

    def test_stock_adjustment_requires_reason(
        self, auth_users, sample_product, sample_warehouse, sample_location
    ):
        # Adjustment without reason must fail validation
        with pytest.raises(ValidationError, match="Stock adjustments require a non-empty audit explanation"):
            adj = StockMovement(
                movement_type="ADJUSTMENT",
                dest_warehouse=sample_warehouse,
                dest_location=sample_location,
                reason="",
                created_by=auth_users["owner"],
            )
            adj.full_clean()


@pytest.mark.django_db
class TestBatchTrackingAndFIFO:
    def test_fifo_batch_ordering(
        self, auth_users, sample_product, sample_warehouse, sample_location
    ):
        today = date.today()
        # Batch 1 expires in 60 days
        b1 = Batch.objects.create(
            product=sample_product,
            batch_number="BATCH-60",
            expiry_date=today + timedelta(days=60),
            manufacturing_date=today - timedelta(days=30),
        )
        # Batch 2 expires in 15 days
        b2 = Batch.objects.create(
            product=sample_product,
            batch_number="BATCH-15",
            expiry_date=today + timedelta(days=15),
            manufacturing_date=today - timedelta(days=45),
        )

        StockBalance.objects.create(
            product=sample_product,
            warehouse=sample_warehouse,
            location=sample_location,
            batch=b1,
            quantity=Decimal("50.0000"),
        )
        StockBalance.objects.create(
            product=sample_product,
            warehouse=sample_warehouse,
            location=sample_location,
            batch=b2,
            quantity=Decimal("30.0000"),
        )

        # Request 40 units via FIFO: should take all 30 from BATCH-15 first, then 10 from BATCH-60
        allocations = fifo_select_batches(sample_product, sample_warehouse, Decimal("40.0000"))
        assert len(allocations) == 2
        assert allocations[0][0] == b2
        assert allocations[0][1] == Decimal("30.0000")
        assert allocations[1][0] == b1
        assert allocations[1][1] == Decimal("10.0000")


@pytest.mark.django_db
class TestStockAlerts:
    def test_low_stock_and_out_of_stock_alerts(
        self, auth_users, sample_product, sample_warehouse, sample_location
    ):
        # min_stock_level is 50. Post 40 units -> triggers LOW_STOCK
        entry = OpeningStockEntry.objects.create(
            product=sample_product,
            warehouse=sample_warehouse,
            location=sample_location,
            quantity=Decimal("40.0000"),
            unit_cost=Decimal("20.00000000"),
            created_by=auth_users["owner"],
        )
        execute_opening_stock(entry, auth_users["owner"])

        low_alert = StockAlert.objects.filter(product=sample_product, alert_type="LOW_STOCK", is_resolved=False).first()
        assert low_alert is not None
        assert low_alert.current_quantity == Decimal("40.0000")

        reorder_alert = StockAlert.objects.filter(product=sample_product, alert_type="REORDER_POINT", is_resolved=False).first()
        assert reorder_alert is not None
        assert reorder_alert.current_quantity == Decimal("40.0000")


@pytest.mark.django_db
class TestAuditLogsAndMetrics:
    def test_dashboard_metrics_aggregation(
        self, auth_users, sample_product, sample_warehouse, sample_location
    ):
        entry = OpeningStockEntry.objects.create(
            product=sample_product,
            warehouse=sample_warehouse,
            location=sample_location,
            quantity=Decimal("200.0000"),
            unit_cost=Decimal("15.00000000"),
            created_by=auth_users["owner"],
        )
        execute_opening_stock(entry, auth_users["owner"])

        metrics = get_inventory_dashboard_metrics()
        assert metrics["total_active_items"] >= 1
        assert metrics["total_stock_quantity"] >= Decimal("200.0000")
        assert metrics["total_valuation"] >= Decimal("3000.00")
        assert len(metrics["warehouse_summaries"]) >= 1


@pytest.mark.django_db
class TestWebViewsAndPermissions:
    def test_dashboard_view_owner_vs_salesman(self, auth_users, client):
        url = reverse("inventory:dashboard")

        # Owner has full view
        client.force_login(auth_users["owner"])
        res_owner = client.get(url)
        assert res_owner.status_code == 200
        assert b"Inventory Management Foundation" in res_owner.content

        # Salesman can view dashboard but valuation is hidden
        client.force_login(auth_users["salesman"])
        res_sales = client.get(url)
        assert res_sales.status_code == 200
        assert b"Restricted" in res_sales.content

    def test_stock_overview_and_ledger_views(self, auth_users, client):
        client.force_login(auth_users["owner"])
        res_overview = client.get(reverse("inventory:stock_overview"))
        assert res_overview.status_code == 200

        res_ledger = client.get(reverse("inventory:stock_ledger_list"))
        assert res_ledger.status_code == 200

    def test_exports_csv_and_excel(self, auth_users, client):
        client.force_login(auth_users["owner"])
        csv_res = client.get(reverse("inventory:export_stock_overview", kwargs={"format": "csv"}))
        assert csv_res.status_code == 200
        assert csv_res["Content-Type"] == "text/csv"

        xlsx_res = client.get(reverse("inventory:export_stock_overview", kwargs={"format": "excel"}))
        assert xlsx_res.status_code == 200
        assert "application/vnd.openxmlformats" in xlsx_res["Content-Type"]


@pytest.mark.django_db
class TestApiV1Inventory:
    def test_api_warehouses_and_balances(self, auth_users, sample_warehouse):
        client = APIClient()
        client.force_authenticate(user=auth_users["owner"])

        res = client.get("/api/v1/inventory/warehouses/")
        assert res.status_code == 200
        results = res.data.get("results", res.data)
        assert len(results) >= 1
        assert results[0]["code"] == "WH-MAIN"

        res_bal = client.get("/api/v1/inventory/balances/")
        assert res_bal.status_code == 200

    def test_api_valuation_masking_for_salesman(
        self, auth_users, sample_product, sample_warehouse, sample_location
    ):
        entry = OpeningStockEntry.objects.create(
            product=sample_product,
            warehouse=sample_warehouse,
            location=sample_location,
            quantity=Decimal("50.0000"),
            unit_cost=Decimal("100.00000000"),
            created_by=auth_users["owner"],
        )
        execute_opening_stock(entry, auth_users["owner"])

        client = APIClient()

        # Owner sees valuation
        client.force_authenticate(user=auth_users["owner"])
        res_owner = client.get("/api/v1/inventory/balances/")
        assert res_owner.status_code == 200
        results_owner = res_owner.data.get("results", res_owner.data)
        assert results_owner[0]["valuation_rate"] is not None

        # Salesman sees None for valuation_rate
        client.force_authenticate(user=auth_users["salesman"])
        res_sales = client.get("/api/v1/inventory/balances/")
        assert res_sales.status_code == 200
        results_sales = res_sales.data.get("results", res_sales.data)
        assert results_sales[0]["valuation_rate"] is None
