"""
Playwright Visual QA and Verification Suite for Kaveri Foods ERP F3.2 Batch 2.
Audits all 8 Batch 2 modules:
1. Product Catalog (/masters/products/, /masters/products/1/)
2. Product Categories & UOM (/masters/categories/, /masters/uom/)
3. Customer Management (/masters/customers/, /masters/customers/0/)
4. Supplier Management (/masters/suppliers/, /masters/suppliers/0/)
5. Warehouse Management (/inventory/warehouses/, /inventory/locations/)
6. Stock Balance & Valuation Masking (/inventory/overview/ - Owner vs Salesman)
7. Stock Movement Ledger (/inventory/ledger/, /inventory/movements/, /inventory/adjustments/)
8. Batch Tracking (/inventory/batches/)
9. Multi-viewport testing (1920x1080, 1440x900, 1366x768, 768x1024, 430x932, 390x844, 375x812)
10. Dark mode rendering & Console error audit
"""

import sys
import time
import urllib.request
from playwright.sync_api import sync_playwright

APP_DATA_ARTIFACT_DIR = r"C:\Users\aksha\OneDrive\Documents\nit"
APP_BRAIN_ARTIFACT_DIR = r"C:\Users\aksha\.gemini\antigravity\brain\4d5302b6-48c5-45ed-bf9e-1bbaf753d721"
BASE_URL = "http://localhost:8000"

SESSION_KEYS = {
    "owner": "w787nb53fnebb6ymj5xfbdhrhk03seq5",
    "salesman_a": "7spyh0v1tpqe7onxsnw7vzs7g38ekk3a",
    "production": "9d6io94qdgwu3wng2ghdpou3shdhgftl",
    "accountant": "kjrd1ejvt8z9tbu88ay2qg1o2ha15450",
    "admin_user": "6vzeay1b50jojx8ya09n8l9x7glnqtd7",
}

VIEWPORTS = [
    {"name": "desktop_1920x1080", "width": 1920, "height": 1080, "is_mobile": False},
    {"name": "desktop_1440x900", "width": 1440, "height": 900, "is_mobile": False},
    {"name": "laptop_1366x768", "width": 1366, "height": 768, "is_mobile": False},
    {"name": "tablet_768x1024", "width": 768, "height": 1024, "is_mobile": True},
    {"name": "mobile_430x932", "width": 430, "height": 932, "is_mobile": True},
    {"name": "mobile_390x844", "width": 390, "height": 844, "is_mobile": True},
    {"name": "mobile_375x812", "width": 375, "height": 812, "is_mobile": True},
]

def wait_for_server(url=f"{BASE_URL}/healthz/", max_retries=15):
    for i in range(max_retries):
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    print("Server is healthy.")
                    return True
        except Exception:
            time.sleep(1)
    print("Warning: server healthcheck timed out, proceeding anyway.")
    return False

def save_screenshot(page, filename):
    for base_dir in [APP_DATA_ARTIFACT_DIR, APP_BRAIN_ARTIFACT_DIR]:
        path = f"{base_dir}\\{filename}"
        try:
            page.screenshot(path=path, full_page=True)
            print(f"Captured: {path}")
        except Exception as e:
            print(f"Error saving to {path}: {e}")

def create_auth_context(browser, role_username, viewport=None, is_mobile=False):
    vp = viewport or {"width": 1440, "height": 900}
    context = browser.new_context(viewport=vp, is_mobile=is_mobile)
    context.add_cookies([{
        "name": "sessionid",
        "value": SESSION_KEYS[role_username],
        "domain": "localhost",
        "path": "/",
        "httpOnly": True,
        "sameSite": "Lax",
    }])
    return context

