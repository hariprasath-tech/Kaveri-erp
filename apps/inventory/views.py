"""
Views for Kaveri Foods ERP Inventory Management Module.
Supports:
- Inventory Dashboard with PostgreSQL-backed metrics
- Stock Balances Overview & Filtering
- Immutable Stock Ledger & Audit Trail
- Warehouses and Storage Locations CRUD
- Opening Stock Management & Approval
- Stock Receipts, Issues, Transfers, and Returns
- Stock Adjustments (Positive & Negative)
- Batch & Expiry Tracking (FIFO Order)
- Real-Time Alerts (Low Stock, Reorder Point, Expiry)
- Excel & CSV Exports with Formula Injection Defense
"""

from decimal import Decimal

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.inventory.forms import (
    OpeningStockForm,
    StockAdjustmentForm,
    StockMovementForm,
    StockMovementItemForm,
    StorageLocationForm,
    WarehouseForm,
)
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
from apps.inventory.permissions import (
    can_approve_movement,
    can_create_movement,
    can_manage_opening_stock,
    can_manage_warehouse,
    can_view_inventory,
    can_view_valuation,
    require_inventory_permission,
)
from apps.inventory.services import (
    execute_opening_stock,
    execute_stock_movement,
    export_inventory_to_csv,
    export_inventory_to_excel,
    get_inventory_dashboard_metrics,
    record_stock_audit,
)
from apps.masters.models import Product, ProductCategory

# ==============================================================================
# Dashboard
# ==============================================================================


@require_inventory_permission(can_view_inventory)
def inventory_dashboard(request):
    """
    Main Inventory Management Dashboard.
    Presents live operational metrics directly from PostgreSQL.
    """
    metrics = get_inventory_dashboard_metrics()
    user_can_view_val = can_view_valuation(request.user)

    context = {
        "active_nav": "inventory",
        "metrics": metrics,
        "can_view_valuation": user_can_view_val,
        "can_create_movement": can_create_movement(request.user),
        "can_manage_warehouse": can_manage_warehouse(request.user),
        "can_manage_opening": can_manage_opening_stock(request.user),
    }
    return render(request, "inventory/dashboard.html", context)


# ==============================================================================
# Stock Balances Overview
# ==============================================================================


@require_inventory_permission(can_view_inventory)
def stock_overview(request):
    """
    Live stock balances aggregated by Product, Warehouse, and Location.
    Supports search, warehouse filtering, category filtering, and status checks.
    """
    query = request.GET.get("q", "").strip()
    warehouse_id = request.GET.get("warehouse", "").strip()
    category_id = request.GET.get("category", "").strip()
    low_stock = request.GET.get("low_stock", "").strip()

    balances = (
        StockBalance.objects.select_related("product", "warehouse", "location", "batch", "product__base_uom")
        .filter(product__is_active=True)
        .order_by("product__code", "warehouse__code", "location__code")
    )

    if query:
        balances = balances.filter(
            Q(product__code__icontains=query)
            | Q(product__name__icontains=query)
            | Q(batch__batch_number__icontains=query)
            | Q(warehouse__name__icontains=query)
        )

    if warehouse_id:
        balances = balances.filter(warehouse_id=warehouse_id)

    if category_id:
        balances = balances.filter(product__category_id=category_id)

    if low_stock == "yes":
        balances = balances.filter(quantity__lte=F("product__min_stock_level"))

    paginator = Paginator(balances, 25)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    warehouses = Warehouse.objects.filter(is_active=True).order_by("name")
    categories = ProductCategory.objects.filter(is_active=True).order_by("name")

    context = {
        "active_nav": "inventory",
        "page_obj": page_obj,
        "warehouses": warehouses,
        "categories": categories,
        "selected_warehouse": warehouse_id,
        "selected_category": category_id,
        "query": query,
        "low_stock": low_stock,
        "can_view_valuation": can_view_valuation(request.user),
        "metrics": get_inventory_dashboard_metrics(),
    }
    return render(request, "inventory/stock_overview.html", context)


