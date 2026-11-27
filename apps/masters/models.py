"""
Master Data Models for Kaveri Foods Order-to-Audit ERP.
Includes:
- Product Categories (parent-child hierarchical)
- Unit of Measurement (UOM) & Dimensional Conversions
- Product Master (SKU, types, UOM, HSN, stock thresholds, costing/pricing)
- Customer Master (retailer/distributor, price tiers, credit limits, GSTIN)
- Supplier Master (vendors, contact details, payment terms, GSTIN/PAN)
- Product Pricing (standard, tier, customer-specific, date intervals)
- GST Tax Configuration (centralized rates, CGST/SGST/IGST breakdown)
- Master Audit Log (immutable event trail for master changes, imports, exports)
"""

from decimal import Decimal
from typing import ClassVar

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import models, transaction

from apps.masters.validators import (
    validate_gstin,
    validate_hsn_code,
    validate_pan,
    validate_state_code,
)

User = get_user_model()


class Unit(models.Model):
    """
    Standard Unit of Measurement (UOM) for materials, output packs, and recipes.
    """

    MEASUREMENT_TYPES: ClassVar[tuple] = (
        ("weight", "Weight (Mass)"),
        ("volume", "Volume (Liquid)"),
        ("count", "Count / Discrete Units"),
        ("packaging", "Packaging / Indivisible Units"),
    )

    code = models.CharField(max_length=16, unique=True, help_text="Unique unit symbol (e.g. KG, G, L, ML, PC, PKT, CARTON).")
    name = models.CharField(max_length=64, help_text="Descriptive unit name (e.g. Kilogram, Gram, Litre, Piece).")
    symbol = models.CharField(max_length=16, help_text="Short display symbol (e.g. kg, g, l, ml, pcs).")
    measurement_type = models.CharField(max_length=16, choices=MEASUREMENT_TYPES, default="weight")
    decimal_precision = models.PositiveSmallIntegerField(default=2, help_text="Decimal display precision (0 to 4).")
    is_active = models.BooleanField(default=True, db_index=True)

    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="units_created")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("measurement_type", "code")
        verbose_name = "Unit of Measurement"
        verbose_name_plural = "Units of Measurement"

    def __str__(self):
        return f"{self.name} ({self.code})"

    def clean(self):
        self.code = self.code.strip().upper()
        if self.decimal_precision > 4:
            raise ValidationError({"decimal_precision": "Decimal precision cannot exceed 4 decimal places."})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class UnitConversion(models.Model):
    """
    Directional conversion rule between dimensionally compatible units.
    Calculation: amount_in_from_unit * conversion_factor = amount_in_to_unit.
    """

    from_unit = models.ForeignKey(Unit, on_delete=models.CASCADE, related_name="conversions_from")
    to_unit = models.ForeignKey(Unit, on_delete=models.CASCADE, related_name="conversions_to")
    conversion_factor = models.DecimalField(
        max_digits=18,
        decimal_places=8,
        help_text="Multiplier to convert from source unit to target unit (e.g. 1 kg -> 1000 g: factor=1000).",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("from_unit", "to_unit")
        verbose_name = "Unit Conversion Rule"
        verbose_name_plural = "Unit Conversion Rules"

    def __str__(self):
        return f"1 {self.from_unit.code} = {self.conversion_factor} {self.to_unit.code}"

    def clean(self):
        if self.from_unit == self.to_unit:
            raise ValidationError("Source unit and target unit cannot be the same.")
        if self.from_unit.measurement_type != self.to_unit.measurement_type:
            raise ValidationError(
                f"Cannot convert between different physical dimensions: "
                f"{self.from_unit.code} ({self.from_unit.measurement_type}) and "
                f"{self.to_unit.code} ({self.to_unit.measurement_type})."
            )
        if self.conversion_factor <= Decimal(0):
            raise ValidationError({"conversion_factor": "Conversion factor must be strictly greater than zero."})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class ProductCategory(models.Model):
    """
    Hierarchical product classification (e.g. Savories -> Murukku, Sweets, Raw Materials).
    """

    code = models.CharField(max_length=32, unique=True, help_text="Unique category identifier (e.g. SAV-MUR, RAW-FLOUR).")
    name = models.CharField(max_length=128, help_text="Category name.")
    description = models.TextField(blank=True)
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="subcategories",
        help_text="Parent category for hierarchical classification.",
    )
    is_active = models.BooleanField(default=True, db_index=True)

    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="categories_created")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("name",)
        verbose_name = "Product Category"
        verbose_name_plural = "Product Categories"

    def __str__(self):
        if self.parent:
            return f"{self.parent.name} > {self.name}"
        return self.name

    def clean(self):
        self.code = self.code.strip().upper()
        if self.parent and self.parent == self:
            raise ValidationError({"parent": "A category cannot be its own parent."})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class Product(models.Model):
    """
    Core Product Master representing raw materials, packaging, finished savories, and semi-finished mixes.
    """

    PRODUCT_TYPES: ClassVar[tuple] = (
        ("raw_material", "Raw Material"),
        ("packaging_material", "Packaging Material"),
        ("finished_goods", "Finished Goods"),
        ("semi_finished_goods", "Semi-Finished Goods"),
    )

    code = models.CharField(max_length=64, unique=True, db_index=True, help_text="Unique Product SKU / Code.")
    name = models.CharField(max_length=255, db_index=True, help_text="Full product trade name.")
    category = models.ForeignKey(
        ProductCategory,
        on_delete=models.PROTECT,
        related_name="products",
        help_text="Category classification.",
    )
    description = models.TextField(blank=True)
    product_type = models.CharField(max_length=32, choices=PRODUCT_TYPES, default="finished_goods")
    base_uom = models.ForeignKey(
        Unit,
        on_delete=models.PROTECT,
        related_name="products_base",
        help_text="Primary inventory measurement unit.",
    )
    hsn_code = models.CharField(max_length=16, blank=True, validators=[validate_hsn_code], help_text="Indian GST HSN Code.")
    gst_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Applicable GST rate percentage (e.g. 5.00, 12.00, 18.00).",
    )
    min_stock_level = models.DecimalField(
        max_digits=16,
        decimal_places=4,
        default=Decimal("0.0000"),
        help_text="Minimum factory buffer threshold in base UOM.",
    )
    reorder_level = models.DecimalField(
        max_digits=16,
        decimal_places=4,
        default=Decimal("0.0000"),
        help_text="Threshold triggering procurement or batch production.",
    )
    standard_cost = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Standard purchasing or batch production cost per unit.",
    )
    standard_price = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Standard list selling price (excluding GST) per unit.",
    )
    barcode = models.CharField(max_length=64, blank=True, db_index=True, help_text="GTIN/EAN-13 barcode.")
    is_active = models.BooleanField(default=True, db_index=True)

    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="products_created")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("code",)
        verbose_name = "Product"
        verbose_name_plural = "Products"

    def __str__(self):
        return f"{self.name} [{self.code}]"

    def clean(self):
        self.code = self.code.strip().upper()
        if self.standard_cost < Decimal("0.00"):
            raise ValidationError({"standard_cost": "Standard cost cannot be negative."})
        if self.standard_price < Decimal("0.00"):
            raise ValidationError({"standard_price": "Standard price cannot be negative."})
        if self.min_stock_level < Decimal("0.0000"):
            raise ValidationError({"min_stock_level": "Minimum stock level cannot be negative."})
        if self.reorder_level < Decimal("0.0000"):
            raise ValidationError({"reorder_level": "Reorder level cannot be negative."})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class Customer(models.Model):
    """
    Customer entity (Retailer, Distributor, Wholesaler) with GSTIN and price tier.
    """

    CUSTOMER_TYPES: ClassVar[tuple] = (
        ("retailer", "Retailer / Retail Store"),
        ("distributor", "Distributor"),
        ("wholesaler", "Wholesaler"),
        ("other", "Other Institutional Buyer"),
    )

    PRICE_TIERS: ClassVar[tuple] = (
        ("standard", "Standard Retail"),
        ("tier_1", "Tier 1 (Premium Outlet)"),
        ("tier_2", "Tier 2 (Wholesale Bulk)"),
        ("distributor", "Distributor Rate"),
    )

    code = models.CharField(max_length=32, unique=True, db_index=True, help_text="Unique customer code.")
    name = models.CharField(max_length=255, db_index=True, help_text="Registered commercial business / trade name.")
    customer_type = models.CharField(max_length=32, choices=CUSTOMER_TYPES, default="retailer")
    contact_person = models.CharField(max_length=128, blank=True)
    phone = models.CharField(max_length=32, blank=True, db_index=True)
    email = models.EmailField(blank=True)
    billing_address = models.TextField(blank=True)
    shipping_address = models.TextField(blank=True)
    city = models.CharField(max_length=64, blank=True)
    state = models.CharField(max_length=64, default="Tamil Nadu")
    pin_code = models.CharField(max_length=16, blank=True)
    gstin = models.CharField(
        max_length=15,
        blank=True,
        db_index=True,
        validators=[validate_gstin],
        help_text="15-character GST Identification Number.",
    )
    state_code = models.CharField(
        max_length=2,
        default="33",
        validators=[validate_state_code],
        help_text="2-digit Indian State Code (e.g. 33 for Tamil Nadu).",
    )
    credit_limit = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Maximum allowed outstanding balance.",
    )
    payment_terms = models.CharField(max_length=64, blank=True, default="Net 30")
    price_tier = models.CharField(max_length=32, choices=PRICE_TIERS, default="standard")
    is_active = models.BooleanField(default=True, db_index=True)

    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="customers_created")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("name",)
        verbose_name = "Customer"
        verbose_name_plural = "Customers"

    def __str__(self):
        return f"{self.name} ({self.code})"

    def clean(self):
        self.code = self.code.strip().upper()
        if self.gstin:
            self.gstin = self.gstin.strip().upper()
            if self.state_code and self.gstin[:2] != self.state_code:
                raise ValidationError(
                    {"gstin": f"First 2 digits of GSTIN ({self.gstin[:2]}) must match state code ({self.state_code})."}
                )
        if self.credit_limit < Decimal("0.00"):
            raise ValidationError({"credit_limit": "Credit limit cannot be negative."})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class Supplier(models.Model):
    """
    Vendor / Supplier master providing raw flour, edible oils, spices, and packaging pouches.
    """

    SUPPLIER_TYPES: ClassVar[tuple] = (
        ("manufacturer", "Raw Material Manufacturer"),
        ("distributor", "Distributor / Stockist"),
        ("trader", "Commodity Trader"),
        ("service", "Service / Maintenance Provider"),
    )

    code = models.CharField(max_length=32, unique=True, db_index=True, help_text="Unique supplier code.")
    name = models.CharField(max_length=255, db_index=True, help_text="Registered vendor firm name.")
    supplier_type = models.CharField(max_length=32, choices=SUPPLIER_TYPES, default="manufacturer")
    contact_person = models.CharField(max_length=128, blank=True)
    phone = models.CharField(max_length=32, blank=True, db_index=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=64, blank=True)
    state = models.CharField(max_length=64, default="Tamil Nadu")
    pin_code = models.CharField(max_length=16, blank=True)
    gstin = models.CharField(
        max_length=15,
        blank=True,
        db_index=True,
        validators=[validate_gstin],
        help_text="15-character GST Identification Number.",
    )
    pan = models.CharField(max_length=10, blank=True, validators=[validate_pan])
    payment_terms = models.CharField(max_length=64, blank=True, default="Net 15")
    bank_name = models.CharField(max_length=128, blank=True)
    bank_acc_no = models.CharField(max_length=64, blank=True)
    bank_ifsc = models.CharField(max_length=16, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="suppliers_created")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("name",)
        verbose_name = "Supplier"
        verbose_name_plural = "Suppliers"

    def __str__(self):
        return f"{self.name} ({self.code})"

    @property
    def masked_bank_acc_no(self) -> str:
        """Returns masked bank account number (e.g. *******1234) for non-privileged views."""
        if not self.bank_acc_no:
            return ""
        clean_acc = self.bank_acc_no.strip()
        if len(clean_acc) <= 4:
            return "****"
        return f"{'*' * (len(clean_acc) - 4)}{clean_acc[-4:]}"

    def clean(self):
        self.code = self.code.strip().upper()
        if self.gstin:
            self.gstin = self.gstin.strip().upper()
        if self.pan:
            self.pan = self.pan.strip().upper()

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class ProductPrice(models.Model):
    """
    Dedicated pricing records supporting:
    - Standard purchase and standard selling prices
    - Customer price tier rates
    - Customer-specific overrides
    - Date validity intervals and history
    """

    PRICE_TYPES: ClassVar[tuple] = (
        ("standard_purchase", "Standard Purchase Price"),
        ("standard_selling", "Standard Selling Price"),
        ("customer_specific", "Customer Specific Price"),
        ("price_tier", "Customer Price Tier Rate"),
    )

    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="prices")
    price_type = models.CharField(max_length=32, choices=PRICE_TYPES, default="standard_selling")
    customer = models.ForeignKey(
        Customer,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="custom_prices",
        help_text="Applicable customer when price_type is customer_specific.",
    )
    price_tier = models.CharField(
        max_length=32,
        blank=True,
        choices=Customer.PRICE_TIERS,
        help_text="Applicable tier when price_type is price_tier.",
    )
    rate = models.DecimalField(
        max_digits=14,
        decimal_places=4,
        help_text="Price rate per base UOM.",
    )
    effective_from = models.DateField(help_text="Start date of price validity.")
    effective_to = models.DateField(null=True, blank=True, help_text="End date of price validity (null = open-ended).")
    is_active = models.BooleanField(default=True, db_index=True)

    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="prices_created")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-effective_from", "product", "price_type")
        verbose_name = "Product Pricing Rule"
        verbose_name_plural = "Product Pricing Rules"

    def __str__(self):
        target = self.customer.name if self.customer else (self.get_price_tier_display() if self.price_tier else self.get_price_type_display())
        return f"{self.product.code} - {target}: ₹{self.rate} (from {self.effective_from})"

    def clean(self):
        if self.product_id and not self.product.is_active:
            raise ValidationError({"product": "Cannot define pricing for a deactivated product."})
        if self.customer_id and not self.customer.is_active:
            raise ValidationError({"customer": "Cannot define pricing for a deactivated customer."})

        if self.rate < Decimal("0.0000"):
            raise ValidationError({"rate": "Price rate cannot be negative."})

        if self.effective_to and self.effective_to < self.effective_from:
            raise ValidationError({"effective_to": "Effective-to date cannot precede effective-from date."})

        if self.price_type == "customer_specific" and not self.customer:
            raise ValidationError({"customer": "Customer must be specified for customer-specific pricing."})

        if self.price_type == "price_tier" and not self.price_tier:
            raise ValidationError({"price_tier": "Price tier must be specified for tier pricing."})

        # Overlapping period validation for the same pricing scope
        if self.is_active:
            overlap_query = ProductPrice.objects.filter(
                product=self.product,
                price_type=self.price_type,
                customer=self.customer,
                price_tier=self.price_tier,
                is_active=True,
            )
            if self.pk:
                overlap_query = overlap_query.exclude(pk=self.pk)

            for existing in overlap_query:
                # Check date overlap
                start_a, end_a = self.effective_from, self.effective_to
                start_b, end_b = existing.effective_from, existing.effective_to

                overlaps = True
                if end_a and end_a < start_b or end_b and end_b < start_a:
                    overlaps = False

                if overlaps:
                    raise ValidationError(
                        f"Active price period overlaps with existing price rule ID #{existing.pk} "
                        f"({existing.effective_from} to {existing.effective_to or 'Indefinite'}). "
                        f"Close or adjust the existing price period first."
                    )

    def save(self, *args, **kwargs):
        if self.product_id:
            with transaction.atomic():
                Product.objects.select_for_update().filter(pk=self.product_id).first()
                self.full_clean()
                return super().save(*args, **kwargs)
        self.full_clean()
        return super().save(*args, **kwargs)


