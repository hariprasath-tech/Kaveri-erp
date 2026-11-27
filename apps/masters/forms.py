"""
Django Forms for Kaveri Foods ERP Master Data CRUD operations.
Uses Tailwind CSS form input styling consistent with ERP design tokens.
"""

from typing import ClassVar

from django import forms

from apps.masters.models import (
    Customer,
    GSTTaxConfiguration,
    Product,
    ProductCategory,
    ProductPrice,
    Supplier,
    Unit,
    UnitConversion,
)

INPUT_CLASSES = (
    "w-full px-3 py-2 text-xs rounded-md border border-line bg-surface text-ink "
    "focus:outline-none focus:ring-2 focus:ring-[#164e3b] focus:border-transparent transition-colors"
)
SELECT_CLASSES = (
    "w-full px-3 py-2 text-xs rounded-md border border-line bg-surface text-ink "
    "focus:outline-none focus:ring-2 focus:ring-[#164e3b] focus:border-transparent transition-colors"
)
CHECKBOX_CLASSES = (
    "h-4 w-4 rounded border-line text-[#164e3b] focus:ring-[#164e3b]"
)


class ProductCategoryForm(forms.ModelForm):
    class Meta:
        model = ProductCategory
        fields = ("code", "name", "description", "parent", "is_active")
        widgets: ClassVar[dict] = {
            "code": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. SAV-MURUKKU"}),
            "name": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. Traditional Murukku"}),
            "description": forms.Textarea(attrs={"class": INPUT_CLASSES, "rows": 3, "placeholder": "Category description..."}),
            "parent": forms.Select(attrs={"class": SELECT_CLASSES}),
            "is_active": forms.CheckboxInput(attrs={"class": CHECKBOX_CLASSES}),
        }


class UnitForm(forms.ModelForm):
    class Meta:
        model = Unit
        fields = ("code", "name", "symbol", "measurement_type", "decimal_precision", "is_active")
        widgets: ClassVar[dict] = {
            "code": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. KG, G, L, PKT"}),
            "name": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. Kilogram"}),
            "symbol": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. kg"}),
            "measurement_type": forms.Select(attrs={"class": SELECT_CLASSES}),
            "decimal_precision": forms.NumberInput(attrs={"class": INPUT_CLASSES, "min": 0, "max": 4}),
            "is_active": forms.CheckboxInput(attrs={"class": CHECKBOX_CLASSES}),
        }


class UnitConversionForm(forms.ModelForm):
    class Meta:
        model = UnitConversion
        fields = ("from_unit", "to_unit", "conversion_factor", "is_active")
        widgets: ClassVar[dict] = {
            "from_unit": forms.Select(attrs={"class": SELECT_CLASSES}),
            "to_unit": forms.Select(attrs={"class": SELECT_CLASSES}),
            "conversion_factor": forms.NumberInput(attrs={"class": INPUT_CLASSES, "step": "0.00000001", "placeholder": "e.g. 1000.00000000"}),
            "is_active": forms.CheckboxInput(attrs={"class": CHECKBOX_CLASSES}),
        }


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = (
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
        widgets: ClassVar[dict] = {
            "code": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. MUR-200G"}),
            "name": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. Butter Murukku 200g Pouch"}),
            "category": forms.Select(attrs={"class": SELECT_CLASSES}),
            "description": forms.Textarea(attrs={"class": INPUT_CLASSES, "rows": 3, "placeholder": "Product specifications..."}),
            "product_type": forms.Select(attrs={"class": SELECT_CLASSES}),
            "base_uom": forms.Select(attrs={"class": SELECT_CLASSES}),
            "hsn_code": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. 1905"}),
            "gst_percentage": forms.NumberInput(attrs={"class": INPUT_CLASSES, "step": "0.01", "placeholder": "12.00"}),
            "min_stock_level": forms.NumberInput(attrs={"class": INPUT_CLASSES, "step": "0.0001", "placeholder": "100.0000"}),
            "reorder_level": forms.NumberInput(attrs={"class": INPUT_CLASSES, "step": "0.0001", "placeholder": "250.0000"}),
            "standard_cost": forms.NumberInput(attrs={"class": INPUT_CLASSES, "step": "0.01", "placeholder": "30.00"}),
            "standard_price": forms.NumberInput(attrs={"class": INPUT_CLASSES, "step": "0.01", "placeholder": "50.00"}),
            "barcode": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. 8901234567890"}),
            "is_active": forms.CheckboxInput(attrs={"class": CHECKBOX_CLASSES}),
        }


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = (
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
        widgets: ClassVar[dict] = {
            "code": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. CUST-001"}),
            "name": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. Annapoorna Department Stores"}),
            "customer_type": forms.Select(attrs={"class": SELECT_CLASSES}),
            "contact_person": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "Contact Name"}),
            "phone": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "+91 98765 43210"}),
            "email": forms.EmailInput(attrs={"class": INPUT_CLASSES, "placeholder": "orders@store.com"}),
            "billing_address": forms.Textarea(attrs={"class": INPUT_CLASSES, "rows": 2, "placeholder": "Billing address..."}),
            "shipping_address": forms.Textarea(attrs={"class": INPUT_CLASSES, "rows": 2, "placeholder": "Shipping address (if different)..."}),
            "city": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. Madurai"}),
            "state": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "Tamil Nadu"}),
            "pin_code": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "625001"}),
            "gstin": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "33AAAAA0000A1Z5"}),
            "state_code": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "33"}),
            "credit_limit": forms.NumberInput(attrs={"class": INPUT_CLASSES, "step": "0.01", "placeholder": "50000.00"}),
            "payment_terms": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "Net 30"}),
            "price_tier": forms.Select(attrs={"class": SELECT_CLASSES}),
            "is_active": forms.CheckboxInput(attrs={"class": CHECKBOX_CLASSES}),
        }