# ==============================================================================
# Immutable Stock Ledger Viewer
# ==============================================================================


@require_inventory_permission(can_view_inventory)
def stock_ledger_list(request):
    """
    Immutable transaction ledger view.
    Historical records can never be modified or deleted directly.
    """
    query = request.GET.get("q", "").strip()
    product_id = request.GET.get("product", "").strip()
    warehouse_id = request.GET.get("warehouse", "").strip()
    tx_type = request.GET.get("tx_type", "").strip()
    date_from = request.GET.get("date_from", "").strip()
    date_to = request.GET.get("date_to", "").strip()

    entries = StockLedger.objects.select_related(
        "product", "warehouse", "location", "batch", "created_by", "approved_by"
    ).order_by("-transaction_timestamp", "-id")

    if query:
        entries = entries.filter(
            Q(transaction_reference__icontains=query)
            | Q(product__code__icontains=query)
            | Q(product__name__icontains=query)
            | Q(reference_document__icontains=query)
            | Q(batch__batch_number__icontains=query)
        )

    if product_id:
        entries = entries.filter(product_id=product_id)

    if warehouse_id:
        entries = entries.filter(warehouse_id=warehouse_id)

    if tx_type:
        entries = entries.filter(transaction_type=tx_type)

    if date_from:
        entries = entries.filter(transaction_timestamp__date__gte=date_from)

    if date_to:
        entries = entries.filter(transaction_timestamp__date__lte=date_to)

    paginator = Paginator(entries, 30)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    warehouses = Warehouse.objects.filter(is_active=True).order_by("name")
    products = Product.objects.filter(is_active=True).order_by("name")

    context = {
        "active_nav": "inventory",
        "page_obj": page_obj,
        "warehouses": warehouses,
        "products": products,
        "transaction_types": StockLedger.TRANSACTION_TYPES,
        "selected_product": product_id,
        "selected_warehouse": warehouse_id,
        "selected_tx_type": tx_type,
        "date_from": date_from,
        "date_to": date_to,
        "query": query,
        "can_view_valuation": can_view_valuation(request.user),
    }
    return render(request, "inventory/ledger_list.html", context)


# ==============================================================================
# Warehouses & Storage Locations
# ==============================================================================


@require_inventory_permission(can_view_inventory)
def warehouse_list(request):
    """List of all physical warehouses and storage plants."""
    warehouses = (
        Warehouse.objects.annotate(
            location_count=Count("locations", filter=Q(locations__is_active=True)),
            active_balances=Count("stock_balances", filter=Q(stock_balances__quantity__gt=Decimal("0.0000"))),
        )
        .order_by("code")
    )
    context = {
        "active_nav": "inventory",
        "warehouses": warehouses,
        "can_manage_warehouse": can_manage_warehouse(request.user),
    }
    return render(request, "inventory/warehouse_list.html", context)


@require_inventory_permission(can_manage_warehouse)
def warehouse_create(request):
    """Create a new physical warehouse facility."""
    if request.method == "POST":
        form = WarehouseForm(request.POST)
        if form.is_valid():
            wh = form.save(commit=False)
            wh.created_by = request.user
            wh.save()
            record_stock_audit(
                user=request.user,
                action="CREATE_WAREHOUSE",
                entity_type="WAREHOUSE",
                entity_id=wh.id,
                entity_name=wh.name,
                changes={"code": wh.code, "name": wh.name, "plant": wh.plant_name},
                request=request,
            )
            messages.success(request, f"Warehouse {wh.name} [{wh.code}] created successfully.")
            return redirect("inventory:warehouse_list")
    else:
        form = WarehouseForm()

    return render(request, "inventory/warehouse_form.html", {"form": form, "action": "Create"})


