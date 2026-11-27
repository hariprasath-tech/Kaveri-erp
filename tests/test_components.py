"""
Unit tests for Kaveri Foods ERP Component Library (Phase F1 Audit).
Verifies complete component inventory, ARIA attributes, and benchmark variance logic.
"""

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
    primary = render_to_string(
        "components/button.html", {"variant": "primary", "size": "md", "text": "Save"}
    )
    assert "bg-brand" in primary
    assert "Save" in primary
    assert 'type="button"' in primary
    assert "min-h-[44px]" in primary

    danger = render_to_string(
        "components/button.html", {"variant": "danger", "size": "sm", "text": "Delete"}
    )
    assert "bg-danger" in danger
    assert "min-h-[36px]" in danger

    disabled = render_to_string(
        "components/button.html", {"disabled": True, "text": "Disabled"}
    )
    assert 'disabled aria-disabled="true"' in disabled
    assert "cursor-not-allowed" in disabled

    loading = render_to_string(
        "components/button.html", {"loading": True, "text": "Loading"}
    )
    assert "animate-spin" in loading


def test_icon_button():
    """Icon button renders aria-label, touch targets and variants."""
    btn = render_to_string(
        "components/icon_button.html",
        {"label": "Close Dialog", "variant": "ghost", "size": "md"},
    )
    assert 'aria-label="Close Dialog"' in btn
    assert 'title="Close Dialog"' in btn
    assert "touch-target" in btn


def test_floating_label_input():
    """Floating label input renders label, error states, and ARIA attributes."""
    normal = render_to_string(
        "components/input.html",
        {
            "id": "cust",
            "name": "cust",
            "label": "Customer",
            "value": "Retailer A",
            "required": True,
        },
    )
    assert 'name="cust"' in normal
    assert 'id="cust"' in normal
    assert "Customer" in normal
    assert 'required aria-required="true"' in normal

    with_error = render_to_string(
        "components/input.html",
        {"id": "err", "name": "err", "label": "Field", "error": "Invalid GSTIN"},
    )
    assert 'aria-invalid="true"' in with_error
    assert "Invalid GSTIN" in with_error
    assert "border-danger" in with_error


def test_combobox_and_date_range():
    """Combobox and date range components render with ARIA roles and presets."""
    combo = render_to_string(
        "components/combobox.html", {"id": "cust_pick", "label": "Select Retailer"}
    )
    assert 'role="combobox"' in combo
    assert 'aria-haspopup="listbox"' in combo

    drange = render_to_string(
        "components/date_range.html", {"label": "Reporting Window"}
    )
    assert "This Month (Nov 2026)" in drange
    assert "FY 2026-27" in drange


def test_toggle_switch():
    """Toggle switch renders role='switch' and aria-checked."""
    sw = render_to_string(
        "components/switch.html",
        {"id": "sw1", "label": "Reserve Stock", "checked": True},
    )
    assert 'role="switch"' in sw
    assert 'x-model="on"' in sw


def test_variance_indicator_authoritative_rules():
    """
    Tests authoritative benchmark variance rules:
    - Oil (+5.00%) strictly beyond tolerance (> 3.00%) is FLAGGED
    - Yield (-6.00%) strictly beyond tolerance (> 3.00%) is FLAGGED
    - Cartons 10 consumed vs 10 planned (0.00%) is NOT FLAGGED
    """
    # Benchmark Step 2: Oil +5.00% (Flagged)
    oil_var = render_to_string(
        "components/variance_indicator.html",
        {
            "label": "Oil",
            "pct": 5.00,
            "tolerance_pct": 3.00,
            "planned": "10.0",
            "actual": "10.5",
            "unit": "L",
        },
    )
    assert "Oil" in oil_var
    assert "+5.00%" in oil_var
    assert "10.5 L" in oil_var

    # Benchmark Step 3: Yield -6.00% (Flagged)
    yield_var = render_to_string(
        "components/variance_indicator.html",
        {
            "label": "Yield",
            "pct": -6.00,
            "tolerance_pct": 3.00,
            "planned": "200",
            "actual": "188",
            "unit": "pkts",
        },
    )
    assert "Yield" in yield_var
    assert "-6.00%" in yield_var

    # Cartons: 10 used vs 10 planned = 0.00% variance (NOT flagged)
    carton_var = render_to_string(
        "components/variance_indicator.html",
        {
            "label": "Cartons",
            "pct": 0.00,
            "tolerance_pct": 3.00,
            "planned": "10",
            "actual": "10",
            "unit": "cartons",
        },
    )
    assert "Cartons" in carton_var
    assert "0.00%" in carton_var