class GSTTaxConfiguration(models.Model):
    """
    Centralized GST Tax rate and HSN configuration.
    Foundation for CGST / SGST (intra-state) and IGST (inter-state) calculation.
    """

    hsn_code = models.CharField(max_length=16, db_index=True, validators=[validate_hsn_code], help_text="HSN Code.")
    description = models.CharField(max_length=255, help_text="Commodity description (e.g. Murukku, Mixture, Rice Flour).")
    gst_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        help_text="Total GST Rate percentage (e.g. 5.00, 12.00, 18.00).",
    )
    cgst_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        help_text="Central GST portion (half of total rate for intra-state).",
    )
    sgst_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        help_text="State GST portion (half of total rate for intra-state).",
    )
    igst_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        help_text="Integrated GST portion (equal to total rate for inter-state).",
    )
    state_code = models.CharField(
        max_length=2,
        default="33",
        validators=[validate_state_code],
        help_text="Default State Code for intra-state applicability (e.g. 33 for Tamil Nadu).",
    )
    effective_from = models.DateField(help_text="Start date of tax rate applicability.")
    effective_to = models.DateField(null=True, blank=True, help_text="End date of tax rate (null = open-ended).")
    is_active = models.BooleanField(default=True, db_index=True)

    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="tax_configs_created")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-effective_from", "hsn_code")
        verbose_name = "GST Tax Configuration"
        verbose_name_plural = "GST Tax Configurations"

    def __str__(self):
        return f"HSN {self.hsn_code} - {self.gst_rate}% ({self.description})"

    def clean(self):
        if self.effective_to and self.effective_to < self.effective_from:
            raise ValidationError({"effective_to": "Effective-to date cannot precede effective-from date."})
        if self.cgst_rate + self.sgst_rate != self.gst_rate:
            raise ValidationError("CGST rate + SGST rate must exactly equal the total GST rate.")
        if self.igst_rate != self.gst_rate:
            raise ValidationError("IGST rate must equal the total GST rate.")

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class MasterAuditLog(models.Model):
    """
    Immutable audit trail for all master data operations.
    Ordinary users cannot modify or delete audit rows.
    """

    ACTION_CHOICES: ClassVar[tuple] = (
        ("create", "Create Record"),
        ("update", "Update Record"),
        ("deactivate", "Deactivate Record"),
        ("import", "Bulk Import"),
        ("export", "Excel/CSV Export"),
        ("pricing_change", "Pricing Change"),
        ("tax_change", "Tax Configuration Change"),
    )

    MODULE_CHOICES: ClassVar[tuple] = (
        ("category", "Product Category"),
        ("uom", "Unit of Measurement"),
        ("product", "Product Master"),
        ("customer", "Customer Master"),
        ("supplier", "Supplier Master"),
        ("pricing", "Product Pricing"),
        ("gst", "GST Tax Configuration"),
    )

    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="master_audit_logs")
    action = models.CharField(max_length=32, choices=ACTION_CHOICES)
    module = models.CharField(max_length=32, choices=MODULE_CHOICES)
    record_id = models.CharField(max_length=64, db_index=True)
    record_name = models.CharField(max_length=255)
    changes = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "Master Audit Log"
        verbose_name_plural = "Master Audit Logs"

    def __str__(self):
        username = self.user.username if self.user else "System"
        return f"[{self.created_at:%Y-%m-%d %H:%M}] {username} {self.action} on {self.module} #{self.record_id}"

    def save(self, *args, **kwargs):
        if self.pk and MasterAuditLog.objects.filter(pk=self.pk).exists():
            raise PermissionError("MasterAuditLog entries are strictly immutable and cannot be updated.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError("MasterAuditLog entries are strictly immutable and cannot be deleted.")
