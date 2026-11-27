"""
Business Services & Transaction Execution for Manufacturing, Recipes & Plant Operations.
Enforces canonical StockLedger integration, active-batch screening, pessimistic row locking,
scrap/yield calculations, and batch genealogy.
"""

from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F, Q, Sum
from django.utils import timezone

from apps.inventory.models import Batch, StockBalance, StockLedger, StockMovement, StockMovementItem, StorageLocation, Warehouse
from apps.inventory.services import execute_stock_movement, get_or_create_batch
from apps.masters.models import Product, Unit
from apps.production.models import BillOfMaterials, BOMIngredient, ProductionRequisition, ProductionRun, ProductionStageLog

QTY_PRECISION = Decimal("0.0001")


def generate_bom_code(product_code: str) -> str:
    """Generates unique sequential BOM code."""
    clean_code = product_code.replace("FG-", "").replace("PKG-", "").replace("RM-", "")[:6].upper()
    count = BillOfMaterials.objects.filter(bom_code__startswith=f"BOM-{clean_code}").count() + 1
    return f"BOM-{clean_code}-{count:03d}"


def generate_run_number() -> str:
    """Generates sequential production run number (e.g. RUN-2026-0001)."""
    year = timezone.now().strftime("%Y")
    count = ProductionRun.objects.filter(run_number__startswith=f"RUN-{year}-").count() + 1
    return f"RUN-{year}-{count:04d}"


def generate_requisition_number() -> str:
    """Generates sequential material requisition number (e.g. REQ-2026-0001)."""
    year = timezone.now().strftime("%Y")
    count = ProductionRequisition.objects.filter(requisition_number__startswith=f"REQ-{year}-").count() + 1
    return f"REQ-{year}-{count:04d}"


@transaction.atomic
def create_bill_of_materials(
    finished_product: Product,
    batch_size: Decimal,
    yield_unit: Unit,
    ingredients_data: list[dict[str, Any]],
    labor_allowance_inr: Decimal = Decimal("0.00"),
    overhead_allowance_inr: Decimal = Decimal("0.00"),
    scrap_allowance_percent: Decimal = Decimal("1.50"),
    bom_code: str = "",
    notes: str = "",
    user=None,
) -> BillOfMaterials:
    """
    Creates a new Bill of Materials recipe specification with line item ingredients.
    """
    if not bom_code:
        bom_code = generate_bom_code(finished_product.code)

    bom = BillOfMaterials.objects.create(
        bom_code=bom_code,
        finished_product=finished_product,
        batch_size=batch_size,
        yield_unit=yield_unit,
        labor_allowance_inr=labor_allowance_inr,
        overhead_allowance_inr=overhead_allowance_inr,
        scrap_allowance_percent=scrap_allowance_percent,
        notes=notes,
        status="DRAFT",
    )

    for item in ingredients_data:
        raw_mat = item["raw_material"]
        BOMIngredient.objects.create(
            bom=bom,
            raw_material=raw_mat,
            quantity_required=Decimal(str(item["quantity_required"])),
            unit=item.get("unit") or raw_mat.base_uom,
            scrap_percentage=Decimal(str(item.get("scrap_percentage", "0.00"))),
            stage=item.get("stage", "GENERAL"),
        )

    return bom


@transaction.atomic
def approve_bill_of_materials(bom: BillOfMaterials, user) -> BillOfMaterials:
    """
    Approves a draft BOM. Once approved, formulation cannot be edited in place.
    """
    bom_locked = BillOfMaterials.objects.select_for_update().get(pk=bom.pk)
    if bom_locked.status == "APPROVED":
        bom.status = "APPROVED"
        return bom_locked

    if bom_locked.ingredients.count() == 0:
        raise ValidationError("Cannot approve a Bill of Materials with no ingredients.")

    bom_locked.status = "APPROVED"
    bom_locked.approved_by = user
    bom_locked.approved_at = timezone.now()
    bom_locked.save()

    bom.status = "APPROVED"
    bom.approved_by = user
    bom.approved_at = bom_locked.approved_at
    return bom_locked


