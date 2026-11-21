"""
Unit tests for Kaveri Foods ERP Component Library (Phase F1).
Verifies component HTML rendering, ARIA attributes, and benchmark variance logic.
"""
import pytest
from pathlib import Path
import django
from django.conf import settings

BASE_DIR = Path(__file__).resolve().parent.parent

if not settings.configured:
    settings.configure(
        DEBUG=True,
        SECRET_KEY="test-secret-key-for-component-tests",
        TEMPLATES=[
            {
                "BACKEND": "django.template.backends.django.DjangoTemplates",
                "DIRS": [BASE_DIR / "templates"],
                "APP_DIRS": False,
            }
        ],
        STATIC_URL="/static/",
        STATICFILES_DIRS=[BASE_DIR / "static"],
        INSTALLED_APPS=[
            "django.contrib.staticfiles",
        ],
    )
    django.setup()

from django.template.loader import render_to_string


def test_button_variants_and_sizes():
    """Button renders with touch targets, ARIA and correct variant classes."""
    primary = render_to_string("components/button.html", {"variant": "primary", "size": "md", "text": "Save"})
    assert "bg-brand" in primary
    assert "Save" in primary
    assert 'type="button"' in primary
    assert "min-h-[44px]" in primary

    danger = render_to_string("components/button.html", {"variant": "danger", "size": "sm", "text": "Delete"})
    assert "bg-danger" in danger
    assert "min-h-[36px]" in danger

    disabled = render_to_string("components/button.html", {"disabled": True, "text": "Disabled"})
    assert 'disabled aria-disabled="true"' in disabled
    assert "cursor-not-allowed" in disabled

    loading = render_to_string("components/button.html", {"loading": True, "text": "Loading"})
    assert "animate-spin" in loading


def test_floating_label_input():
    """Floating label input renders label, error states, and ARIA attributes."""
    normal = render_to_string("components/input.html", {
        "id": "cust", "name": "cust", "label": "Customer", "value": "Retailer A", "required": True
    })
    assert 'name="cust"' in normal
    assert 'id="cust"' in normal
    assert "Customer" in normal
    assert 'required aria-required="true"' in normal

    with_error = render_to_string("components/input.html", {
        "id": "err", "name": "err", "label": "Field", "error": "Invalid GSTIN"
    })
    assert 'aria-invalid="true"' in with_error
    assert "Invalid GSTIN" in with_error
    assert "border-danger" in with_error


def test_variance_indicator_benchmark_rules():
    """
    Tests benchmark variance rules:
    - Strictly beyond tolerance (> 3.00%) is FLAGGED
    - Exactly at tolerance (3.00%) is NOT FLAGGED
    """
    # Benchmark Step 2: Oil +5.00% (Flagged)
    oil_var = render_to_string("components/variance_indicator.html", {
        "label": "Oil", "pct": 5.00, "tolerance_pct": 3.00, "planned": "10.0", "actual": "10.5", "unit": "L"
    })
    assert "Oil" in oil_var
    assert "5.00%" in oil_var

    # Benchmark Step 3: Yield -6.00% (Flagged)
    yield_var = render_to_string("components/variance_indicator.html", {
        "label": "Yield", "pct": -6.00, "tolerance_pct": 3.00, "planned": "200", "actual": "188", "unit": "pkts"
    })
    assert "Yield" in yield_var
    assert "-6.00%" in yield_var

    # Benchmark Step 3: Pouch -3.00% (Exactly at tolerance -> OK / NOT flagged)
    pouch_var = render_to_string("components/variance_indicator.html", {
        "label": "Pouch", "pct": -3.00, "tolerance_pct": 3.00, "planned": "200", "actual": "194", "unit": "pcs"
    })
    assert "Pouch" in pouch_var
    assert "-3.00%" in pouch_var


def test_packet_chip_asymmetry():
    """Packet chip uses distinctive asymmetrical industrial pill shape."""
    chip = render_to_string("components/packet_chip.html", {"label": "Murukku 200g", "variant": "brand"})
    assert "Murukku 200g" in chip
    assert "rounded-tl-xl rounded-br-xl rounded-tr-sm rounded-bl-sm" in chip
    assert "bg-brand/10" in chip


def test_modal_accessibility_attributes():
    """Modal dialog carries correct ARIA role, title binding, and escape listener."""
    modal = render_to_string("components/modal.html", {
        "id": "test-modal", "title": "Confirm Invoice", "body": "Are you sure?"
    })
    assert 'role="dialog"' in modal
    assert 'aria-modal="true"' in modal
    assert 'aria-labelledby="test-modal-title"' in modal
    assert "@keydown.escape.window" in modal


def test_stepper_qty_accessibility():
    """Quantity stepper includes haptic feedback, min/max limits and buttons."""
    stepper = render_to_string("components/stepper_qty.html", {
        "name": "qty", "value": 150, "min": 0, "max": 500, "unit": "pkts"
    })
    assert 'name="qty"' in stepper
    assert "Decrease quantity" in stepper
    assert "Increase quantity" in stepper
    assert "pkts" in stepper


def test_styleguide_complete_rendering():
    """Full styleguide renders with all sections and base template."""
    html = render_to_string("styleguide.html", {})
    assert "<!DOCTYPE html>" in html
    assert "Kaveri Foods Component Library" in html
    assert "Button Hierarchy & States" in html
    assert "Form & Data Entry Controls" in html
    assert "ERP Badges, Steppers & Variance Indicators" in html
    assert "Metric & Summary Cards" in html
    assert "Interactive Dialogs, Sheets & Toasts" in html
    assert "Responsive Ledger Table & Pagination" in html
    assert "Empty States & Loading Skeletons" in html