@require_inventory_permission(can_manage_warehouse)
def warehouse_edit(request, pk):
    """Edit warehouse details."""
    wh = get_object_or_404(Warehouse, pk=pk)
    if request.method == "POST":
        form = WarehouseForm(request.POST, instance=wh)
        if form.is_valid():
            form.save()
            record_stock_audit(
                user=request.user,
                action="UPDATE_WAREHOUSE",
                entity_type="WAREHOUSE",
                entity_id=wh.id,
                entity_name=wh.name,
                changes=form.cleaned_data,
                request=request,
            )
            messages.success(request, f"Warehouse {wh.code} updated successfully.")
            return redirect("inventory:warehouse_list")
    else:
        form = WarehouseForm(instance=wh)

    return render(request, "inventory/warehouse_form.html", {"form": form, "warehouse": wh, "action": "Edit"})


@require_inventory_permission(can_view_inventory)
def location_list(request):
    """List storage locations within warehouses."""
    wh_filter = request.GET.get("warehouse", "").strip()
    locations = StorageLocation.objects.select_related("warehouse").order_by("warehouse__code", "code")

    if wh_filter:
        locations = locations.filter(warehouse_id=wh_filter)

    warehouses = Warehouse.objects.filter(is_active=True).order_by("name")

    context = {
        "active_nav": "inventory",
        "locations": locations,
        "warehouses": warehouses,
        "selected_warehouse": wh_filter,
        "can_manage_warehouse": can_manage_warehouse(request.user),
    }
    return render(request, "inventory/location_list.html", context)


@require_inventory_permission(can_manage_warehouse)
def location_create(request):
    """Create a new storage location/shelf/aisle."""
    if request.method == "POST":
        form = StorageLocationForm(request.POST)
        if form.is_valid():
            loc = form.save()
            record_stock_audit(
                user=request.user,
                action="CREATE_LOCATION",
                entity_type="LOCATION",
                entity_id=loc.id,
                entity_name=loc.name,
                changes={"warehouse": loc.warehouse.code, "code": loc.code, "name": loc.name},
                request=request,
            )
            messages.success(request, f"Storage location {loc.code} created successfully.")
            return redirect("inventory:location_list")
    else:
        form = StorageLocationForm()

    return render(request, "inventory/location_form.html", {"form": form, "action": "Create"})


@require_inventory_permission(can_manage_warehouse)
def location_edit(request, pk):
    """Edit storage location details."""
    loc = get_object_or_404(StorageLocation, pk=pk)
    if request.method == "POST":
        form = StorageLocationForm(request.POST, instance=loc)
        if form.is_valid():
            form.save()
            record_stock_audit(
                user=request.user,
                action="UPDATE_LOCATION",
                entity_type="LOCATION",
                entity_id=loc.id,
                entity_name=loc.name,
                changes=form.cleaned_data,
                request=request,
            )
            messages.success(request, f"Storage location {loc.code} updated successfully.")
            return redirect("inventory:location_list")
    else:
        form = StorageLocationForm(instance=loc)

    return render(request, "inventory/location_form.html", {"form": form, "location": loc, "action": "Edit"})


# ==============================================================================
# Opening Stock Management
# ==============================================================================


@require_inventory_permission(can_view_inventory)
def opening_stock_list(request):
    """List of all Opening Stock Entries."""
    entries = (
        OpeningStockEntry.objects.select_related(
            "product", "warehouse", "location", "created_by", "approved_by"
        )
        .order_by("-entry_date", "-id")
    )
    context = {
        "active_nav": "inventory",
        "entries": entries,
        "can_manage_opening": can_manage_opening_stock(request.user),
    }
    return render(request, "inventory/opening_stock_list.html", context)