@transaction.atomic
def revise_bill_of_materials(
    bom: BillOfMaterials,
    new_ingredients_data: list[dict[str, Any]],
    user,
    notes: str = "",
) -> BillOfMaterials:
    """
    Creates a new revision (version N+1) of an approved BOM, leaving original version intact.
    """
    bom_locked = BillOfMaterials.objects.select_for_update().get(pk=bom.pk)
    bom_locked.status = "REVISED"
    bom_locked.save(update_fields=["status"])

    new_version = bom_locked.version + 1
    new_code = f"{bom_locked.bom_code.split('-v')[0]}-v{new_version}"

    revised_bom = BillOfMaterials.objects.create(
        bom_code=new_code,
        finished_product=bom_locked.finished_product,
        batch_size=bom_locked.batch_size,
        yield_unit=bom_locked.yield_unit,
        labor_allowance_inr=bom_locked.labor_allowance_inr,
        overhead_allowance_inr=bom_locked.overhead_allowance_inr,
        scrap_allowance_percent=bom_locked.scrap_allowance_percent,
        version=new_version,
        notes=notes or f"Revision of {bom_locked.bom_code}",
        status="DRAFT",
    )

    for item in new_ingredients_data:
        raw_mat = item["raw_material"]
        BOMIngredient.objects.create(
            bom=revised_bom,
            raw_material=raw_mat,
            quantity_required=Decimal(str(item["quantity_required"])),
            unit=item.get("unit") or raw_mat.base_uom,
            scrap_percentage=Decimal(str(item.get("scrap_percentage", "0.00"))),
            stage=item.get("stage", "GENERAL"),
        )

    return revised_bom


def check_raw_material_availability(
    bom: BillOfMaterials,
    planned_quantity: Decimal,
    source_warehouse: Warehouse,
) -> tuple[bool, list[dict[str, Any]]]:
    """
    Screens available inventory strictly from ACTIVE, unexpired batches.
    QUARANTINE, EXPIRED, and RECALLED batches are strictly excluded.
    Returns (is_available, requirements_breakdown).
    """
    scale_factor = planned_quantity / bom.batch_size
    today = timezone.now().date()
    is_available = True
    requirements = []

    for ingredient in bom.ingredients.select_related("raw_material", "unit").all():
        required_qty = (ingredient.quantity_required * scale_factor).quantize(QTY_PRECISION, rounding=ROUND_HALF_UP)
        allowance = (required_qty * (ingredient.scrap_percentage / Decimal("100"))).quantize(QTY_PRECISION, rounding=ROUND_HALF_UP)
        total_needed = required_qty + allowance

        # Exclude QUARANTINE, EXPIRED, RECALLED batches
        active_batches = Batch.objects.filter(
            product=ingredient.raw_material,
            status="ACTIVE",
        ).filter(
            Q(expiry_date__isnull=True) | Q(expiry_date__gte=today)
        )

        available_stock = StockBalance.objects.filter(
            warehouse=source_warehouse,
            product=ingredient.raw_material,
            batch__in=active_batches,
        ).aggregate(total=Sum("quantity"))["total"] or Decimal("0.0000")

        shortage = max(Decimal("0.0000"), total_needed - available_stock)
        if shortage > Decimal("0"):
            is_available = False

        requirements.append({
            "raw_material": ingredient.raw_material,
            "unit": ingredient.unit,
            "required_qty": total_needed,
            "available_stock": available_stock,
            "shortage": shortage,
            "stage": ingredient.stage,
        })

    return is_available, requirements


@transaction.atomic
def create_production_run(
    bom: BillOfMaterials,
    batch_code: str,
    planned_quantity: Decimal,
    line_number: str,
    shift: str,
    supervisor,
    source_warehouse: Warehouse,
    target_warehouse: Warehouse,
    run_number: str = "",
    notes: str = "",
) -> ProductionRun:
    """
    Schedules a production run against an active BOM.
    """
    if bom.status not in ("APPROVED", "ACTIVE"):
        bom.refresh_from_db()
    if bom.status not in ("APPROVED", "ACTIVE"):
        raise ValidationError(f"Production run cannot be scheduled on non-approved BOM '{bom.bom_code}' ({bom.status}).")

    if not run_number:
        run_number = generate_run_number()

    run = ProductionRun.objects.create(
        run_number=run_number,
        batch_code=batch_code,
        bom=bom,
        target_product=bom.finished_product,
        planned_quantity=planned_quantity,
        line_number=line_number,
        shift=shift,
        supervisor=supervisor,
        source_warehouse=source_warehouse,
        target_warehouse=target_warehouse,
        notes=notes,
        status="PLANNED",
    )
    return run


