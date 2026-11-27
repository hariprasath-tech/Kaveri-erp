"""
DRF Serializers for Master Data entities.
Strictly zero-float Decimal formatting for prices, rates, taxes, and quantities.
Supports dynamic masking of sensitive supplier banking records.
"""

from decimal import Decimal

from rest_framework import serializers

from apps.masters.models import (
    Customer,
    GSTTaxConfiguration,
    Product,
    ProductCategory,
    ProductPrice,
    Supplier,
    Unit,
)
from apps.masters.permissions import can_view_sensitive_banking

# ==============================================================================
# Category & Unit Serializers
# ==============================================================================


class ProductCategorySerializer(serializers.ModelSerializer):
    parent_name = serializers.CharField(source="parent.name", read_only=True)

    class Meta:
        model = ProductCategory
        fields = ("id", "code", "name", "description", "parent", "parent_name", "is_active")


class ProductCategoryWriteSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(default=True, required=False)

    class Meta:
        model = ProductCategory
        fields = ("id", "code", "name", "description", "parent", "is_active")

    def validate_code(self, value):
        return value.strip().upper()


class UnitSerializer(serializers.ModelSerializer):
    measurement_type_display = serializers.CharField(source="get_measurement_type_display", read_only=True)

    class Meta:
        model = Unit
        fields = (
            "id",
            "code",
            "name",
            "symbol",
            "measurement_type",
            "measurement_type_display",
            "decimal_precision",
            "is_active",
        )


class UnitWriteSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(default=True, required=False)

    class Meta:
        model = Unit
        fields = ("id", "code", "name", "symbol", "measurement_type", "decimal_precision", "is_active")

    def validate_code(self, value):
        return value.strip().upper()


# ==============================================================================
# Product Serializers
# ==============================================================================


class ProductListSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    category_code = serializers.CharField(source="category.code", read_only=True)
    base_uom_code = serializers.CharField(source="base_uom.code", read_only=True)
    base_uom_symbol = serializers.CharField(source="base_uom.symbol", read_only=True)
    product_type_display = serializers.CharField(source="get_product_type_display", read_only=True)

    class Meta:
        model = Product
        fields = (
            "id",
            "code",
            "name",
            "category",
            "category_code",
            "category_name",
            "product_type",
            "product_type_display",
            "base_uom",
            "base_uom_code",
            "base_uom_symbol",
            "hsn_code",
            "gst_percentage",
            "min_stock_level",
            "reorder_level",
            "standard_cost",
            "standard_price",
            "barcode",
            "is_active",
            "updated_at",
        )


class ProductDetailSerializer(serializers.ModelSerializer):
    category = ProductCategorySerializer(read_only=True)
    base_uom = UnitSerializer(read_only=True)
    product_type_display = serializers.CharField(source="get_product_type_display", read_only=True)
    created_by_username = serializers.CharField(source="created_by.username", read_only=True)

    class Meta:
        model = Product
        fields = (
            "id",
            "code",
            "name",
            "category",
            "product_type",
            "product_type_display",
            "base_uom",
            "description",
            "hsn_code",
            "gst_percentage",
            "min_stock_level",
            "reorder_level",
            "standard_cost",
            "standard_price",
            "barcode",
            "is_active",
            "created_by_username",
            "created_at",
            "updated_at",
        )


class ProductWriteSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(default=True, required=False)

    class Meta:
        model = Product
        fields = (
            "id",
            "code",
            "name",
            "category",
            "description",
            "product_type",
            "base_uom",
            "hsn_code",
            "gst_percentage",
            "min_stock_level",
            "reorder_level",
            "standard_cost",
            "standard_price",
            "barcode",
            "is_active",
        )

    def validate_code(self, value):
        return value.strip().upper()


# ==============================================================================
# Customer Serializers
# ==============================================================================


class CustomerListSerializer(serializers.ModelSerializer):
    customer_type_display = serializers.CharField(source="get_customer_type_display", read_only=True)
    price_tier_display = serializers.CharField(source="get_price_tier_display", read_only=True)

    class Meta:
        model = Customer
        fields = (
            "id",
            "code",
            "name",
            "customer_type",
            "customer_type_display",
            "contact_person",
            "phone",
            "email",
            "city",
            "state",
            "gstin",
            "credit_limit",
            "price_tier",
            "price_tier_display",
            "is_active",
            "updated_at",
        )


class CustomerDetailSerializer(serializers.ModelSerializer):
    customer_type_display = serializers.CharField(source="get_customer_type_display", read_only=True)
    price_tier_display = serializers.CharField(source="get_price_tier_display", read_only=True)
    created_by_username = serializers.CharField(source="created_by.username", read_only=True)

    class Meta:
        model = Customer
        fields = (
            "id",
            "code",
            "name",
            "customer_type",
            "customer_type_display",
            "contact_person",
            "phone",
            "email",
            "billing_address",
            "shipping_address",
            "city",
            "state",
            "pin_code",
            "gstin",
            "state_code",
            "credit_limit",
            "payment_terms",
            "price_tier",
            "price_tier_display",
            "is_active",
            "created_by_username",
            "created_at",
            "updated_at",
        )


class CustomerWriteSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(default=True, required=False)

    class Meta:
        model = Customer
        fields = (
            "id",
            "code",
            "name",
            "customer_type",
            "contact_person",
            "phone",
            "email",
            "billing_address",
            "shipping_address",
            "city",
            "state",
            "pin_code",
            "gstin",
            "state_code",
            "credit_limit",
            "payment_terms",
            "price_tier",
            "is_active",
        )

    def validate_code(self, value):
        return value.strip().upper()

    def validate_gstin(self, value):
        return value.strip().upper() if value else value


