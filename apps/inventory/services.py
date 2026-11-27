"""
Business services, transaction execution, inventory valuation, FIFO allocation,
alert management, and immutable ledger operations for Kaveri Foods ERP.
All calculations strictly enforce Python Decimal arithmetic.
"""

from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F, Q, Sum
from django.utils import timezone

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
from apps.inventory.realtime import broadcast_inventory_event
from apps.masters.models import Product

QTY_PRECISION = Decimal("0.0001")
RATE_PRECISION = Decimal("0.00000001")
MONEY_PRECISION = Decimal("0.01")


def get_client_ip(request) -> str:
    """Extracts client IP address safely from request."""
    if not request:
        return ""
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")


def record_stock_audit(
    user,
    action: str,
    entity_type: str,
    entity_id: str | int,
    entity_name: str,
    changes: dict[str, Any] | None = None,
    request=None,
) -> StockAuditLog:
    """Creates an immutable audit log entry for inventory actions."""
    ip = get_client_ip(request) if request else None
    return StockAuditLog.objects.create(
        user=user if user and user.is_authenticated else None,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        entity_name=str(entity_name)[:255],
        changes=changes or {},
        ip_address=ip,
    )


def get_or_create_batch(
    product: Product,
    batch_number: str,
    manufacturing_date=None,
    expiry_date=None,
    supplier_batch_number: str = "",
) -> Batch:
    """Retrieves or creates a batch record for a product."""
    clean_number = batch_number.strip().upper()
    batch, created = Batch.objects.get_or_create(
        product=product,
        batch_number=clean_number,
        defaults={
            "manufacturing_date": manufacturing_date,
            "expiry_date": expiry_date,
            "supplier_batch_number": supplier_batch_number,
            "status": "ACTIVE",
        },
    )
    if not created and (manufacturing_date or expiry_date):
        updated = False
        if manufacturing_date and not batch.manufacturing_date:
            batch.manufacturing_date = manufacturing_date
            updated = True
        if expiry_date and not batch.expiry_date:
            batch.expiry_date = expiry_date
            updated = True
        if updated:
            batch.save()
    return batch


def execute_opening_stock(
    entry: OpeningStockEntry,
    user,
    request=None,
) -> StockLedger:
    """
    Approves an OpeningStockEntry, updates on-hand stock balance,
    records immutable stock ledger, and generates real-time event.
    Must be executed inside transaction.atomic().
    """
    with transaction.atomic():
        # Prevent re-approval
        entry_locked = OpeningStockEntry.objects.select_for_update().get(pk=entry.pk)
        if entry_locked.status == "APPROVED":
            raise ValidationError(f"Opening stock entry {entry_locked.entry_number} is already approved.")

        # Batch resolution
        batch = None
        if entry_locked.batch_number:
            batch = get_or_create_batch(
                product=entry_locked.product,
                batch_number=entry_locked.batch_number,
                manufacturing_date=entry_locked.manufacturing_date,
                expiry_date=entry_locked.expiry_date,
            )

        # Acquire lock on StockBalance row (or create)
        balance, _ = StockBalance.objects.select_for_update().get_or_create(
            product=entry_locked.product,
            warehouse=entry_locked.warehouse,
            location=entry_locked.location,
            batch=batch,
            defaults={
                "quantity": Decimal("0.0000"),
                "allocated_quantity": Decimal("0.0000"),
                "valuation_rate": entry_locked.unit_cost,
            },
        )

        old_qty = balance.quantity
        old_rate = balance.valuation_rate
        in_qty = entry_locked.quantity
        in_cost = entry_locked.unit_cost

        # Calculate new moving weighted average cost rate
        new_total_qty = old_qty + in_qty
        if new_total_qty > Decimal("0.0000"):
            total_val = (old_qty * old_rate) + (in_qty * in_cost)
            new_rate = (total_val / new_total_qty).quantize(RATE_PRECISION, rounding=ROUND_HALF_UP)
        else:
            new_rate = in_cost

        balance.quantity = new_total_qty
        balance.valuation_rate = new_rate
        balance.save()

        # Immutable Ledger Entry
        total_cost = (in_qty * in_cost).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP)
        ledger_entry = StockLedger.objects.create(
            transaction_reference=entry_locked.entry_number,
            product=entry_locked.product,
            warehouse=entry_locked.warehouse,
            location=entry_locked.location,
            batch=batch,
            transaction_type="OPENING",
            reference_document=entry_locked.reference_number or entry_locked.entry_number,
            quantity_in=in_qty,
            quantity_out=Decimal("0.0000"),
            unit_cost=in_cost,
            total_cost=total_cost,
            running_balance=balance.quantity,
            created_by=user,
            approved_by=user,
            notes=f"Opening stock balance: {entry_locked.notes}",
        )

        entry_locked.status = "APPROVED"
        entry_locked.approved_by = user
        entry_locked.approved_at = timezone.now()
        entry_locked.save()

        # Refresh alert state
        refresh_stock_alerts_for_product(entry_locked.product, entry_locked.warehouse)

        # Audit
        record_stock_audit(
            user=user,
            action="OPENING_STOCK_APPROVED",
            entity_type="OpeningStockEntry",
            entity_id=entry_locked.entry_number,
            entity_name=f"{entry_locked.product.code} (+{in_qty})",
            changes={
                "quantity": str(in_qty),
                "unit_cost": str(in_cost),
                "warehouse": entry_locked.warehouse.code,
                "running_balance": str(balance.quantity),
            },
            request=request,
        )

        # Real-time event after commit
        transaction.on_commit(
            lambda: broadcast_inventory_event(
                action="opening_stock_approved",
                record_id=entry_locked.entry_number,
                extra={
                    "product_code": entry_locked.product.code,
                    "warehouse_code": entry_locked.warehouse.code,
                    "quantity": str(in_qty),
                    "running_balance": str(balance.quantity),
                },
            )
        )

        return ledger_entry