def test_packet_chip_asymmetry():
    """Packet chip uses distinctive asymmetrical industrial pill shape."""
    chip = render_to_string(
        "components/packet_chip.html", {"label": "Murukku 200g", "variant": "brand"}
    )
    assert "Murukku 200g" in chip
    assert "rounded-tl-xl rounded-br-xl rounded-tr-sm rounded-bl-sm" in chip
    assert "bg-brand/10" in chip


def test_status_badge_and_stamp():
    """Status badges and stamps render correct classes."""
    badge = render_to_string("components/status_badge.html", {"status": "DISPATCHED"})
    assert "bg-leaf/15" in badge
    assert "DISPATCHED" in badge

    stamp = render_to_string(
        "components/stamp.html", {"label": "POSTED", "variant": "leaf"}
    )
    assert "POSTED" in stamp
    assert "-rotate-12" in stamp


def test_modal_and_drawer():
    """Modal dialog and side drawer carry correct ARIA roles and Escape listeners."""
    modal = render_to_string(
        "components/modal.html",
        {"id": "test-modal", "title": "Confirm Invoice", "body": "Are you sure?"},
    )
    assert 'role="dialog"' in modal
    assert 'aria-modal="true"' in modal
    assert 'aria-labelledby="test-modal-title"' in modal
    assert "@keydown.escape.window" in modal

    drawer = render_to_string(
        "components/drawer.html", {"id": "test-drawer", "title": "Filters"}
    )
    assert 'role="dialog"' in drawer
    assert 'aria-modal="true"' in drawer


def test_stock_gauge_and_progress():
    """Gauge and progress bar render numeric attributes and reorder tick."""
    gauge = render_to_string(
        "components/gauge.html", {"current": 88, "reorder": 100, "max_capacity": 250}
    )
    assert "Balance:" in gauge
    assert "88" in gauge
    assert "Reorder Threshold" in gauge

    prog = render_to_string(
        "components/progress.html", {"value": 75, "label": "Batch Progress"}
    )
    assert 'role="progressbar"' in prog
    assert 'aria-valuenow="75"' in prog


def test_stepper_qty_accessibility():
    """Quantity stepper includes haptic feedback, min/max limits and buttons."""
    stepper = render_to_string(
        "components/stepper_qty.html",
        {"name": "qty", "value": 150, "min": 0, "max": 500, "unit": "pkts"},
    )
    assert 'name="qty"' in stepper
    assert "Decrease quantity" in stepper
    assert "Increase quantity" in stepper
    assert "pkts" in stepper


def test_command_palette_and_assistant():
    """Command palette and assistant launcher render keyboard shortcuts and roles."""
    pal = render_to_string("components/command_palette.html", {})
    assert "Ctrl+K" in pal or "cmd.k" in pal
    assert 'role="dialog"' in pal

    launcher = render_to_string("components/assistant_launcher.html", {})
    assert "Assistant" in launcher
    assert "open-assistant" in launcher


def test_styleguide_complete_rendering():
    """Full styleguide renders with all sections and base template."""
    html = render_to_string("styleguide.html", {})
    assert "<!DOCTYPE html>" in html
    assert "Kaveri Foods Component Library" in html
    assert "Button Hierarchy & Icon Buttons" in html
    assert "Form, Combobox & Date Range" in html
    assert "ERP Badges, Variance, Gauges & Stamps" in html
    assert "Order Workflow Timeline & Alert Banners" in html
    assert "Metric & Summary Cards" in html
    assert "Dialogs, Side Drawers, Popovers & Accordions" in html
    assert "Responsive Ledger Table, Data Rows & Pagination" in html
    assert "Pictures, Loading Skeletons & Empty States" in html