class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = (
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
        widgets: ClassVar[dict] = {
            "code": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. SUP-001"}),
            "name": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. Sri Murugan Modern Rice & Flour Mills"}),
            "supplier_type": forms.Select(attrs={"class": SELECT_CLASSES}),
            "contact_person": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "Manager Name"}),
            "phone": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "+91 94431 23456"}),
            "email": forms.EmailInput(attrs={"class": INPUT_CLASSES, "placeholder": "sales@flourmill.com"}),
            "address": forms.Textarea(attrs={"class": INPUT_CLASSES, "rows": 2, "placeholder": "Mill / Office Address..."}),
            "city": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "Tirunelveli"}),
            "state": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "Tamil Nadu"}),
            "pin_code": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "627001"}),
            "gstin": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "33AAAAA0000A1Z5"}),
            "pan": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "AAAAA0000A"}),
            "payment_terms": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "Net 15"}),
            "bank_name": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "State Bank of India"}),
            "bank_acc_no": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "Account Number"}),
            "bank_ifsc": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "SBIN0001234"}),
            "is_active": forms.CheckboxInput(attrs={"class": CHECKBOX_CLASSES}),
        }


class ProductPriceForm(forms.ModelForm):
    class Meta:
        model = ProductPrice
        fields = (
            "product",
            "price_type",
            "customer",
            "price_tier",
            "rate",
            "effective_from",
            "effective_to",
            "is_active",
        )
        widgets: ClassVar[dict] = {
            "product": forms.Select(attrs={"class": SELECT_CLASSES}),
            "price_type": forms.Select(attrs={"class": SELECT_CLASSES}),
            "customer": forms.Select(attrs={"class": SELECT_CLASSES}),
            "price_tier": forms.Select(attrs={"class": SELECT_CLASSES}),
            "rate": forms.NumberInput(attrs={"class": INPUT_CLASSES, "step": "0.0001", "placeholder": "50.0000"}),
            "effective_from": forms.DateInput(attrs={"class": INPUT_CLASSES, "type": "date"}),
            "effective_to": forms.DateInput(attrs={"class": INPUT_CLASSES, "type": "date"}),
            "is_active": forms.CheckboxInput(attrs={"class": CHECKBOX_CLASSES}),
        }


class GSTTaxConfigurationForm(forms.ModelForm):
    class Meta:
        model = GSTTaxConfiguration
        fields = (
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
        widgets: ClassVar[dict] = {
            "hsn_code": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. 1905"}),
            "description": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "Murukku, Savories, Snacks"}),
            "gst_rate": forms.NumberInput(attrs={"class": INPUT_CLASSES, "step": "0.01", "placeholder": "12.00"}),
            "cgst_rate": forms.NumberInput(attrs={"class": INPUT_CLASSES, "step": "0.01", "placeholder": "6.00"}),
            "sgst_rate": forms.NumberInput(attrs={"class": INPUT_CLASSES, "step": "0.01", "placeholder": "6.00"}),
            "igst_rate": forms.NumberInput(attrs={"class": INPUT_CLASSES, "step": "0.01", "placeholder": "12.00"}),
            "state_code": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "33"}),
            "effective_from": forms.DateInput(attrs={"class": INPUT_CLASSES, "type": "date"}),
            "effective_to": forms.DateInput(attrs={"class": INPUT_CLASSES, "type": "date"}),
            "is_active": forms.CheckboxInput(attrs={"class": CHECKBOX_CLASSES}),
        }