def execute_stock_movement(
    movement: StockMovement,
    user,
    request=None,
    allow_negative_stock: bool = False,
) -> list[StockLedger]:
    """
    Executes a complete stock movement (RECEIPT, ISSUE, TRANSFER, ADJUSTMENT, RETURN).
    Maintains concurrency safety via select_for_update in deterministic ordering.
    Generates corresponding StockLedger entries and updates StockBalance rows transactionally.
    """
    with transaction.atomic():
        mv_locked = StockMovement.objects.select_for_update().get(pk=movement.pk)
        if mv_locked.status == "APPROVED":
            raise ValidationError(f"Stock movement {mv_locked.movement_number} has already been approved.")

        items = list(mv_locked.items.select_related("product", "batch").all())
        if not items:
            raise ValidationError("Stock movement contains no line items to execute.")

        ledger_entries: list[StockLedger] = []
        movement_type = mv_locked.movement_type

        # Sort items deterministically by (product_id, batch_id) to avoid lock deadlocks
        items.sort(key=lambda it: (it.product_id, it.batch_id or 0, it.pk))

        for item in items:
            prod = item.product
            batch = item.batch
            qty = item.quantity
            cost = item.unit_cost

            if movement_type == "RECEIPT":
                # Inbound stock to destination warehouse
                dest_wh = mv_locked.dest_warehouse
                dest_loc = mv_locked.dest_location
                if not dest_wh:
                    raise ValidationError("Destination warehouse is required for Stock Receipt.")

                dest_bal, _ = StockBalance.objects.select_for_update().get_or_create(
                    product=prod,
                    warehouse=dest_wh,
                    location=dest_loc,
                    batch=batch,
                    defaults={
                        "quantity": Decimal("0.0000"),
                        "allocated_quantity": Decimal("0.0000"),
                        "valuation_rate": cost,
                    },
                )

                old_qty = dest_bal.quantity
                old_rate = dest_bal.valuation_rate
                new_qty = old_qty + qty

                if new_qty > Decimal("0.0000"):
                    total_val = (old_qty * old_rate) + (qty * cost)
                    new_rate = (total_val / new_qty).quantize(RATE_PRECISION, rounding=ROUND_HALF_UP)
                else:
                    new_rate = cost

                dest_bal.quantity = new_qty
                dest_bal.valuation_rate = new_rate
                dest_bal.save()

                item_total_cost = (qty * cost).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP)
                le = StockLedger.objects.create(
                    transaction_reference=mv_locked.movement_number,
                    product=prod,
                    warehouse=dest_wh,
                    location=dest_loc,
                    batch=batch,
                    transaction_type="RECEIPT",
                    reference_document=mv_locked.reference_document or mv_locked.movement_number,
                    quantity_in=qty,
                    quantity_out=Decimal("0.0000"),
                    unit_cost=cost,
                    total_cost=item_total_cost,
                    running_balance=dest_bal.quantity,
                    created_by=user,
                    approved_by=user,
                    notes=item.notes or mv_locked.notes,
                )
                ledger_entries.append(le)
                refresh_stock_alerts_for_product(prod, dest_wh)

            elif movement_type == "ISSUE":
                # Outbound stock from source warehouse
                src_wh = mv_locked.source_warehouse
                src_loc = mv_locked.source_location
                if not src_wh:
                    raise ValidationError("Source warehouse is required for Stock Issue.")

                src_bal, _ = StockBalance.objects.select_for_update().get_or_create(
                    product=prod,
                    warehouse=src_wh,
                    location=src_loc,
                    batch=batch,
                    defaults={
                        "quantity": Decimal("0.0000"),
                        "allocated_quantity": Decimal("0.0000"),
                        "valuation_rate": prod.standard_cost,
                    },
                )

                if src_bal.available_quantity < qty and not allow_negative_stock:
                    raise ValidationError(
                        f"Insufficient stock for {prod.name} [{prod.code}] at {src_wh.code}. "
                        f"Available: {src_bal.available_quantity}, Requested: {qty}"
                    )

                src_bal.quantity -= qty
                src_bal.save()

                val_rate = src_bal.valuation_rate or prod.standard_cost
                item_total_cost = (qty * val_rate).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP)

                le = StockLedger.objects.create(
                    transaction_reference=mv_locked.movement_number,
                    product=prod,
                    warehouse=src_wh,
                    location=src_loc,
                    batch=batch,
                    transaction_type="ISSUE",
                    reference_document=mv_locked.reference_document or mv_locked.movement_number,
                    quantity_in=Decimal("0.0000"),
                    quantity_out=qty,
                    unit_cost=val_rate,
                    total_cost=item_total_cost,
                    running_balance=src_bal.quantity,
                    created_by=user,
                    approved_by=user,
                    notes=item.notes or mv_locked.notes,
                )
                ledger_entries.append(le)
                refresh_stock_alerts_for_product(prod, src_wh)

            elif movement_type == "TRANSFER":
                # Inter-warehouse or Inter-location transfer: debit source, credit destination
                src_wh = mv_locked.source_warehouse
                src_loc = mv_locked.source_location
                dest_wh = mv_locked.dest_warehouse
                dest_loc = mv_locked.dest_location

                if not src_wh or not dest_wh:
                    raise ValidationError("Both source and destination warehouses are required for Stock Transfer.")

                # Lock balances in deterministic order to prevent deadlocks
                wh_pairs = sorted(
                    [(src_wh, src_loc, "SRC"), (dest_wh, dest_loc, "DEST")],
                    key=lambda x: (x[0].pk, x[1].pk if x[1] else 0),
                )

                bal_map = {}
                for wh, loc, label in wh_pairs:
                    bal, _ = StockBalance.objects.select_for_update().get_or_create(
                        product=prod,
                        warehouse=wh,
                        location=loc,
                        batch=batch,
                        defaults={
                            "quantity": Decimal("0.0000"),
                            "allocated_quantity": Decimal("0.0000"),
                            "valuation_rate": prod.standard_cost,
                        },
                    )
                    bal_map[label] = bal

                src_bal = bal_map["SRC"]
                dest_bal = bal_map["DEST"]

                if src_bal.available_quantity < qty and not allow_negative_stock:
                    raise ValidationError(
                        f"Insufficient stock for {prod.name} at {src_wh.code} for transfer. "
                        f"Available: {src_bal.available_quantity}, Required: {qty}"
                    )

                val_rate = src_bal.valuation_rate or prod.standard_cost

                # Deduct source
                src_bal.quantity -= qty
                src_bal.save()

                le_out = StockLedger.objects.create(
                    transaction_reference=mv_locked.movement_number,
                    product=prod,
                    warehouse=src_wh,
                    location=src_loc,
                    batch=batch,
                    transaction_type="TRANSFER_OUT",
                    reference_document=mv_locked.reference_document or mv_locked.movement_number,
                    quantity_in=Decimal("0.0000"),
                    quantity_out=qty,
                    unit_cost=val_rate,
                    total_cost=(qty * val_rate).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP),
                    running_balance=src_bal.quantity,
                    created_by=user,
                    approved_by=user,
                    notes=f"Transfer to {dest_wh.code}: {item.notes}",
                )
                ledger_entries.append(le_out)

                # Credit destination (preserve transferred valuation rate)
                old_dest_qty = dest_bal.quantity
                old_dest_rate = dest_bal.valuation_rate
                new_dest_qty = old_dest_qty + qty

                if new_dest_qty > Decimal("0.0000"):
                    total_dest_val = (old_dest_qty * old_dest_rate) + (qty * val_rate)
                    dest_bal.valuation_rate = (total_dest_val / new_dest_qty).quantize(
                        RATE_PRECISION, rounding=ROUND_HALF_UP
                    )
                else:
                    dest_bal.valuation_rate = val_rate

                dest_bal.quantity = new_dest_qty
                dest_bal.save()

                le_in = StockLedger.objects.create(
                    transaction_reference=mv_locked.movement_number,
                    product=prod,
                    warehouse=dest_wh,
                    location=dest_loc,
                    batch=batch,
                    transaction_type="TRANSFER_IN",
                    reference_document=mv_locked.reference_document or mv_locked.movement_number,
                    quantity_in=qty,
                    quantity_out=Decimal("0.0000"),
                    unit_cost=val_rate,
                    total_cost=(qty * val_rate).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP),
                    running_balance=dest_bal.quantity,
                    created_by=user,
                    approved_by=user,
                    notes=f"Transfer from {src_wh.code}: {item.notes}",
                )
                ledger_entries.append(le_in)

                refresh_stock_alerts_for_product(prod, src_wh)
                refresh_stock_alerts_for_product(prod, dest_wh)

            elif movement_type == "ADJUSTMENT":
                if not mv_locked.reason or not mv_locked.reason.strip():
                    raise ValidationError("Stock adjustments require a non-empty audit explanation.")
                # Stock Adjustment: positive (found / surplus) or negative (scrap / damaged / missing)
                target_wh = mv_locked.dest_warehouse or mv_locked.source_warehouse
                target_loc = mv_locked.dest_location or mv_locked.source_location
                if not target_wh:
                    raise ValidationError("Warehouse is required for Stock Adjustment.")

                bal, _ = StockBalance.objects.select_for_update().get_or_create(
                    product=prod,
                    warehouse=target_wh,
                    location=target_loc,
                    batch=batch,
                    defaults={
                        "quantity": Decimal("0.0000"),
                        "allocated_quantity": Decimal("0.0000"),
                        "valuation_rate": cost or prod.standard_cost,
                    },
                )

                # Check if this adjustment is an increase or decrease based on reason/notes
                is_decrease = "DECREASE" in mv_locked.reason.upper() or "SCRAP" in mv_locked.reason.upper() or "LOSS" in mv_locked.reason.upper()

                if is_decrease:
                    if bal.available_quantity < qty and not allow_negative_stock:
                        raise ValidationError(
                            f"Cannot decrease {prod.name} at {target_wh.code} by {qty}. Current available: {bal.available_quantity}"
                        )
                    bal.quantity -= qty
                    bal.save()

                    val_rate = bal.valuation_rate or prod.standard_cost
                    le = StockLedger.objects.create(
                        transaction_reference=mv_locked.movement_number,
                        product=prod,
                        warehouse=target_wh,
                        location=target_loc,
                        batch=batch,
                        transaction_type="ADJUSTMENT_OUT",
                        reference_document=mv_locked.reference_document or mv_locked.movement_number,
                        quantity_in=Decimal("0.0000"),
                        quantity_out=qty,
                        unit_cost=val_rate,
                        total_cost=(qty * val_rate).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP),
                        running_balance=bal.quantity,
                        created_by=user,
                        approved_by=user,
                        notes=f"Adjustment decrease: {mv_locked.reason}",
                    )
                else:
                    # Positive Adjustment
                    old_qty = bal.quantity
                    old_rate = bal.valuation_rate
                    new_qty = old_qty + qty
                    adj_cost = cost or old_rate or prod.standard_cost

                    if new_qty > Decimal("0.0000"):
                        total_val = (old_qty * old_rate) + (qty * adj_cost)
                        bal.valuation_rate = (total_val / new_qty).quantize(RATE_PRECISION, rounding=ROUND_HALF_UP)

                    bal.quantity = new_qty
                    bal.save()

                    le = StockLedger.objects.create(
                        transaction_reference=mv_locked.movement_number,
                        product=prod,
                        warehouse=target_wh,
                        location=target_loc,
                        batch=batch,
                        transaction_type="ADJUSTMENT_IN",
                        reference_document=mv_locked.reference_document or mv_locked.movement_number,
                        quantity_in=qty,
                        quantity_out=Decimal("0.0000"),
                        unit_cost=adj_cost,
                        total_cost=(qty * adj_cost).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP),
                        running_balance=bal.quantity,
                        created_by=user,
                        approved_by=user,
                        notes=f"Adjustment increase: {mv_locked.reason}",
                    )

                ledger_entries.append(le)
                refresh_stock_alerts_for_product(prod, target_wh)

            elif movement_type == "RETURN":
                # Return into warehouse (e.g. customer return) or out to supplier
                is_outbound = bool(mv_locked.source_warehouse and not mv_locked.dest_warehouse)
                if is_outbound:
                    src_wh = mv_locked.source_warehouse
                    src_loc = mv_locked.source_location
                    src_bal, _ = StockBalance.objects.select_for_update().get_or_create(
                        product=prod,
                        warehouse=src_wh,
                        location=src_loc,
                        batch=batch,
                        defaults={"quantity": Decimal("0.0000"), "valuation_rate": prod.standard_cost},
                    )
                    if src_bal.available_quantity < qty and not allow_negative_stock:
                        raise ValidationError(f"Insufficient stock for return at {src_wh.code}. Available: {src_bal.available_quantity}")
                    src_bal.quantity -= qty
                    src_bal.save()
                    val_rate = src_bal.valuation_rate or prod.standard_cost
                    le = StockLedger.objects.create(
                        transaction_reference=mv_locked.movement_number,
                        product=prod,
                        warehouse=src_wh,
                        location=src_loc,
                        batch=batch,
                        transaction_type="RETURN_OUT",
                        reference_document=mv_locked.reference_document or mv_locked.movement_number,
                        quantity_in=Decimal("0.0000"),
                        quantity_out=qty,
                        unit_cost=val_rate,
                        total_cost=(qty * val_rate).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP),
                        running_balance=src_bal.quantity,
                        created_by=user,
                        approved_by=user,
                        notes=f"Supplier Return: {mv_locked.reason}",
                    )
                    refresh_stock_alerts_for_product(prod, src_wh)
                else:
                    # Inbound return (Customer Return)
                    dest_wh = mv_locked.dest_warehouse
                    dest_loc = mv_locked.dest_location
                    dest_bal, _ = StockBalance.objects.select_for_update().get_or_create(
                        product=prod,
                        warehouse=dest_wh,
                        location=dest_loc,
                        batch=batch,
                        defaults={"quantity": Decimal("0.0000"), "valuation_rate": cost or prod.standard_cost},
                    )
                    dest_bal.quantity += qty
                    dest_bal.save()
                    val_rate = cost or dest_bal.valuation_rate or prod.standard_cost
                    le = StockLedger.objects.create(
                        transaction_reference=mv_locked.movement_number,
                        product=prod,
                        warehouse=dest_wh,
                        location=dest_loc,
                        batch=batch,
                        transaction_type="RETURN_IN",
                        reference_document=mv_locked.reference_document or mv_locked.movement_number,
                        quantity_in=qty,
                        quantity_out=Decimal("0.0000"),
                        unit_cost=val_rate,
                        total_cost=(qty * val_rate).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP),
                        running_balance=dest_bal.quantity,
                        created_by=user,
                        approved_by=user,
                        notes=f"Customer Return: {mv_locked.reason}",
                    )
                    refresh_stock_alerts_for_product(prod, dest_wh)
                ledger_entries.append(le)

        # Mark Movement Complete
        mv_locked.status = "APPROVED"
        mv_locked.approved_by = user
        mv_locked.approved_at = timezone.now()
        mv_locked.save()

        # Audit Log
        record_stock_audit(
            user=user,
            action=f"MOVEMENT_{movement_type}_APPROVED",
            entity_type="StockMovement",
            entity_id=mv_locked.movement_number,
            entity_name=f"{movement_type} ({len(items)} items)",
            changes={"status": "APPROVED", "item_count": len(items)},
            request=request,
        )

        # Real-time event after commit
        transaction.on_commit(
            lambda: broadcast_inventory_event(
                action=f"movement_{movement_type.lower()}_approved",
                record_id=mv_locked.movement_number,
                extra={
                    "movement_number": mv_locked.movement_number,
                    "movement_type": movement_type,
                    "item_count": len(items),
                },
            )
        )

        return ledger_entries


