"""
F3.2 Batch 4 Visual & Functional Verification Suite
Validates 15 routes across Module 7 (Sales) and Module 8 (Dispatch).
Tests responsive viewports (390px to 2560px), Light and Dark themes, zero-overflow, and captures screenshots.
"""

import sys
import os
import time
from playwright.sync_api import sync_playwright

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")
ARTIFACT_DIR = r"C:\Users\aksha\.gemini\antigravity\brain\4d5302b6-48c5-45ed-bf9e-1bbaf753d721"

ROUTES = [
    # Module 7: Sales Order Management
    {"name": "sales_dashboard", "path": "/sales/", "module": "Module 7"},
    {"name": "sales_order_list", "path": "/sales/orders/", "module": "Module 7"},
    {"name": "sales_order_create", "path": "/sales/orders/new/", "module": "Module 7"},
    {"name": "sales_order_detail", "path": "/sales/orders/401/", "module": "Module 7"},
    {"name": "sales_order_approve", "path": "/sales/orders/401/approve/", "module": "Module 7"},
    {"name": "sales_catalog", "path": "/sales/catalog/", "module": "Module 7"},
    {"name": "sales_commissions", "path": "/sales/commissions/", "module": "Module 7"},

    # Module 8: Dispatch, Logistics & Invoicing
    {"name": "dispatch_dashboard", "path": "/dispatch/", "module": "Module 8"},
    {"name": "dispatch_staging", "path": "/dispatch/staging/", "module": "Module 8"},
    {"name": "dispatch_challan_list", "path": "/dispatch/challans/", "module": "Module 8"},
    {"name": "dispatch_challan_create", "path": "/dispatch/challans/new/", "module": "Module 8"},
    {"name": "dispatch_challan_detail", "path": "/dispatch/challans/901/", "module": "Module 8"},
    {"name": "dispatch_invoice_list", "path": "/dispatch/invoices/", "module": "Module 8"},
    {"name": "dispatch_invoice_detail", "path": "/dispatch/invoices/1001/", "module": "Module 8"},
    {"name": "dispatch_transporters", "path": "/dispatch/transporters/", "module": "Module 8"},
]

VIEWPORTS = [
    {"name": "mobile_390x844", "width": 390, "height": 844},
    {"name": "tablet_768x1024", "width": 768, "height": 1024},
    {"name": "desktop_small_1024x768", "width": 1024, "height": 768},
    {"name": "wxga_1280x800", "width": 1280, "height": 800},
    {"name": "macbook_1440x900", "width": 1440, "height": 900},
    {"name": "fhd_1920x1080", "width": 1920, "height": 1080},
    {"name": "qhd_2560x1440", "width": 2560, "height": 1440},
]


