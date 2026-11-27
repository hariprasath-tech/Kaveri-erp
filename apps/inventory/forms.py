"""
Django Forms for Kaveri Foods ERP Inventory Management.
Provides form controls and validation for Warehouses, Locations, Opening Stock,
Movements (Receipts, Issues, Transfers), and Adjustments.
Strictly zero-float Decimal validation.
"""

from decimal import Decimal
from typing import ClassVar

from django import forms
from django.core.exceptions import ValidationError

from apps.inventory.models import (
    Batch,
    OpeningStockEntry,
    StorageLocation,
    StockMovement,
    StockMovementItem,
    Warehouse,
)
from apps.masters.models import Product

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


class WarehouseForm(forms.ModelForm):
    class Meta:
        model = Warehouse
        fields = ("code", "name", "plant_name", "address", "is_active")
        widgets: ClassVar[dict] = {
            "code": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. WH-MAIN, WH-RAW"}),
            "name": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. Central Raw Materials Warehouse"}),
            "plant_name": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. Plant 1 - Main Facility"}),
            "address": forms.Textarea(attrs={"class": INPUT_CLASSES, "rows": 3, "placeholder": "Physical facility address..."}),
            "is_active": forms.CheckboxInput(attrs={"class": CHECKBOX_CLASSES}),
        }

    def clean_code(self):
        code = self.cleaned_data.get("code", "").strip().upper()
        if not code:
            raise ValidationError("Warehouse code cannot be empty.")
        return code


class StorageLocationForm(forms.ModelForm):
    class Meta:
        model = StorageLocation
        fields = ("warehouse", "code", "name", "sub_location", "is_active")
        widgets: ClassVar[dict] = {
            "warehouse": forms.Select(attrs={"class": SELECT_CLASSES}),
            "code": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. AISLE-A1, RACK-02"}),
            "name": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. Raw Ingredients Cold Rack"}),
            "sub_location": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. Shelf B, Pallet 04"}),
            "is_active": forms.CheckboxInput(attrs={"class": CHECKBOX_CLASSES}),
        }

    def clean_code(self):
        code = self.cleaned_data.get("code", "").strip().upper()
        if not code:
            raise ValidationError("Location code cannot be empty.")
        return code


class OpeningStockForm(forms.ModelForm):
    class Meta:
        model = OpeningStockEntry
        fields = (
            "entry_date",
            "warehouse",
            "location",
            "product",
            "batch_number",
            "manufacturing_date",
            "expiry_date",
            "quantity",
            "unit_cost",
            "reference_number",
            "notes",
        )
        widgets: ClassVar[dict] = {
            "entry_date": forms.DateInput(attrs={"class": INPUT_CLASSES, "type": "date"}),
            "warehouse": forms.Select(attrs={"class": SELECT_CLASSES}),
            "location": forms.Select(attrs={"class": SELECT_CLASSES}),
            "product": forms.Select(attrs={"class": SELECT_CLASSES}),
            "batch_number": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. BATCH-2026-001"}),
            "manufacturing_date": forms.DateInput(attrs={"class": INPUT_CLASSES, "type": "date"}),
            "expiry_date": forms.DateInput(attrs={"class": INPUT_CLASSES, "type": "date"}),
            "quantity": forms.NumberInput(attrs={"class": INPUT_CLASSES, "step": "0.0001", "placeholder": "0.0000"}),
            "unit_cost": forms.NumberInput(attrs={"class": INPUT_CLASSES, "step": "0.0001", "placeholder": "0.0000"}),
            "reference_number": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. OP-BAL-2026"}),
            "notes": forms.Textarea(attrs={"class": INPUT_CLASSES, "rows": 2, "placeholder": "Notes or audit references..."}),
        }

    def clean_quantity(self):
        qty = self.cleaned_data.get("quantity")
        if qty is None or qty <= Decimal("0.0000"):
            raise ValidationError("Quantity must be strictly positive.")
        return qty

    def clean_unit_cost(self):
        cost = self.cleaned_data.get("unit_cost")
        if cost is None or cost < Decimal("0.0000"):
            raise ValidationError("Unit cost cannot be negative.")
        return cost

    def clean(self):
        cleaned_data = super().clean()
        mfg = cleaned_data.get("manufacturing_date")
        exp = cleaned_data.get("expiry_date")
        if mfg and exp and exp < mfg:
            raise ValidationError({"expiry_date": "Expiry date cannot be earlier than manufacturing date."})
        return cleaned_data