@require_inventory_permission(can_manage_opening_stock)
def opening_stock_create(request):
    """Create opening balance entry."""
    if request.method == "POST":
        form = OpeningStockForm(request.POST)
        if form.is_valid():
            entry = form.save(commit=False)
            entry.created_by = request.user
            entry.status = "DRAFT"
            entry.save()

            record_stock_audit(
                user=request.user,
                action="CREATE_OPENING_STOCK_DRAFT",
                entity_type="OPENING_STOCK",
                entity_id=entry.id,
                entity_name=entry.entry_number,
                changes={
                    "product": entry.product.code,
                    "warehouse": entry.warehouse.code,
                    "quantity": str(entry.quantity),
                    "unit_cost": str(entry.unit_cost),
                },
                request=request,
            )

            # Check if user wants to post immediately
            if "approve_now" in request.POST:
                try:
                    execute_opening_stock(entry, request.user)
                    messages.success(
                        request,
                        f"Opening stock {entry.entry_number} posted and ledger updated successfully."
                    )
                except ValidationError as e:
                    messages.error(request, f"Failed to post opening stock: {e}")
                return redirect("inventory:opening_stock_list")

            messages.success(request, f"Opening stock draft {entry.entry_number} saved.")
            return redirect("inventory:opening_stock_list")
    else:
        form = OpeningStockForm()

    return render(request, "inventory/opening_stock_form.html", {"form": form, "action": "Create"})


@require_inventory_permission(can_manage_opening_stock)
def opening_stock_approve(request, pk):
    """Approve and post an Opening Stock draft into live balances and ledger."""
    entry = get_object_or_404(OpeningStockEntry, pk=pk)
    if entry.status == "APPROVED":
        messages.warning(request, f"Opening stock {entry.entry_number} is already posted.")
        return redirect("inventory:opening_stock_list")

    if request.method == "POST":
        try:
            execute_opening_stock(entry, request.user)
            messages.success(
                request,
                f"Opening stock {entry.entry_number} approved and posted to inventory ledger."
            )
        except ValidationError as e:
            messages.error(request, f"Posting failed: {e}")

    return redirect("inventory:opening_stock_list")


# ==============================================================================
# Stock Movements (Receipts, Issues, Transfers, Returns)
# ==============================================================================


@require_inventory_permission(can_view_inventory)
def movement_list(request):
    """List of all stock movements with type and status filtering."""
    m_type = request.GET.get("type", "").strip()
    status = request.GET.get("status", "").strip()
    query = request.GET.get("q", "").strip()

    movements = (
        StockMovement.objects.select_related(
            "source_warehouse", "dest_warehouse", "created_by", "approved_by"
        )
        .prefetch_related("items__product")
        .order_by("-movement_date", "-id")
    )

    if m_type:
        movements = movements.filter(movement_type=m_type)

    if status:
        movements = movements.filter(status=status)

    if query:
        movements = movements.filter(
            Q(movement_number__icontains=query)
            | Q(reference_document__icontains=query)
            | Q(reason__icontains=query)
        )

    paginator = Paginator(movements, 20)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    context = {
        "active_nav": "inventory",
        "page_obj": page_obj,
        "selected_type": m_type,
        "selected_status": status,
        "query": query,
        "movement_types": StockMovement.MOVEMENT_TYPES,
        "can_create_movement": can_create_movement(request.user),
        "can_approve_movement": can_approve_movement(request.user),
    }
    return render(request, "inventory/movement_list.html", context)