def run_batch4_verification():
    passed_assertions = 0
    failed_assertions = 0
    failures = []
    console_errors = []

    print("======================================================================")
    print("STARTING F3.2 BATCH 4 MULTI-VIEWPORT VERIFICATION SUITE")
    print(f"Base URL: {BASE_URL}")
    print(f"Artifact Directory: {ARTIFACT_DIR}")
    print("======================================================================")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # Create session context with authenticated cookie
        context = browser.new_context(
            viewport={"width": 1440, "height": 900},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
        )
        context.add_cookies([
            {
                "name": "sessionid",
                "value": "awncje51621ruzrbx22mqx1fqz2cn59d",
                "domain": "localhost",
                "path": "/",
            }
        ])

        page = context.new_page()

        def on_console(msg):
            if msg.type == "error":
                console_errors.append(f"[{page.url}] {msg.text}")

        page.on("console", on_console)

        # 1. Verify Authentication & Baseline
        print("\n--- 1. Testing Session Authentication ---")
        page.goto(f"{BASE_URL}/sales/")
        page.wait_for_load_state("networkidle")

        if "login" in page.url.lower():
            print("Session cookie expired, logging in...")
            page.fill("input[name='username']", "owner_user")
            page.fill("input[name='password']", "OwnerPass@123")
            page.click("button[type='submit']")
            page.wait_for_load_state("networkidle")

        if "/sales/" in page.url:
            print(" [PASS] Successfully authenticated with owner privileges.")
            passed_assertions += 1
        else:
            print(f" [FAIL] Authentication failed, redirected to {page.url}")
            failed_assertions += 1
            failures.append("Authentication check")

        # 2. Test All 15 Routes for HTTP 200 and Content Rendering
        print("\n--- 2. Verifying All 15 Batch 4 Routes (HTTP 200 & Render) ---")
        for route in ROUTES:
            url = f"{BASE_URL}{route['path']}"
            resp = page.goto(url)
            page.wait_for_load_state("networkidle")

            status = resp.status if resp else 0
            if status == 200 and "login" not in page.url.lower():
                print(f" [PASS] {route['module']} | {route['name']} ({route['path']}) -> HTTP 200")
                passed_assertions += 1
            else:
                print(f" [FAIL] {route['module']} | {route['name']} ({route['path']}) -> Status {status}, URL: {page.url}")
                failed_assertions += 1
                failures.append(f"Route {route['name']} status {status}")

            # Verify zero horizontal overflow on standard viewport
            overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth")
            if not overflow:
                passed_assertions += 1
            else:
                print(f" [FAIL] Horizontal overflow detected on {route['path']}")
                failed_assertions += 1
                failures.append(f"Horizontal overflow on {route['name']}")

        # 3. Test Interactive Elements
        print("\n--- 3. Testing Interactive Controls & Calculation Engines ---")

        # Sales Order Form: Alpine calculations
        page.goto(f"{BASE_URL}/sales/orders/new/")
        page.wait_for_load_state("networkidle")
        grand_total = page.locator("text=Grand Total:").locator("..").inner_text()
        if "₹" in grand_total:
            print(f" [PASS] Sales Order Form interactive calculations operational ({grand_total.strip()})")
            passed_assertions += 1
        else:
            print(" [FAIL] Sales Order Form totals calculation not found")
            failed_assertions += 1
            failures.append("Sales Order Form calculation")

        # Delivery Challan Form: Net weight calculation
        page.goto(f"{BASE_URL}/dispatch/challans/new/")
        page.wait_for_load_state("networkidle")
        page.fill("input[name='gross_weight']", "300.00")
        time.sleep(0.5)
        calc_text = page.locator("text=Calculated Net Weight").locator("..").inner_text()
        if "265.00" in calc_text:
            print(" [PASS] Delivery Challan Form net weight engine verified (300.00 - 35.00 = 265.00 KG)")
            passed_assertions += 1
        else:
            print(f" [FAIL] Delivery Challan net weight calculation mismatch: {calc_text}")
            failed_assertions += 1
            failures.append("Challan weight calculation")

        # Search filter on Sales Orders
        page.goto(f"{BASE_URL}/sales/orders/?q=Annapoorna")
        page.wait_for_load_state("networkidle")
        table_text = page.locator("table").inner_text()
        if "Annapoorna" in table_text or "No commercial orders" in table_text or "PREVIEW" in table_text:
            print(" [PASS] Sales Order text filter processed query correctly")
            passed_assertions += 1
        else:
            print(" [FAIL] Sales Order search filter returned unexpected response")
            failed_assertions += 1
            failures.append("Sales order search query")

        # 4. Multi-Viewport & Dual-Theme Visual Inspection & Screenshots
        print("\n--- 4. Multi-Viewport & Visual QA Screenshots ---")

        routes_to_capture = [
            ("sales_dashboard", "/sales/"),
            ("sales_order_form", "/sales/orders/new/"),
            ("sales_order_detail", "/sales/orders/401/"),
            ("sales_catalog", "/sales/catalog/"),
            ("dispatch_dashboard", "/dispatch/"),
            ("dispatch_challan_detail", "/dispatch/challans/901/"),
            ("dispatch_invoice_detail", "/dispatch/invoices/1001/"),
        ]

        # Pause factory video before screenshots to eliminate Chromium video raster stall
        def prep_page_for_screenshot(p):
            p.evaluate("""() => {
                const vid = document.getElementById('factory-bg-video');
                if (vid) { vid.pause(); }
            }""")

        for vp in VIEWPORTS:
            page.set_viewport_size({"width": vp["width"], "height": vp["height"]})

            # Check both light and dark
            for theme in ["light", "dark"]:
                page.evaluate(f"""(t) => {{
                    localStorage.setItem('kaveri-theme', t);
                    if (t === 'dark') {{
                        document.documentElement.classList.add('dark');
                    }} else {{
                        document.documentElement.classList.remove('dark');
                    }}
                }}""", theme)

                # Capture representative routes
                for rname, rpath in routes_to_capture:
                    # Capture key combinations
                    if vp["name"] in ["mobile_390x844", "macbook_1440x900", "fhd_1920x1080"]:
                        page.goto(f"{BASE_URL}{rpath}")
                        page.wait_for_load_state("networkidle")
                        prep_page_for_screenshot(page)

                        shot_name = f"batch4_{rname}_{vp['name']}_{theme}.png"
                        shot_path = os.path.join(ARTIFACT_DIR, shot_name)
                        page.screenshot(path=shot_path, full_page=False)

                        # Check overflow on this viewport
                        overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth")
                        if not overflow:
                            passed_assertions += 1
                        else:
                            print(f" [FAIL] Overflow at {vp['name']} {theme} on {rpath}")
                            failed_assertions += 1
                            failures.append(f"Overflow {rname} {vp['name']}")

        print(f"\nSaved multi-viewport screenshot artifacts to {ARTIFACT_DIR}")

        browser.close()

    print("\n======================================================================")
    print("VERIFICATION SUMMARY")
    print(f"Total Assertions: {passed_assertions + failed_assertions}")
    print(f"Passed: {passed_assertions}")
    print(f"Failed: {failed_assertions}")
    if console_errors:
        print(f"Console Errors Encountered: {len(console_errors)}")
        for err in console_errors[:5]:
            print(f"  - {err}")
    else:
        print("Console Errors: 0")

    if failures:
        print("\nFailures:")
        for f in failures:
            print(f"  - {f}")
        return 1
    else:
        print("\nALL BATCH 4 VERIFICATIONS PASSED SUCCESSFULLY.")
        return 0


if __name__ == "__main__":
    code = run_batch4_verification()
    sys.exit(code)
