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
    print("Testing Django 5.2 setup and styleguide template rendering...")
    context = {
        "title": "Styleguide - Kaveri Foods ERP",
    }
    
    html = render_to_string("styleguide.html", context)
    
    # Assertions
    assert "<!DOCTYPE html>" in html, "Missing HTML5 doctype"
    assert "Kaveri Foods Component Library" in html, "Missing header title"
    assert "Button Hierarchy & States" in html, "Missing Button component section"
    assert "Form & Data Entry Controls" in html, "Missing Form controls section"
    assert "Recipe Variance (3.00% Tolerance)" in html, "Missing Variance section"
    assert "Oil Consumption (Step 2)" in html, "Missing Benchmark Step 2"
    assert "Yield Output (Step 3)" in html, "Missing Benchmark Step 3"
    assert "Murukku 200g Order Quantity" in html, "Missing Stepper component"
    assert "Confirm Goods Dispatch?" in html, "Missing Modal dialog"
    assert "Select Customer" in html, "Missing Bottom sheet"
    assert "Invoice Generated" in html, "Missing Toast notifications"
    assert "RAW-FLOUR-01" in html, "Missing Ledger table"
    assert "No Outstanding Payments" in html, "Missing Empty state"
    assert "Loading content..." in html, "Missing Skeleton loader"
    
    print("All styleguide template assertions PASSED!")
    print(f"Generated HTML size: {len(html)} bytes")
    
    # Save a rendered static preview for direct browser inspection
    preview_path = BASE_DIR / "static" / "styleguide_preview.html"
    with open(preview_path, "w", encoding="utf-8") as f:
        # Replace static tag with relative paths for local viewing
        static_html = html.replace('href="/static/', 'href="../static/').replace('src="/static/', 'src="../static/')
        f.write(static_html)
    print(f"Saved local browser preview to: {preview_path}")

if __name__ == "__main__":
    test_styleguide_rendering()