@require_inventory_permission(can_create_movement)
def movement_create(request, movement_type="RECEIPT"):
    """
    Unified creator for Receipts, Issues, Transfers, and Returns.
    """
    movement_type = movement_type.upper()
    if movement_type not in dict(StockMovement.MOVEMENT_TYPES):
        raise Http404("Invalid movement type.")

    if request.method == "POST":
        form = StockMovementForm(request.POST)
        item_form = StockMovementItemForm(request.POST)

        if form.is_valid() and item_form.is_valid():
            try:
                movement = form.save(commit=False)
                movement.created_by = request.user
                movement.status = "DRAFT"
                movement.movement_type = movement_type
                movement.save()

                item = item_form.save(commit=False)
                item.movement = movement

                # If batch specified for receipt, resolve or create batch
                batch_number = item_form.cleaned_data.get("batch_number", "").strip()
                if batch_number:
                    batch, _ = Batch.objects.get_or_create(
                        product=item.product,
                        batch_number=batch_number,
                        defaults={
                            "manufacturing_date": item_form.cleaned_data.get("manufacturing_date"),
                            "expiry_date": item_form.cleaned_data.get("expiry_date"),
                        },
                    )
                    item.batch = batch

                item.save()

                # If user requested to complete immediately
                if "complete_now" in request.POST:
                    execute_stock_movement(movement, request.user)
                    messages.success(
                        request,
                        f"Stock {movement.get_movement_type_display()} {movement.movement_number} executed and ledger posted."
                    )
                    return redirect("inventory:movement_list")

                messages.success(
                    request,
                    f"Movement draft {movement.movement_number} saved successfully."
                )
                return redirect("inventory:movement_list")
            except ValidationError as e:
                messages.error(request, f"Transaction error: {e}")
        else:
            messages.error(request, "Please correct the errors in the form below.")
    else:
        form = StockMovementForm(initial={"movement_type": movement_type})
        item_form = StockMovementItemForm()

    context = {
        "active_nav": "inventory",
        "movement_type": movement_type,
        "form": form,
        "item_form": item_form,
    }
    return render(request, "inventory/movement_form.html", context)


@require_inventory_permission(can_approve_movement)
def movement_approve(request, pk):
    """Approve and execute a draft stock movement."""
    movement = get_object_or_404(StockMovement, pk=pk)
    if movement.status == "APPROVED":
        messages.warning(request, f"Movement {movement.movement_number} is already posted.")
        return redirect("inventory:movement_list")

    if request.method == "POST":
        try:
            execute_stock_movement(movement, request.user)
            messages.success(
                request,
                f"Movement {movement.movement_number} successfully posted to inventory."
            )
        except ValidationError as e:
            messages.error(request, f"Execution failed: {e}")

    return redirect("inventory:movement_list")


# ==============================================================================
# Stock Adjustments (Positive & Negative)
# ==============================================================================


@require_inventory_permission(can_view_inventory)
def adjustment_list(request):
    """Filtered list of stock adjustments."""
    adjustments = (
        StockMovement.objects.filter(movement_type="ADJUSTMENT")
        .select_related("source_warehouse", "dest_warehouse", "created_by", "approved_by")
        .prefetch_related("items__product")
        .order_by("-movement_date", "-id")
    )
    context = {
        "active_nav": "inventory",
        "adjustments": adjustments,
        "can_create_movement": can_create_movement(request.user),
        "can_approve_movement": can_approve_movement(request.user),
    }
    return render(request, "inventory/adjustment_list.html", context)