def fifo_select_batches(
    product: Product,
    warehouse: Warehouse,
    required_qty: Decimal,
    location: StorageLocation | None = None,
) -> list[tuple[Batch, Decimal]]:
    """
    Selects product batches in strict FIFO order (earliest expiry date first,
    then earliest manufacturing date) to fulfill required quantity.
    Returns list of (Batch, AllocatedQuantity).
    """
    if required_qty <= Decimal("0.0000"):
        return []

    filters = {
        "product": product,
        "warehouse": warehouse,
        "quantity__gt": Decimal("0.0000"),
        "batch__isnull": False,
        "batch__status": "ACTIVE",
    }
    if location:
        filters["location"] = location

    # Order by expiry_date nulls last, then manufacturing_date, then created_at
    balances = StockBalance.objects.filter(**filters).select_related("batch").order_by(
        F("batch__expiry_date").asc(nulls_last=True),
        F("batch__manufacturing_date").asc(nulls_last=True),
        "batch__created_at",
    )

    allocations: list[tuple[Batch, Decimal]] = []
    remaining = required_qty

    for bal in balances:
        avail = bal.available_quantity
        if avail <= Decimal("0.0000"):
            continue

        take = min(avail, remaining)
        allocations.append((bal.batch, take))
        remaining -= take
        if remaining <= Decimal("0.0000"):
            break

    return allocations


