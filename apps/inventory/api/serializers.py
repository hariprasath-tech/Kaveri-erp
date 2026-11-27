"""
DRF Serializers for Inventory Management entities.
Strictly zero-float Decimal formatting for all quantities and monetary values.
Dynamic masking of valuation rates for roles without financial authorization.
"""

from decimal import Decimal

from rest_framework import serializers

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
from apps.inventory.permissions import can_view_valuation


class WarehouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Warehouse
        fields = ("id", "code", "name", "plant_name", "address", "is_active", "created_at", "updated_at")


class StorageLocationSerializer(serializers.ModelSerializer):
    warehouse_code = serializers.CharField(source="warehouse.code", read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)

    class Meta:
        model = StorageLocation
        fields = ("id", "warehouse", "warehouse_code", "warehouse_name", "code", "name", "sub_location", "is_active")


class BatchSerializer(serializers.ModelSerializer):
    product_code = serializers.CharField(source="product.code", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    is_expired = serializers.BooleanField(read_only=True)
    is_near_expiry = serializers.BooleanField(read_only=True)

    class Meta:
        model = Batch
        fields = (
            "id",
            "batch_number",
            "product",
            "product_code",
            "product_name",
            "manufacturing_date",
            "expiry_date",
            "status",
            "is_expired",
            "is_near_expiry",
            "created_at",
        )


class StockBalanceSerializer(serializers.ModelSerializer):
    product_code = serializers.CharField(source="product.code", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    uom_code = serializers.CharField(source="product.base_uom.code", read_only=True)
    warehouse_code = serializers.CharField(source="warehouse.code", read_only=True)
    location_code = serializers.CharField(source="location.code", read_only=True, default="")
    batch_number = serializers.CharField(source="batch.batch_number", read_only=True, default="")
    available_quantity = serializers.DecimalField(max_digits=18, decimal_places=4, read_only=True)
    valuation_rate = serializers.SerializerMethodField()
    total_valuation = serializers.SerializerMethodField()

    class Meta:
        model = StockBalance
        fields = (
            "id",
            "product",
            "product_code",
            "product_name",
            "uom_code",
            "warehouse",
            "warehouse_code",
            "location",
            "location_code",
            "batch",
            "batch_number",
            "quantity",
            "allocated_quantity",
            "available_quantity",
            "valuation_rate",
            "total_valuation",
            "updated_at",
        )

    def get_valuation_rate(self, obj) -> str | None:
        user = self.context.get("request").user if self.context.get("request") else None
        if user and can_view_valuation(user):
            return str(obj.valuation_rate)
        return None

    def get_total_valuation(self, obj) -> str | None:
        user = self.context.get("request").user if self.context.get("request") else None
        if user and can_view_valuation(user):
            return str(obj.total_valuation)
        return None


class StockLedgerSerializer(serializers.ModelSerializer):
    product_code = serializers.CharField(source="product.code", read_only=True)
    warehouse_code = serializers.CharField(source="warehouse.code", read_only=True)
    location_code = serializers.CharField(source="location.code", read_only=True, default="")
    batch_number = serializers.CharField(source="batch.batch_number", read_only=True, default="")
    created_by_username = serializers.CharField(source="created_by.username", read_only=True, default="")
    approved_by_username = serializers.CharField(source="approved_by.username", read_only=True, default="")
    unit_cost = serializers.SerializerMethodField()
    total_cost = serializers.SerializerMethodField()

    class Meta:
        model = StockLedger
        fields = (
            "id",
            "transaction_reference",
            "product",
            "product_code",
            "warehouse",
            "warehouse_code",
            "location",
            "location_code",
            "batch",
            "batch_number",
            "transaction_type",
            "reference_document",
            "quantity_in",
            "quantity_out",
            "unit_cost",
            "total_cost",
            "running_balance",
            "transaction_timestamp",
            "created_by_username",
            "approved_by_username",
            "notes",
        )

    def get_unit_cost(self, obj) -> str | None:
        user = self.context.get("request").user if self.context.get("request") else None
        if user and can_view_valuation(user):
            return str(obj.unit_cost)
        return None

    def get_total_cost(self, obj) -> str | None:
        user = self.context.get("request").user if self.context.get("request") else None
        if user and can_view_valuation(user):
            return str(obj.total_cost)
        return None


class OpeningStockEntrySerializer(serializers.ModelSerializer):
    product_code = serializers.CharField(source="product.code", read_only=True)
    warehouse_code = serializers.CharField(source="warehouse.code", read_only=True)
    location_code = serializers.CharField(source="location.code", read_only=True, default="")
    created_by_username = serializers.CharField(source="created_by.username", read_only=True, default="")
    approved_by_username = serializers.CharField(source="approved_by.username", read_only=True, default="")

    class Meta:
        model = OpeningStockEntry
        fields = (
            "id",
            "entry_number",
            "entry_date",
            "warehouse",
            "warehouse_code",
            "location",
            "location_code",
            "product",
            "product_code",
            "batch_number",
            "manufacturing_date",
            "expiry_date",
            "quantity",
            "unit_cost",
            "total_value",
            "status",
            "reference_number",
            "notes",
            "created_by_username",
            "approved_by_username",
            "approved_at",
            "created_at",
        )


class StockMovementItemSerializer(serializers.ModelSerializer):
    product_code = serializers.CharField(source="product.code", read_only=True)
    batch_number = serializers.CharField(source="batch.batch_number", read_only=True, default="")

    class Meta:
        model = StockMovementItem
        fields = (
            "id",
            "product",
            "product_code",
            "batch",
            "batch_number",
            "quantity",
            "unit_cost",
            "total_cost",
            "notes",
        )


class StockMovementSerializer(serializers.ModelSerializer):
    source_warehouse_code = serializers.CharField(source="source_warehouse.code", read_only=True, default="")
    dest_warehouse_code = serializers.CharField(source="dest_warehouse.code", read_only=True, default="")
    items = StockMovementItemSerializer(many=True, read_only=True)
    created_by_username = serializers.CharField(source="created_by.username", read_only=True, default="")
    approved_by_username = serializers.CharField(source="approved_by.username", read_only=True, default="")

    class Meta:
        model = StockMovement
        fields = (
            "id",
            "movement_number",
            "movement_type",
            "status",
            "source_warehouse",
            "source_warehouse_code",
            "source_location",
            "dest_warehouse",
            "dest_warehouse_code",
            "dest_location",
            "movement_date",
            "reference_document",
            "reason",
            "items",
            "created_by_username",
            "approved_by_username",
            "approved_at",
            "created_at",
        )


class StockAlertSerializer(serializers.ModelSerializer):
    product_code = serializers.CharField(source="product.code", read_only=True)
    warehouse_code = serializers.CharField(source="warehouse.code", read_only=True, default="")
    batch_number = serializers.CharField(source="batch.batch_number", read_only=True, default="")

    class Meta:
        model = StockAlert
        fields = (
            "id",
            "product",
            "product_code",
            "warehouse",
            "warehouse_code",
            "batch",
            "batch_number",
            "alert_type",
            "current_quantity",
            "threshold_quantity",
            "is_resolved",
            "resolved_at",
            "created_at",
        )