class StockMovementForm(forms.ModelForm):
    class Meta:
        model = StockMovement
        fields = (
            "movement_type",
            "source_warehouse",
            "source_location",
            "dest_warehouse",
            "dest_location",
            "movement_date",
            "reference_document",
            "reason",
            "notes",
        )
        widgets: ClassVar[dict] = {
            "movement_type": forms.Select(attrs={"class": SELECT_CLASSES}),
            "source_warehouse": forms.Select(attrs={"class": SELECT_CLASSES}),
            "source_location": forms.Select(attrs={"class": SELECT_CLASSES}),
            "dest_warehouse": forms.Select(attrs={"class": SELECT_CLASSES}),
            "dest_location": forms.Select(attrs={"class": SELECT_CLASSES}),
            "movement_date": forms.DateInput(attrs={"class": INPUT_CLASSES, "type": "date"}),
            "reference_document": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. PO-8821, WO-104"}),
            "reason": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "Operational reason..."}),
            "notes": forms.Textarea(attrs={"class": INPUT_CLASSES, "rows": 2, "placeholder": "Additional remarks..."}),
        }


class StockMovementItemForm(forms.ModelForm):
    batch_number = forms.CharField(
        max_length=64,
        required=False,
        widget=forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "Batch #"}),
    )
    manufacturing_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"class": INPUT_CLASSES, "type": "date"}),
    )
    expiry_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"class": INPUT_CLASSES, "type": "date"}),
    )

    class Meta:
        model = StockMovementItem
        fields = ("product", "quantity", "unit_cost", "notes")
        widgets: ClassVar[dict] = {
            "product": forms.Select(attrs={"class": SELECT_CLASSES}),
            "quantity": forms.NumberInput(attrs={"class": INPUT_CLASSES, "step": "0.0001", "placeholder": "0.0000"}),
            "unit_cost": forms.NumberInput(attrs={"class": INPUT_CLASSES, "step": "0.0001", "placeholder": "0.0000"}),
            "notes": forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "Item notes"}),
        }

    def clean_quantity(self):
        qty = self.cleaned_data.get("quantity")
        if qty is None or qty <= Decimal("0.0000"):
            raise ValidationError("Quantity must be strictly positive.")
        return qty


class StockAdjustmentForm(forms.Form):
    ADJUSTMENT_TYPES: ClassVar[tuple] = (
        ("ADJUSTMENT_IN", "Stock Addition (+)"),
        ("ADJUSTMENT_OUT", "Stock Deduction (-)"),
    )

    warehouse = forms.ModelChoiceField(
        queryset=Warehouse.objects.filter(is_active=True),
        widget=forms.Select(attrs={"class": SELECT_CLASSES}),
    )
    location = forms.ModelChoiceField(
        queryset=StorageLocation.objects.filter(is_active=True),
        required=False,
        widget=forms.Select(attrs={"class": SELECT_CLASSES}),
    )
    product = forms.ModelChoiceField(
        queryset=Product.objects.filter(is_active=True),
        widget=forms.Select(attrs={"class": SELECT_CLASSES}),
    )
    batch_number = forms.CharField(
        max_length=64,
        required=False,
        widget=forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "e.g. BATCH-2026-001"}),
    )
    manufacturing_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"class": INPUT_CLASSES, "type": "date"}),
    )
    expiry_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"class": INPUT_CLASSES, "type": "date"}),
    )
    adjustment_type = forms.ChoiceField(
        choices=ADJUSTMENT_TYPES,
        widget=forms.Select(attrs={"class": SELECT_CLASSES}),
    )
    quantity = forms.DecimalField(
        max_digits=18,
        decimal_places=4,
        widget=forms.NumberInput(attrs={"class": INPUT_CLASSES, "step": "0.0001", "placeholder": "Quantity"}),
    )
    unit_cost = forms.DecimalField(
        max_digits=18,
        decimal_places=8,
        required=False,
        initial=Decimal("0.0000"),
        widget=forms.NumberInput(attrs={"class": INPUT_CLASSES, "step": "0.0001", "placeholder": "Unit Cost (optional for deductions)"}),
    )
    reason = forms.CharField(
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "Mandatory audit explanation (e.g. Cycle Count variance)"}),
    )
    reference_document = forms.CharField(
        max_length=128,
        required=False,
        widget=forms.TextInput(attrs={"class": INPUT_CLASSES, "placeholder": "Audit slip / Count sheet reference"}),
    )
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"class": INPUT_CLASSES, "rows": 2, "placeholder": "Additional comments..."}),
    )

    def clean_quantity(self):
        qty = self.cleaned_data.get("quantity")
        if qty is None or qty <= Decimal("0.0000"):
            raise ValidationError("Quantity must be strictly positive.")
        return qty

    def clean_unit_cost(self):
        cost = self.cleaned_data.get("unit_cost")
        if cost is not None and cost < Decimal("0.0000"):
            raise ValidationError("Unit cost cannot be negative.")
        return cost or Decimal("0.00000000")