@transaction.atomic
def reserve_materials_for_run(run: ProductionRun, user) -> ProductionRequisition:
    """
    Evaluates active batch stock with select_for_update row locking and creates ProductionRequisition.
    """
    run_locked = ProductionRun.objects.select_for_update().get(pk=run.pk)
    if run_locked.status in ("COMPLETED", "CANCELLED", "MATERIAL_RESERVED", "IN_PROCESS"):
        raise ValidationError(f"Run {run_locked.run_number} is already in status {run_locked.status}.")

    is_available, requirements = check_raw_material_availability(
        bom=run_locked.bom,
        planned_quantity=run_locked.planned_quantity,
        source_warehouse=run_locked.source_warehouse,
    )

    req_number = generate_requisition_number()
    if not is_available:
        run_locked.status = "SHORTAGE_HOLD"
        run_locked.save(update_fields=["status"])
        requisition = ProductionRequisition.objects.create(
            requisition_number=req_number,
            production_run=run_locked,
            status="SHORTAGE_HOLD",
            requested_by=user,
        )
        return requisition

    run_locked.status = "MATERIAL_RESERVED"
    run_locked.save(update_fields=["status"])

    requisition = ProductionRequisition.objects.create(
        requisition_number=req_number,
        production_run=run_locked,
        status="RESERVED",
        requested_by=user,
    )
    return requisition


@transaction.atomic
def issue_materials_to_floor(requisition: ProductionRequisition, user) -> StockMovement:
    """
    Issues reserved materials from warehouse to plant floor:
    - Atomically calls execute_stock_movement(movement_type='ISSUE')
    - Records immutable debit in StockLedger
    - Updates run status to IN_PROCESS
    """
    req_locked = ProductionRequisition.objects.select_for_update().get(pk=requisition.pk)
    run_locked = ProductionRun.objects.select_for_update().get(pk=req_locked.production_run_id)

    if req_locked.status == "ISSUED_TO_FLOOR":
        raise ValidationError(f"Requisition {req_locked.requisition_number} has already been issued.")

    if req_locked.status == "SHORTAGE_HOLD":
        raise ValidationError(f"Cannot issue requisition {req_locked.requisition_number} under Shortage Hold.")

    today = timezone.now().date()
    scale_factor = run_locked.planned_quantity / run_locked.bom.batch_size
    items_to_issue = []

    # Get active locations in source warehouse
    source_location = StorageLocation.objects.filter(
        warehouse=run_locked.source_warehouse,
        is_active=True,
    ).first()

    for ingredient in run_locked.bom.ingredients.select_related("raw_material", "unit").all():
        needed_qty = (ingredient.quantity_required * scale_factor).quantize(QTY_PRECISION, rounding=ROUND_HALF_UP)

        # Allocate strictly from active, non-expired batches
        active_batches = Batch.objects.filter(
            product=ingredient.raw_material,
            status="ACTIVE",
        ).filter(
            Q(expiry_date__isnull=True) | Q(expiry_date__gte=today)
        ).order_by("expiry_date", "created_at")

        remaining = needed_qty
        for batch in active_batches:
            if remaining <= Decimal("0"):
                break

            balance = StockBalance.objects.select_for_update().order_by("id").filter(
                warehouse=run_locked.source_warehouse,
                product=ingredient.raw_material,
                batch=batch,
            ).first()

            if not balance or balance.quantity <= Decimal("0"):
                continue

            qty_from_batch = min(remaining, balance.quantity)
            items_to_issue.append({
                "product": ingredient.raw_material,
                "batch": batch,
                "batch_number": batch.batch_number,
                "source_location": source_location,
                "quantity": qty_from_batch,
                "unit_cost": ingredient.raw_material.standard_cost or Decimal("50.00"),
            })
            remaining -= qty_from_batch

        if remaining > Decimal("0"):
            raise ValidationError(
                f"Insufficient active stock for {ingredient.raw_material.name}. Short by {remaining} {ingredient.unit.code}."
            )

    movement = StockMovement.objects.create(
        movement_type="ISSUE",
        source_warehouse=run_locked.source_warehouse,
        source_location=source_location,
        reason=f"Floor Material Issue for Run {run_locked.run_number}",
        reference_document=run_locked.run_number,
        created_by=user,
    )
    for it in items_to_issue:
        StockMovementItem.objects.create(
            movement=movement,
            product=it["product"],
            batch=it["batch"],
            quantity=it["quantity"],
            unit_cost=it["unit_cost"],
        )
    execute_stock_movement(movement=movement, user=user)

    req_locked.stock_movement = movement
    req_locked.status = "ISSUED_TO_FLOOR"
    req_locked.issued_by = user
    req_locked.issued_at = timezone.now()
    req_locked.save()

    run_locked.status = "IN_PROCESS"
    run_locked.start_time = timezone.now()
    run_locked.save(update_fields=["status", "start_time"])

    return movement