def refresh_stock_alerts_for_product(product: Product, warehouse: Warehouse | None = None) -> list[StockAlert]:
    """
    Evaluates current inventory levels against product thresholds
    (min_stock_level, reorder_level) and batch expiration rules.
    Idempotent: updates existing alerts or resolves them if stock recovered.
    """
    alerts = []
    now = timezone.now().date()

    wh_filter = {"product": product}
    if warehouse:
        wh_filter["warehouse"] = warehouse

    total_qty = (
        StockBalance.objects.filter(**wh_filter).aggregate(tot=Sum("quantity"))["tot"]
        or Decimal("0.0000")
    )

    # 1. Out of Stock Alert
    if total_qty <= Decimal("0.0000"):
        alert, _ = StockAlert.objects.update_or_create(
            product=product,
            warehouse=warehouse,
            batch=None,
            alert_type="OUT_OF_STOCK",
            defaults={
                "current_quantity": total_qty,
                "threshold_quantity": Decimal("0.0000"),
                "is_resolved": False,
                "resolved_at": None,
            },
        )
        alerts.append(alert)
    else:
        # Resolve any open OUT_OF_STOCK alert
        StockAlert.objects.filter(
            product=product,
            warehouse=warehouse,
            batch=None,
            alert_type="OUT_OF_STOCK",
            is_resolved=False,
        ).update(is_resolved=True, resolved_at=timezone.now())

    # 2. Low Stock (Below Minimum) Alert
    if product.min_stock_level > Decimal("0.0000") and Decimal("0.0000") < total_qty < product.min_stock_level:
        alert, _ = StockAlert.objects.update_or_create(
            product=product,
            warehouse=warehouse,
            batch=None,
            alert_type="LOW_STOCK",
            defaults={
                "current_quantity": total_qty,
                "threshold_quantity": product.min_stock_level,
                "is_resolved": False,
                "resolved_at": None,
            },
        )
        alerts.append(alert)
    elif total_qty >= product.min_stock_level:
        StockAlert.objects.filter(
            product=product,
            warehouse=warehouse,
            batch=None,
            alert_type="LOW_STOCK",
            is_resolved=False,
        ).update(is_resolved=True, resolved_at=timezone.now())

    # 3. Reorder Point Breached Alert
    if product.reorder_level > Decimal("0.0000") and total_qty <= product.reorder_level:
        alert, _ = StockAlert.objects.update_or_create(
            product=product,
            warehouse=warehouse,
            batch=None,
            alert_type="REORDER_POINT",
            defaults={
                "current_quantity": total_qty,
                "threshold_quantity": product.reorder_level,
                "is_resolved": False,
                "resolved_at": None,
            },
        )
        alerts.append(alert)
    elif total_qty > product.reorder_level:
        StockAlert.objects.filter(
            product=product,
            warehouse=warehouse,
            batch=None,
            alert_type="REORDER_POINT",
            is_resolved=False,
        ).update(is_resolved=True, resolved_at=timezone.now())

    # 4. Batch Expiry Alerts
    batch_balances = (
        StockBalance.objects.filter(product=product, batch__isnull=False, quantity__gt=Decimal("0.0000"))
        .select_related("batch")
    )
    for b_bal in batch_balances:
        b = b_bal.batch
        if not b.expiry_date:
            continue
        if b.expiry_date < now:
            alert, _ = StockAlert.objects.update_or_create(
                product=product,
                warehouse=b_bal.warehouse,
                batch=b,
                alert_type="EXPIRED",
                defaults={
                    "current_quantity": b_bal.quantity,
                    "threshold_quantity": Decimal("0.0000"),
                    "is_resolved": False,
                    "resolved_at": None,
                },
            )
            alerts.append(alert)
        elif b.expiry_date <= now + timezone.timedelta(days=30):
            alert, _ = StockAlert.objects.update_or_create(
                product=product,
                warehouse=b_bal.warehouse,
                batch=b,
                alert_type="EXPIRING_SOON",
                defaults={
                    "current_quantity": b_bal.quantity,
                    "threshold_quantity": Decimal("0.0000"),
                    "is_resolved": False,
                    "resolved_at": None,
                },
            )
            alerts.append(alert)

    return alerts


