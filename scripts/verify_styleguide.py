"""
Verification script for Phase F1 - Component Library & Styleguide.
Renders templates/styleguide.html using Django 5.2 template engine,
verifying that all includes, tags, and components compile without syntax errors.
"""
import os
import sys
from pathlib import Path

# Setup minimal Django environment for template testing
import django
from django.conf import settings

BASE_DIR = Path(__file__).resolve().parent.parent

if not settings.configured:
    settings.configure(
        DEBUG=True,
        SECRET_KEY="test-secret-key-for-styleguide-verification",
        TEMPLATES=[
            {
                "BACKEND": "django.template.backends.django.DjangoTemplates",
                "DIRS": [BASE_DIR / "templates"],
                "APP_DIRS": False,
                "OPTIONS": {
                    "context_processors": [
                        "django.template.context_processors.debug",
                        "django.template.context_processors.request",
                    ],
                },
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

def test_styleguide_rendering():
    print("Testing Django 5.2 setup and full styleguide template rendering...")
    context = {
        "title": "Styleguide - Kaveri Foods ERP",
    }
    
    html = render_to_string("styleguide.html", context)
    
    # Assertions for all 8 visual sections and components
    assert "<!DOCTYPE html>" in html, "Missing HTML5 doctype"
    assert "Kaveri Foods Component Library" in html, "Missing header title"
    assert "Button Hierarchy & Icon Buttons" in html, "Missing Button component section"
    assert "Form, Combobox & Date Range" in html, "Missing Form controls section"
    assert "Recipe Variance (3.00% Tolerance)" in html, "Missing Variance section"
    assert "Oil Consumption (Step 2)" in html, "Missing Benchmark Step 2"
    assert "Yield Output (Step 3)" in html, "Missing Benchmark Step 3"
    assert "Carton Packing (10 Consumed)" in html, "Missing 10-carton benchmark rule"
    assert "Order Workflow Timeline & Alert Banners" in html, "Missing Timeline component section"
    assert "Stock Shortage Notice" in html, "Missing Alert banner"
    assert "Metric & Summary Cards" in html, "Missing KPI section"
    assert "Dialogs, Side Drawers, Popovers & Accordions" in html, "Missing Interactive section"
    assert "Responsive Ledger Table, Data Rows & Pagination" in html, "Missing Ledger table"
    assert "Pictures, Loading Skeletons & Empty States" in html, "Missing Media & feedback section"
    assert "Kaveri Assistant" in html, "Missing Assistant panel"
    assert "command-palette-modal" in html, "Missing Command palette"
    
    print("All styleguide template assertions PASSED!")
    print(f"Generated HTML size: {len(html)} bytes")
    
    # Save a rendered static preview for direct browser inspection
    preview_path = BASE_DIR / "static" / "styleguide_preview.html"
    with open(preview_path, "w", encoding="utf-8") as f:
        static_html = html.replace('href="/static/', 'href="../static/').replace('src="/static/', 'src="../static/')
        f.write(static_html)
    print(f"Saved local browser preview to: {preview_path}")

if __name__ == "__main__":
    test_styleguide_rendering()