@require_inventory_permission(can_create_movement)
def adjustment_create(request):
    """
    Create a stock adjustment (cycle count correction, wastage write-off, or found stock).
    Requires mandatory audit explanation.
    """
    if request.method == "POST":
        form = StockAdjustmentForm(request.POST)
        if form.is_valid():
            try:
                adj_type = form.cleaned_data["adjustment_type"]
                product = form.cleaned_data["product"]
                warehouse = form.cleaned_data["warehouse"]
                location = form.cleaned_data["location"]
                batch_number = form.cleaned_data["batch_number"].strip()
                mfg_date = form.cleaned_data["manufacturing_date"]
                exp_date = form.cleaned_data["expiry_date"]
                qty = form.cleaned_data["quantity"]
                unit_cost = form.cleaned_data["unit_cost"]
                reason = form.cleaned_data["reason"].strip()
                ref_doc = form.cleaned_data["reference_document"].strip()
                notes = form.cleaned_data["notes"].strip()

                batch = None
                if batch_number:
                    batch, _ = Batch.objects.get_or_create(
                        product=product,
                        batch_number=batch_number,
                        defaults={
                            "manufacturing_date": mfg_date,
                            "expiry_date": exp_date,
                        },
                    )

                movement = StockMovement(
                    movement_type="ADJUSTMENT",
                    status="DRAFT",
                    source_warehouse=warehouse if adj_type == "ADJUSTMENT_OUT" else None,
                    source_location=location if adj_type == "ADJUSTMENT_OUT" else None,
                    dest_warehouse=warehouse if adj_type == "ADJUSTMENT_IN" else None,
                    dest_location=location if adj_type == "ADJUSTMENT_IN" else None,
                    movement_date=timezone.now().date(),
                    reference_document=ref_doc,
                    reason=reason,
                    notes=notes,
                    created_by=request.user,
                )
                movement.save()

                StockMovementItem.objects.create(
                    movement=movement,
                    product=product,
                    batch=batch,
                    quantity=qty,
                    unit_cost=unit_cost,
                    notes=notes,
                )

                # Check if authorized to auto-approve
                if can_approve_movement(request.user, movement_type="ADJUSTMENT") and "approve_now" in request.POST:
                    execute_stock_movement(movement, request.user)
                    messages.success(
                        request,
                        f"Stock adjustment {movement.movement_number} posted and ledger updated."
                    )
                    return redirect("inventory:adjustment_list")

                messages.success(
                    request,
                    f"Stock adjustment draft {movement.movement_number} created and pending approval."
                )
                return redirect("inventory:adjustment_list")
            except ValidationError as e:
                messages.error(request, f"Adjustment failed: {e}")
    else:
        form = StockAdjustmentForm()

    return render(request, "inventory/adjustment_form.html", {"form": form})


# ==============================================================================
# Batches & Expiry (FIFO View)
# ==============================================================================


@require_inventory_permission(can_view_inventory)
def batch_list(request):
    """
    List of active batches ordered by Expiry Date (FIFO).
    Highlights near-expiry (<= 30 days) and expired batches.
    """
    status_filter = request.GET.get("status", "").strip()
    query = request.GET.get("q", "").strip()
    expiring_soon = request.GET.get("expiring_soon", "").strip()

    batches = (
        Batch.objects.select_related("product")
        .prefetch_related("stock_balances__warehouse")
        .order_by("expiry_date", "manufacturing_date", "batch_number")
    )

    if status_filter:
        batches = batches.filter(status=status_filter)

    if query:
        batches = batches.filter(
            Q(batch_number__icontains=query)
            | Q(product__code__icontains=query)
            | Q(product__name__icontains=query)
        )

    if expiring_soon == "yes":
        today = timezone.now().date()
        cutoff = today + timezone.timedelta(days=30)
        batches = batches.filter(expiry_date__lte=cutoff, expiry_date__gte=today)

    paginator = Paginator(batches, 25)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    context = {
        "active_nav": "inventory",
        "page_obj": page_obj,
        "selected_status": status_filter,
        "expiring_soon": expiring_soon,
        "query": query,
    }
    return render(request, "inventory/batch_list.html", context)


# ==============================================================================
# Stock Alerts
# ==============================================================================


@require_inventory_permission(can_view_inventory)
def alert_list(request):
    """List of active system alerts (low stock, reorder, expiration)."""
    alert_type = request.GET.get("type", "").strip()
    resolved = request.GET.get("resolved", "no").strip()

    alerts = StockAlert.objects.select_related("product", "warehouse", "batch").order_by("-created_at")

    if alert_type:
        alerts = alerts.filter(alert_type=alert_type)

    if resolved == "yes":
        alerts = alerts.filter(is_resolved=True)
    elif resolved == "no":
        alerts = alerts.filter(is_resolved=False)

    paginator = Paginator(alerts, 25)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    context = {
        "active_nav": "inventory",
        "page_obj": page_obj,
        "alert_types": StockAlert.ALERT_TYPES,
        "selected_type": alert_type,
        "resolved": resolved,
    }
    return render(request, "inventory/alert_list.html", context)