def run_f3_2_batch2_qa():
    wait_for_server()
    console_errors = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = create_auth_context(browser, "owner")
        page = ctx.new_page()
        page.on("console", lambda msg: console_errors.append(f"[{msg.type}] {msg.text}") if msg.type == "error" else None)

        print("\n=== Phase 1: Module A - Product Catalog ===")
        page.goto(f"{BASE_URL}/masters/products/", wait_until="load")
        page.wait_for_timeout(500)
        page.wait_for_selector("table", timeout=10000)
        save_screenshot(page, "f3_2_batch2_products_list_1440x900.png")

        # View Product Detail
        page.goto(f"{BASE_URL}/masters/products/1/", wait_until="load")
        page.wait_for_timeout(500)
        page.wait_for_selector("#product-detail-name", timeout=10000)
        save_screenshot(page, "f3_2_batch2_product_detail_1440x900.png")

        print("\n=== Phase 2: Module B - Categories & UOM ===")
        page.goto(f"{BASE_URL}/masters/categories/", wait_until="load")
        page.wait_for_timeout(500)
        page.wait_for_selector("table", timeout=10000)
        save_screenshot(page, "f3_2_batch2_categories_list_1440x900.png")

        page.goto(f"{BASE_URL}/masters/uom/", wait_until="load")
        page.wait_for_timeout(500)
        page.wait_for_selector("table", timeout=10000)
        save_screenshot(page, "f3_2_batch2_uom_list_1440x900.png")

        print("\n=== Phase 3: Module C - Customer Management ===")
        page.goto(f"{BASE_URL}/masters/customers/", wait_until="load")
        page.wait_for_timeout(500)
        save_screenshot(page, "f3_2_batch2_customers_empty_1440x900.png")

        page.goto(f"{BASE_URL}/masters/customers/0/", wait_until="load")
        page.wait_for_timeout(500)
        save_screenshot(page, "f3_2_batch2_customer_detail_preview_1440x900.png")

        print("\n=== Phase 4: Module D - Supplier Management ===")
        page.goto(f"{BASE_URL}/masters/suppliers/", wait_until="load")
        page.wait_for_timeout(500)
        save_screenshot(page, "f3_2_batch2_suppliers_empty_1440x900.png")

        page.goto(f"{BASE_URL}/masters/suppliers/0/", wait_until="load")
        page.wait_for_timeout(500)
        save_screenshot(page, "f3_2_batch2_supplier_detail_preview_1440x900.png")

        print("\n=== Phase 5: Module E - Warehouse & Storage Locations ===")
        page.goto(f"{BASE_URL}/inventory/warehouses/", wait_until="load")
        page.wait_for_timeout(500)
        save_screenshot(page, "f3_2_batch2_warehouses_list_1440x900.png")

        page.goto(f"{BASE_URL}/inventory/locations/", wait_until="load")
        page.wait_for_timeout(500)
        save_screenshot(page, "f3_2_batch2_locations_list_1440x900.png")

        print("\n=== Phase 6: Module F - Stock Balance Overview & Valuation Masking ===")
        page.goto(f"{BASE_URL}/inventory/overview/", wait_until="load")
        page.wait_for_timeout(500)
        page.wait_for_selector("#kpi-active-skus", timeout=10000)
        save_screenshot(page, "f3_2_batch2_stock_overview_owner_1440x900.png")

        # Verify Salesman Role Masking
        print("Testing Salesman Valuation Masking on Stock Overview...")
        ctx_sales = create_auth_context(browser, "salesman_a")
        page_sales = ctx_sales.new_page()
        page_sales.goto(f"{BASE_URL}/inventory/overview/", wait_until="load")
        page_sales.wait_for_timeout(500)
        # Verify Valuation columns are hidden for salesman
        has_rate_col = page_sales.locator("th:has-text('Unit Rate')").count() > 0
        has_val_col = page_sales.locator("th:has-text('Total Value')").count() > 0
        assert not has_rate_col, "Security defect: Unit Rate exposed to salesman!"
        assert not has_val_col, "Security defect: Total Value exposed to salesman!"
        print("Valuation columns strictly masked for salesman.")
        save_screenshot(page_sales, "f3_2_batch2_stock_overview_salesman_masked_1440x900.png")
        ctx_sales.close()

        print("\n=== Phase 7: Module G - Stock Movement Ledger ===")
        page.goto(f"{BASE_URL}/inventory/ledger/", wait_until="load")
        page.wait_for_timeout(500)
        page.wait_for_selector("table", timeout=10000)
        save_screenshot(page, "f3_2_batch2_stock_ledger_1440x900.png")

        page.goto(f"{BASE_URL}/inventory/movements/", wait_until="load")
        page.wait_for_timeout(500)
        page.wait_for_selector("table", timeout=10000)
        save_screenshot(page, "f3_2_batch2_stock_movements_1440x900.png")

        page.goto(f"{BASE_URL}/inventory/adjustments/", wait_until="load")
        page.wait_for_timeout(500)
        page.wait_for_selector("table", timeout=10000)
        save_screenshot(page, "f3_2_batch2_stock_adjustments_1440x900.png")

        print("\n=== Phase 8: Module H - Batch & FIFO Expiry Tracking ===")
        page.goto(f"{BASE_URL}/inventory/batches/", wait_until="load")
        page.wait_for_timeout(500)
        page.wait_for_selector("table", timeout=10000)
        save_screenshot(page, "f3_2_batch2_batches_fifo_1440x900.png")

        print("\n=== Phase 9: Multi-Viewport Responsive QA & Overflow Audit ===")
        target_urls = [
            "/masters/products/",
            "/inventory/overview/",
            "/inventory/ledger/",
            "/inventory/batches/",
        ]

        for vp in VIEWPORTS:
            page.set_viewport_size({"width": vp["width"], "height": vp["height"]})
            page.wait_for_timeout(200)

            for u in target_urls:
                page.goto(f"{BASE_URL}{u}", wait_until="load")
                page.wait_for_timeout(300)
                scroll_w = page.evaluate("() => document.documentElement.scrollWidth")
                client_w = page.evaluate("() => document.documentElement.clientWidth")
                diff = scroll_w - client_w
                print(f"[{vp['name']}] URL {u} -> scrollWidth={scroll_w}px, clientWidth={client_w}px (Diff: {diff}px)")
                assert scroll_w <= client_w, f"Horizontal overflow on {vp['name']} at {u}: {scroll_w} > {client_w}"

        # Capture key responsive viewports
        page.set_viewport_size({"width": 768, "height": 1024})
        page.goto(f"{BASE_URL}/inventory/overview/", wait_until="load")
        page.wait_for_timeout(300)
        save_screenshot(page, "f3_2_batch2_stock_overview_tablet_768x1024.png")

        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(f"{BASE_URL}/inventory/overview/", wait_until="load")
        page.wait_for_timeout(300)
        save_screenshot(page, "f3_2_batch2_stock_overview_mobile_390x844.png")

        page.goto(f"{BASE_URL}/masters/products/", wait_until="load")
        page.wait_for_timeout(300)
        save_screenshot(page, "f3_2_batch2_products_mobile_390x844.png")

        print("\n=== Phase 10: Dark Mode Rendering Verification ===")
        page.set_viewport_size({"width": 1440, "height": 900})
        page.goto(f"{BASE_URL}/inventory/overview/", wait_until="load")
        page.wait_for_timeout(300)
        # Toggle theme to dark
        page.evaluate("() => document.documentElement.classList.add('dark')")
        page.wait_for_timeout(300)
        is_dark = page.evaluate("() => document.documentElement.classList.contains('dark')")
        print(f"Dark mode active: {is_dark}")
        save_screenshot(page, "f3_2_batch2_stock_overview_dark_1440x900.png")

        page.goto(f"{BASE_URL}/masters/products/", wait_until="load")
        page.wait_for_timeout(300)
        page.evaluate("() => document.documentElement.classList.add('dark')")
        page.wait_for_timeout(300)
        save_screenshot(page, "f3_2_batch2_products_dark_1440x900.png")

        ctx.close()
        browser.close()

    print("\n=== Playwright Batch 2 QA Complete ===")
    print(f"Console errors detected: {len(console_errors)}")
    for err in console_errors:
        print(f"  {err}")

if __name__ == "__main__":
    run_f3_2_batch2_qa()