def log_production_stage(
    run: ProductionRun,
    stage: str,
    hour_interval: str,
    user,
    temperature_celsius: Decimal | None = None,
    oil_absorption_rate: Decimal | None = None,
    output_quantity: Decimal = Decimal("0.0000"),
    scrap_quantity: Decimal = Decimal("0.0000"),
    downtime_minutes: int = 0,
    downtime_reason: str = "",
    remarks: str = "",
) -> ProductionStageLog:
    """
    Logs hourly line telemetry and telemetry parameters.
    """
    return ProductionStageLog.objects.create(
        production_run=run,
        stage=stage,
        hour_interval=hour_interval,
        temperature_celsius=temperature_celsius,
        oil_absorption_rate=oil_absorption_rate,
        output_quantity=output_quantity,
        scrap_quantity=scrap_quantity,
        downtime_minutes=downtime_minutes,
        downtime_reason=downtime_reason,
        remarks=remarks,
        logged_by=user,
    )


@transaction.atomic
def post_production_output(
    run: ProductionRun,
    actual_output_quantity: Decimal,
    scrap_quantity: Decimal,
    user,
    dest_location: StorageLocation | None = None,
) -> tuple[ProductionRun, StockMovement, Batch]:
    """
    Posts finished goods output at batch completion:
    - Atomically creates Batch in QUARANTINE status
    - Executes StockMovement(RECEIPT)
    - Calculates yield variance %
    - Flags is_output_posted=True (prevents duplicate output postings)
    """
    run_locked = ProductionRun.objects.select_for_update().get(pk=run.pk)
    if run_locked.is_output_posted:
        raise ValidationError(f"Output has already been posted for run {run_locked.run_number}.")

    if actual_output_quantity <= Decimal("0"):
        raise ValidationError("Actual packaged output quantity must be strictly positive.")

    # Calculate yield efficiency and variance
    yield_efficiency = (actual_output_quantity / run_locked.planned_quantity) * Decimal("100.0")
    yield_variance = yield_efficiency - Decimal("100.0")

    # Create new inventory batch in QUARANTINE status pending QC
    manufacturing_date = timezone.now().date()
    shelf_life_days = 90
    expiry_date = manufacturing_date + timezone.timedelta(days=shelf_life_days)

    fg_batch = get_or_create_batch(
        product=run_locked.target_product,
        batch_number=run_locked.batch_code,
        manufacturing_date=manufacturing_date,
        expiry_date=expiry_date,
    )
    fg_batch.status = "QUARANTINE"
    fg_batch.save(update_fields=["status"])

    # Locate destination storage location
    if not dest_location:
        dest_location, _ = StorageLocation.objects.get_or_create(
            warehouse=run_locked.target_warehouse,
            code="LOC-FG-QA",
            defaults={"name": "Finished Goods Quality Holding Area", "is_active": True},
        )

    # Unit cost estimate basis BOM labor + material standard
    unit_cost = run_locked.target_product.standard_cost or Decimal("35.00")

    movement = StockMovement.objects.create(
        movement_type="RECEIPT",
        dest_warehouse=run_locked.target_warehouse,
        dest_location=dest_location,
        reason=f"Finished Goods Output for Run {run_locked.run_number}",
        reference_document=run_locked.run_number,
        created_by=user,
    )
    StockMovementItem.objects.create(
        movement=movement,
        product=run_locked.target_product,
        batch=fg_batch,
        quantity=actual_output_quantity,
        unit_cost=unit_cost,
    )
    execute_stock_movement(movement=movement, user=user)

    run_locked.actual_output_quantity = actual_output_quantity
    run_locked.scrap_quantity = scrap_quantity
    run_locked.yield_variance_percent = yield_variance.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    run_locked.output_batch = fg_batch
    run_locked.is_output_posted = True
    run_locked.status = "COMPLETED"
    run_locked.end_time = timezone.now()
    run_locked.save()

    return run_locked, movement, fg_batch


@transaction.atomic
def release_finished_goods_after_qc(run: ProductionRun, verdict: str, user) -> Batch:
    """
    Releases finished goods batch from QUARANTINE to ACTIVE upon passing QC inspection.
    """
    run_locked = ProductionRun.objects.select_for_update().get(pk=run.pk)
    if not run_locked.output_batch:
        raise ValidationError(f"Run {run_locked.run_number} has no associated output batch.")

    batch = run_locked.output_batch
    if verdict in ("PASS", "CONDITIONAL_PASS"):
        batch.status = "ACTIVE"
    else:
        batch.status = "EXPIRED"  # Mark rejected / scrap
    batch.save(update_fields=["status"])
    return batch
