"""
DRF ViewSets for Kaveri Foods ERP Inventory module.
Includes full CRUD for Warehouses, Locations, Opening Stock, Movements,
and Read-Only access for Balances, Batches, Alerts, and the Immutable Ledger.
"""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db.models import Q
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.inventory.api.permissions import (
    HasInventoryViewPermission,
    HasMovementManagePermission,
    HasWarehouseManagePermission,
)
from apps.inventory.api.serializers import (
    BatchSerializer,
    OpeningStockEntrySerializer,
    StockAlertSerializer,
    StockBalanceSerializer,
    StockLedgerSerializer,
    StockMovementSerializer,
    StorageLocationSerializer,
    WarehouseSerializer,
)
from apps.inventory.models import (
    Batch,
    OpeningStockEntry,
    StockAlert,
    StockBalance,
    StockLedger,
    StockMovement,
    StockMovementItem,
    StorageLocation,
    Warehouse,
)
from apps.inventory.permissions import (
    can_approve_movement,
    can_manage_opening_stock,
    can_manage_warehouse,
)
from apps.inventory.services import (
    execute_opening_stock,
    execute_stock_movement,
    record_stock_audit,
)


class WarehouseViewSet(viewsets.ModelViewSet):
    """API endpoint for Warehouses."""

    queryset = Warehouse.objects.all().order_by("code")
    serializer_class = WarehouseSerializer
    permission_classes = [HasWarehouseManagePermission]

    def perform_create(self, serializer):
        wh = serializer.save(created_by=self.request.user)
        record_stock_audit(
            user=self.request.user,
            action="API_CREATE_WAREHOUSE",
            entity_type="WAREHOUSE",
            entity_id=wh.id,
            entity_name=wh.name,
            changes=serializer.data,
            request=self.request,
        )


class StorageLocationViewSet(viewsets.ModelViewSet):
    """API endpoint for Storage Locations."""

    queryset = StorageLocation.objects.select_related("warehouse").order_by("warehouse__code", "code")
    serializer_class = StorageLocationSerializer
    permission_classes = [HasWarehouseManagePermission]

    def get_queryset(self):
        qs = super().get_queryset()
        wh_id = self.request.query_params.get("warehouse")
        if wh_id:
            qs = qs.filter(warehouse_id=wh_id)
        return qs


class BatchViewSet(viewsets.ReadOnlyModelViewSet):
    """API endpoint for Batches with FIFO ordering."""

    queryset = Batch.objects.select_related("product").order_by("expiry_date", "manufacturing_date", "batch_number")
    serializer_class = BatchSerializer
    permission_classes = [HasInventoryViewPermission]

    def get_queryset(self):
        qs = super().get_queryset()
        product_id = self.request.query_params.get("product")
        if product_id:
            qs = qs.filter(product_id=product_id)
        return qs


class StockBalanceViewSet(viewsets.ReadOnlyModelViewSet):
    """API endpoint for live Stock Balances."""

    queryset = (
        StockBalance.objects.select_related("product", "warehouse", "location", "batch", "product__base_uom")
        .order_by("product__code", "warehouse__code")
    )
    serializer_class = StockBalanceSerializer
    permission_classes = [HasInventoryViewPermission]

    def get_queryset(self):
        qs = super().get_queryset()
        wh_id = self.request.query_params.get("warehouse")
        prod_id = self.request.query_params.get("product")
        if wh_id:
            qs = qs.filter(warehouse_id=wh_id)
        if prod_id:
            qs = qs.filter(product_id=prod_id)
        return qs


class StockLedgerViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API endpoint for the Immutable Stock Ledger.
    Read-only: modifications and deletions are strictly blocked.
    """

    queryset = StockLedger.objects.select_related(
        "product", "warehouse", "location", "batch", "created_by", "approved_by"
    ).order_by("-transaction_timestamp", "-id")
    serializer_class = StockLedgerSerializer
    permission_classes = [HasInventoryViewPermission]

    def get_queryset(self):
        qs = super().get_queryset()
        prod_id = self.request.query_params.get("product")
        wh_id = self.request.query_params.get("warehouse")
        tx_type = self.request.query_params.get("tx_type")
        if prod_id:
            qs = qs.filter(product_id=prod_id)
        if wh_id:
            qs = qs.filter(warehouse_id=wh_id)
        if tx_type:
            qs = qs.filter(transaction_type=tx_type)
        return qs


class OpeningStockViewSet(viewsets.ModelViewSet):
    """API endpoint for Opening Stock Entries."""

    queryset = OpeningStockEntry.objects.select_related(
        "product", "warehouse", "location", "created_by", "approved_by"
    ).order_by("-entry_date", "-id")
    serializer_class = OpeningStockEntrySerializer
    permission_classes = [HasInventoryViewPermission]

    def perform_create(self, serializer):
        if not can_manage_opening_stock(self.request.user):
            raise ValidationError("You do not have permission to create opening stock entries.")
        entry = serializer.save(created_by=self.request.user, status="DRAFT")
        record_stock_audit(
            user=self.request.user,
            action="API_CREATE_OPENING_STOCK",
            entity_type="OPENING_STOCK",
            entity_id=entry.id,
            entity_name=entry.entry_number,
            changes=serializer.data,
            request=self.request,
        )

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        entry = self.get_object()
        if not can_manage_opening_stock(request.user):
            return Response(
                {"error": "Permission denied. Only Owner, Admin Desk, or Accountant can approve opening stock."},
                status=status.HTTP_403_FORBIDDEN,
            )
        try:
            execute_opening_stock(entry, request.user)
            return Response(OpeningStockEntrySerializer(entry, context={"request": request}).data)
        except ValidationError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class StockMovementViewSet(viewsets.ModelViewSet):
    """API endpoint for Stock Movements."""

    queryset = (
        StockMovement.objects.select_related(
            "source_warehouse", "dest_warehouse", "created_by", "approved_by"
        )
        .prefetch_related("items__product")
        .order_by("-movement_date", "-id")
    )
    serializer_class = StockMovementSerializer
    permission_classes = [HasMovementManagePermission]

    def perform_create(self, serializer):
        movement = serializer.save(created_by=self.request.user, status="DRAFT")
        record_stock_audit(
            user=self.request.user,
            action="API_CREATE_MOVEMENT",
            entity_type="STOCK_MOVEMENT",
            entity_id=movement.id,
            entity_name=movement.movement_number,
            changes=serializer.data,
            request=self.request,
        )

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        movement = self.get_object()
        if not can_approve_movement(request.user, movement_type=movement.movement_type):
            return Response(
                {"error": f"Permission denied for approving {movement.movement_type} movement."},
                status=status.HTTP_403_FORBIDDEN,
            )
        try:
            execute_stock_movement(movement, request.user)
            return Response(StockMovementSerializer(movement, context={"request": request}).data)
        except ValidationError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class StockAlertViewSet(viewsets.ReadOnlyModelViewSet):
    """API endpoint for Stock Alerts."""

    queryset = StockAlert.objects.select_related("product", "warehouse", "batch").order_by("-created_at")
    serializer_class = StockAlertSerializer
    permission_classes = [HasInventoryViewPermission]

    @action(detail=True, methods=["post"])
    def resolve(self, request, pk=None):
        alert = self.get_object()
        alert.is_resolved = True
        alert.save(update_fields=["is_resolved"])
        return Response(StockAlertSerializer(alert, context={"request": request}).data)