# ==============================================================================
# Supplier Serializers
# ==============================================================================


class SupplierListSerializer(serializers.ModelSerializer):
    supplier_type_display = serializers.CharField(source="get_supplier_type_display", read_only=True)
    bank_acc_no = serializers.SerializerMethodField()
    bank_ifsc = serializers.SerializerMethodField()

    class Meta:
        model = Supplier
        fields = (
            "id",
            "code",
            "name",
            "supplier_type",
            "supplier_type_display",
            "contact_person",
            "phone",
            "email",
            "city",
            "state",
            "gstin",
            "pan",
            "bank_name",
            "bank_acc_no",
            "bank_ifsc",
            "is_active",
            "updated_at",
        )

    def get_bank_acc_no(self, obj):
        request = self.context.get("request")
        if request and can_view_sensitive_banking(request.user):
            return obj.bank_acc_no
        return obj.masked_bank_acc_no

    def get_bank_ifsc(self, obj):
        request = self.context.get("request")
        if request and can_view_sensitive_banking(request.user):
            return obj.bank_ifsc
        return "****" if obj.bank_ifsc else ""


class SupplierDetailSerializer(serializers.ModelSerializer):
    supplier_type_display = serializers.CharField(source="get_supplier_type_display", read_only=True)
    created_by_username = serializers.CharField(source="created_by.username", read_only=True)
    bank_acc_no = serializers.SerializerMethodField()
    bank_ifsc = serializers.SerializerMethodField()

    class Meta:
        model = Supplier
        fields = (
            "id",
            "code",
            "name",
            "supplier_type",
            "supplier_type_display",
            "contact_person",
            "phone",
            "email",
            "address",
            "city",
            "state",
            "pin_code",
            "gstin",
            "pan",
            "payment_terms",
            "bank_name",
            "bank_acc_no",
            "bank_ifsc",
            "is_active",
            "created_by_username",
            "created_at",
            "updated_at",
        )

    def get_bank_acc_no(self, obj):
        request = self.context.get("request")
        if request and can_view_sensitive_banking(request.user):
            return obj.bank_acc_no
        return obj.masked_bank_acc_no

    def get_bank_ifsc(self, obj):
        request = self.context.get("request")
        if request and can_view_sensitive_banking(request.user):
            return obj.bank_ifsc
        return "****" if obj.bank_ifsc else ""


class SupplierWriteSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(default=True, required=False)

    class Meta:
        model = Supplier
        fields = (
            "id",
            "code",
            "name",
            "supplier_type",
            "contact_person",
            "phone",
            "email",
            "address",
            "city",
            "state",
            "pin_code",
            "gstin",
            "pan",
            "payment_terms",
            "bank_name",
            "bank_acc_no",
            "bank_ifsc",
            "is_active",
        )

    def validate_code(self, value):
        return value.strip().upper()

    def validate_gstin(self, value):
        return value.strip().upper() if value else value

    def validate_pan(self, value):
        return value.strip().upper() if value else value


# ==============================================================================
# Pricing Serializers
# ==============================================================================


class ProductPriceListSerializer(serializers.ModelSerializer):
    product_code = serializers.CharField(source="product.code", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    customer_name = serializers.CharField(source="customer.name", read_only=True, default="")
    price_type_display = serializers.CharField(source="get_price_type_display", read_only=True)
    price_tier_display = serializers.CharField(source="get_price_tier_display", read_only=True, default="")

    class Meta:
        model = ProductPrice
        fields = (
            "id",
            "product",
            "product_code",
            "product_name",
            "price_type",
            "price_type_display",
            "customer",
            "customer_name",
            "price_tier",
            "price_tier_display",
            "rate",
            "effective_from",
            "effective_to",
            "is_active",
            "updated_at",
        )


class ProductPriceDetailSerializer(serializers.ModelSerializer):
    product = ProductListSerializer(read_only=True)
    customer = CustomerListSerializer(read_only=True)
    price_type_display = serializers.CharField(source="get_price_type_display", read_only=True)
    price_tier_display = serializers.CharField(source="get_price_tier_display", read_only=True, default="")
    created_by_username = serializers.CharField(source="created_by.username", read_only=True)

    class Meta:
        model = ProductPrice
        fields = (
            "id",
            "product",
            "price_type",
            "price_type_display",
            "customer",
            "price_tier",
            "price_tier_display",
            "rate",
            "effective_from",
            "effective_to",
            "is_active",
            "created_by_username",
            "created_at",
            "updated_at",
        )


class ProductPriceWriteSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(default=True, required=False)

    class Meta:
        model = ProductPrice
        fields = (
            "id",
            "product",
            "price_type",
            "customer",
            "price_tier",
            "rate",
            "effective_from",
            "effective_to",
            "is_active",
        )


# ==============================================================================
# GST Tax Configuration Serializers
# ==============================================================================


class GSTTaxConfigurationSerializer(serializers.ModelSerializer):
    created_by_username = serializers.CharField(source="created_by.username", read_only=True)

    class Meta:
        model = GSTTaxConfiguration
        fields = (
            "id",
            "hsn_code",
            "description",
            "gst_rate",
            "cgst_rate",
            "sgst_rate",
            "igst_rate",
            "state_code",
            "effective_from",
            "effective_to",
            "is_active",
            "created_by_username",
            "created_at",
            "updated_at",
        )


class GSTTaxConfigurationWriteSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(default=True, required=False)

    class Meta:
        model = GSTTaxConfiguration
        fields = (
            "id",
            "hsn_code",
            "description",
            "gst_rate",
            "cgst_rate",
            "sgst_rate",
            "igst_rate",
            "state_code",
            "effective_from",
            "effective_to",
            "is_active",
        )