def get_inventory_dashboard_metrics() -> dict[str, Any]:
    """
    Computes real, non-fabricated inventory metrics directly from PostgreSQL.
    """
    # Total active items with stock
    total_active_items = (
        StockBalance.objects.filter(quantity__gt=Decimal("0.0000"))
        .values("product")
        .distinct()
        .count()
    )

    # Total quantity across entire ERP
    total_stock_quantity = (
        StockBalance.objects.aggregate(tot=Sum("quantity"))["tot"] or Decimal("0.0000")
    )

    # Category breakdown by product_type
    raw_material_stock = (
        StockBalance.objects.filter(product__product_type="raw_material").aggregate(tot=Sum("quantity"))["tot"]
        or Decimal("0.0000")
    )

    packaging_stock = (
        StockBalance.objects.filter(product__product_type="packaging_material").aggregate(tot=Sum("quantity"))["tot"]
        or Decimal("0.0000")
    )

    finished_goods_stock = (
        StockBalance.objects.filter(product__product_type="finished_goods").aggregate(tot=Sum("quantity"))["tot"]
        or Decimal("0.0000")
    )

    # Stock valuation (sum of quantity * valuation_rate)
    balances = StockBalance.objects.filter(quantity__gt=Decimal("0.0000"))
    total_valuation = sum(
        (b.quantity * b.valuation_rate for b in balances),
        Decimal("0.00"),
    ).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP)

    # Alerts counts
    low_stock_count = StockAlert.objects.filter(alert_type="LOW_STOCK", is_resolved=False).count()
    out_of_stock_count = StockAlert.objects.filter(alert_type="OUT_OF_STOCK", is_resolved=False).count()
    reorder_count = StockAlert.objects.filter(alert_type="REORDER_POINT", is_resolved=False).count()
    near_expiry_count = StockAlert.objects.filter(
        alert_type__in=["EXPIRING_SOON", "EXPIRED"], is_resolved=False
    ).count()

    # Warehouse breakdown summaries
    warehouses = Warehouse.objects.filter(is_active=True).annotate(
        total_qty=Sum("stock_balances__quantity"),
    )
    warehouse_summaries = []
    for wh in warehouses:
        wh_balances = StockBalance.objects.filter(warehouse=wh, quantity__gt=Decimal("0.0000"))
        wh_val = sum(
            (b.quantity * b.valuation_rate for b in wh_balances),
            Decimal("0.00"),
        ).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP)
        warehouse_summaries.append({
            "warehouse": wh,
            "total_qty": wh.total_qty or Decimal("0.0000"),
            "sku_count": wh_balances.values("product").distinct().count(),
            "valuation": wh_val,
        })

    # Recent stock movements (last 8)
    recent_movements = (
        StockMovement.objects.select_related(
            "source_warehouse", "dest_warehouse", "created_by"
        )
        .prefetch_related("items__product")
        .order_by("-created_at")[:8]
    )

    # Recent ledger transactions (last 8)
    recent_ledger = (
        StockLedger.objects.select_related("product", "warehouse", "batch")
        .order_by("-transaction_timestamp")[:8]
    )

    return {
        "total_active_items": total_active_items,
        "total_stock_quantity": total_stock_quantity,
        "raw_material_stock": raw_material_stock,
        "packaging_stock": packaging_stock,
        "finished_goods_stock": finished_goods_stock,
        "total_valuation": total_valuation,
        "low_stock_count": low_stock_count,
        "out_of_stock_count": out_of_stock_count,
        "reorder_count": reorder_count,
        "near_expiry_count": near_expiry_count,
        "warehouse_summaries": warehouse_summaries,
        "recent_movements": recent_movements,
        "recent_ledger": recent_ledger,
    }