@require_inventory_permission(can_approve_movement)
def alert_resolve(request, pk):
    """Mark an alert as manually acknowledged/resolved."""
    alert = get_object_or_404(StockAlert, pk=pk)
    if request.method == "POST":
        alert.is_resolved = True
        alert.resolved_at = timezone.now()
        alert.save(update_fields=["is_resolved", "resolved_at"])
        messages.success(request, f"Alert for {alert.product.code} marked resolved.")
    return redirect("inventory:alert_list")


# ==============================================================================
# Excel & CSV Exports
# ==============================================================================


@require_inventory_permission(can_view_inventory)
def export_stock_overview(request, format="excel"):
    """Export current stock balances to Excel or CSV."""
    balances = StockBalance.objects.select_related(
        "product", "warehouse", "location", "batch", "product__base_uom"
    ).filter(product__is_active=True).order_by("product__code", "warehouse__code")

    headers = [
        "Product Code",
        "Product Name",
        "Category",
        "Warehouse Code",
        "Warehouse Name",
        "Location",
        "Batch Number",
        "Quantity",
        "UOM",
        "Allocated Qty",
        "Available Qty",
    ]
    include_val = can_view_valuation(request.user)
    if include_val:
        headers.extend(["Valuation Rate", "Total Valuation"])

    rows = []
    for b in balances:
        row = [
            b.product.code,
            b.product.name,
            b.product.category.name if b.product.category else "",
            b.warehouse.code,
            b.warehouse.name,
            b.location.code if b.location else "DEFAULT",
            b.batch.batch_number if b.batch else "",
            b.quantity,
            b.product.base_uom.code if b.product.base_uom else "",
            b.allocated_quantity,
            b.available_quantity,
        ]
        if include_val:
            row.extend([b.valuation_rate, b.total_valuation])
        rows.append(row)

    if format == "csv":
        csv_data = export_inventory_to_csv(headers, rows)
        response = HttpResponse(csv_data, content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="stock_overview.csv"'
        return response
    else:
        excel_bytes = export_inventory_to_excel(
            title="Stock Balances Overview",
            headers=headers,
            rows=rows,
            user=request.user,
        )
        response = HttpResponse(
            excel_bytes,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = 'attachment; filename="stock_overview.xlsx"'
        return response


@require_inventory_permission(can_view_inventory)
def export_stock_ledger(request, format="excel"):
    """Export immutable stock ledger entries to Excel or CSV."""
    entries = StockLedger.objects.select_related(
        "product", "warehouse", "location", "batch", "created_by"
    ).order_by("-transaction_timestamp")[:2000]

    headers = [
        "Tx Ref",
        "Timestamp",
        "Type",
        "Product Code",
        "Product Name",
        "Warehouse",
        "Location",
        "Batch",
        "Qty In",
        "Qty Out",
        "Running Balance",
        "Ref Document",
    ]
    include_val = can_view_valuation(request.user)
    if include_val:
        headers.extend(["Unit Cost", "Total Cost"])

    rows = []
    for e in entries:
        row = [
            e.transaction_reference,
            e.transaction_timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            e.get_transaction_type_display(),
            e.product.code,
            e.product.name,
            e.warehouse.code,
            e.location.code if e.location else "",
            e.batch.batch_number if e.batch else "",
            e.quantity_in,
            e.quantity_out,
            e.running_balance,
            e.reference_document,
        ]
        if include_val:
            row.extend([e.unit_cost, e.total_cost])
        rows.append(row)

    if format == "csv":
        csv_data = export_inventory_to_csv(headers, rows)
        response = HttpResponse(csv_data, content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="stock_ledger.csv"'
        return response
    else:
        excel_bytes = export_inventory_to_excel(
            title="Stock Movement Ledger",
            headers=headers,
            rows=rows,
            user=request.user,
        )
        response = HttpResponse(
            excel_bytes,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = 'attachment; filename="stock_ledger.xlsx"'
        return response