def export_inventory_to_csv(headers: list[str], rows: list[list[Any]]) -> str:
    """Generates sanitized CSV text with formula injection prevention."""
    import csv
    import io
    from apps.imports.services import sanitize_cell_value

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(headers)
    for row in rows:
        writer.writerow([sanitize_cell_value(val) for val in row])
    return output.getvalue()


def export_inventory_to_excel(
    title: str,
    headers: list[str],
    rows: list[list[Any]],
    user=None,
) -> bytes:
    """
    Generates a professionally formatted Excel workbook (.xlsx) for inventory data.
    Sanitizes values against formula injection (CWE-1236).
    """
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    from apps.imports.services import sanitize_cell_value

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = title[:31]
    ws.views.sheetView[0].showGridLines = True

    header_fill = PatternFill(start_color="164E3B", end_color="164E3B", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    data_font = Font(name="Calibri", size=10)
    meta_font = Font(name="Calibri", size=9, italic=True, color="6B7280")
    border_side = Side(border_style="thin", color="E5E7EB")
    cell_border = Border(left=border_side, right=border_side, top=border_side, bottom=border_side)

    ws.append([f"Kaveri Foods ERP — {title.upper()}"])
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
    title_cell = ws.cell(row=1, column=1)
    title_cell.font = Font(name="Calibri", size=13, bold=True, color="164E3B")
    title_cell.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[1].height = 24

    now_str = timezone.now().strftime("%d-%b-%Y %I:%M %p")
    uname = user.username if user and user.is_authenticated else "System"
    ws.append([f"Exported By: {uname}  |  Generated At: {now_str}  |  Total Records: {len(rows)}"])
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(headers))
    meta_cell = ws.cell(row=2, column=1)
    meta_cell.font = meta_font
    ws.row_dimensions[2].height = 18

    ws.append([])  # Spacer row

    ws.append(headers)
    ws.row_dimensions[4].height = 24
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=4, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for row_data in rows:
        sanitized_row = [sanitize_cell_value(val) for val in row_data]
        ws.append(sanitized_row)
        current_row = ws.max_row
        ws.row_dimensions[current_row].height = 20
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=current_row, column=col_idx)
            cell.font = data_font
            cell.border = cell_border
            if isinstance(cell.value, (int, Decimal)):
                cell.alignment = Alignment(horizontal="right", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.row in [1, 2, 3]:
                continue
            val_str = str(cell.value or "")
            max_len = max(max_len, len(val_str))
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

    import io
    output = io.BytesIO()
    wb.save(output)
    return output.getvalue()

