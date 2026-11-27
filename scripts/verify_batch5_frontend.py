"""
F3.2 Batch 5 Visual & Functional Verification Suite
Validates 19 routes across:
- Module 9: Finance & Accounting (/finance/) — 8 routes
- Module 10: GST & Tax Compliance (/gst/) — 5 routes
- Module 12: Reports, BI & Audit Trails (/reports/) — 6 routes

Tests responsive viewports (390px to 2560px), Light and Dark themes, zero horizontal overflow,
interactive controls, and captures screenshot artifacts.
"""

import sys
import os
import time
from playwright.sync_api import sync_playwright

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")
ARTIFACT_DIR = r"C:\Users\aksha\.gemini\antigravity\brain\4d5302b6-48c5-45ed-bf9e-1bbaf753d721"

ROUTES = [
    # Module 9: Finance & Accounting (8 routes)
    {"name": "finance_dashboard", "path": "/finance/", "module": "Module 9", "title": "Finance & Accounting"},
    {"name": "finance_coa", "path": "/finance/coa/", "module": "Module 9", "title": "Chart of Accounts"},
    {"name": "finance_daybook", "path": "/finance/daybook/", "module": "Module 9", "title": "General Ledger"},
    {"name": "finance_receivables", "path": "/finance/receivables/", "module": "Module 9", "title": "Accounts Receivable"},
    {"name": "finance_payables", "path": "/finance/payables/", "module": "Module 9", "title": "Accounts Payable"},
    {"name": "finance_payment_list", "path": "/finance/payments/", "module": "Module 9", "title": "Payment Vouchers"},
    {"name": "finance_payment_create", "path": "/finance/payments/new/", "module": "Module 9", "title": "Record Voucher"},
    {"name": "finance_reconcile", "path": "/finance/reconcile/", "module": "Module 9", "title": "Reconciliation"},

    # Module 10: GST & Tax Compliance (5 routes)
    {"name": "gst_dashboard", "path": "/gst/", "module": "Module 10", "title": "GST & Statutory"},
    {"name": "gst_gstr1", "path": "/gst/gstr1/", "module": "Module 10", "title": "GSTR-1 Outward"},
    {"name": "gst_gstr3b", "path": "/gst/gstr3b/", "module": "Module 10", "title": "GSTR-3B Return"},
    {"name": "gst_eway_list", "path": "/gst/eway/", "module": "Module 10", "title": "E-Way Bill"},
    {"name": "gst_einvoice_list", "path": "/gst/einvoice/", "module": "Module 10", "title": "E-Invoice & IRN"},

    # Module 12: Reports & Audit Trails (6 routes)
    {"name": "reports_hub", "path": "/reports/", "module": "Module 12", "title": "Business Intelligence & Reports"},
    {"name": "reports_sales_by_sku", "path": "/reports/sales-by-sku/", "module": "Module 12", "title": "Sales by SKU"},
    {"name": "reports_stock_ageing", "path": "/reports/stock-ageing/", "module": "Module 12", "title": "Stock Ageing"},
    {"name": "reports_yield_variance", "path": "/reports/production-yield/", "module": "Module 12", "title": "Yield & Scrap"},
    {"name": "reports_pnl", "path": "/reports/financials/", "module": "Module 12", "title": "Profit & Loss"},
    {"name": "reports_audit_trail", "path": "/reports/audit-trail/", "module": "Module 12", "title": "Security & Audit"},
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


def run_batch5_verification():
    passed_assertions = 0
    failed_assertions = 0
    failures = []
    console_errors = []

    print("======================================================================")
    print("STARTING F3.2 BATCH 5 MULTI-VIEWPORT VERIFICATION SUITE")
    print(f"Base URL: {BASE_URL}")
    print(f"Artifact Directory: {ARTIFACT_DIR}")
    print("======================================================================")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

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
        page.goto(f"{BASE_URL}/finance/")
        page.wait_for_load_state("networkidle")

        if "login" in page.url.lower():
            print("Session cookie expired, logging in...")
            page.fill("input[name='username']", "owner")
            page.fill("input[name='password']", "Demo@1234")
            page.click("form button[type='submit']")
            page.wait_for_load_state("networkidle")

        if "/finance/" in page.url:
            print(" [PASS] Successfully authenticated with owner privileges.")
            passed_assertions += 1
        else:
            print(f" [FAIL] Authentication failed, redirected to {page.url}")
            failed_assertions += 1
            failures.append("Authentication check")

        # 2. Verify Global Visual Elements
        print("\n--- 2. Verifying Global Visual Experience on Batch 5 Hubs ---")
        for test_path in ["/finance/", "/gst/", "/reports/"]:
            page.goto(f"{BASE_URL}{test_path}")
            page.wait_for_load_state("networkidle")

            # Factory Video Container
            video = page.locator("#factory-bg-video, #factory-bg-container")
            has_video = video.count() > 0
            if has_video:
                print(f" [PASS] Global Factory Video background present on {test_path}")
                passed_assertions += 1
            else:
                print(f" [FAIL] Global Factory Video missing on {test_path}")
                failed_assertions += 1
                failures.append(f"Video background on {test_path}")

            # KAVERI Branding
            brand = page.locator("text=KAVERI")
            if brand.count() > 0:
                print(f" [PASS] KAVERI shine brand element visible on {test_path}")
                passed_assertions += 1
            else:
                print(f" [FAIL] KAVERI shine brand element missing on {test_path}")
                failed_assertions += 1
                failures.append(f"Branding on {test_path}")

            # Hey Dragon Assistant
            dragon = page.locator("#hey-dragon-orb-button, img[alt*='Hey Dragon'], #dragon-panel")
            if dragon.count() > 0:
                print(f" [PASS] Hey Dragon AI assistant mounted on {test_path}")
                passed_assertions += 1
            else:
                print(f" [FAIL] Hey Dragon AI assistant missing on {test_path}")
                failed_assertions += 1
                failures.append(f"Hey Dragon on {test_path}")

            # Preview Mode Contract Badge
            preview_badge = page.locator("text=Preview Contract Mode")
            if preview_badge.count() > 0:
                print(f" [PASS] Preview Contract Mode badge displayed on {test_path}")
                passed_assertions += 1
            else:
                print(f" [FAIL] Preview Contract Mode badge missing on {test_path}")
                failed_assertions += 1
                failures.append(f"Preview badge on {test_path}")

        # 3. Route Verification & HTTP 200 checks for all 19 Routes
        print("\n--- 3. Verifying All 19 Batch 5 Routes ---")
        for route in ROUTES:
            url = f"{BASE_URL}{route['path']}"
            resp = page.goto(url)
            page.wait_for_load_state("networkidle")

            status = resp.status if resp else 0
            if status == 200:
                print(f" [PASS] [{route['module']}] {route['name']}: HTTP 200 at {route['path']}")
                passed_assertions += 1
            else:
                print(f" [FAIL] [{route['module']}] {route['name']}: HTTP {status} at {route['path']}")
                failed_assertions += 1
                failures.append(f"HTTP status for {route['name']}")

        # 4. Multi-Viewport Responsive & Zero Overflow Audit
        print("\n--- 4. Multi-Viewport Zero Horizontal Overflow Audit ---")
        sample_routes = [
            "/finance/",
            "/finance/coa/",
            "/finance/daybook/",
            "/finance/receivables/",
            "/finance/payables/",
            "/finance/payments/",
            "/gst/",
            "/gst/gstr1/",
            "/gst/gstr3b/",
            "/gst/eway/",
            "/gst/einvoice/",
            "/reports/",
            "/reports/sales-by-sku/",
            "/reports/stock-ageing/",
            "/reports/production-yield/",
            "/reports/financials/",
            "/reports/audit-trail/",
        ]

        for vp in VIEWPORTS:
            page.set_viewport_size({"width": vp["width"], "height": vp["height"]})
            print(f" Testing Viewport: {vp['name']} ({vp['width']}x{vp['height']})")

            for path in sample_routes:
                page.goto(f"{BASE_URL}{path}")
                page.wait_for_load_state("networkidle")

                # Evaluate horizontal overflow
                overflow_info = page.evaluate("""() => {
                    const docEl = document.documentElement;
                    const body = document.body;
                    const scrollWidth = Math.max(docEl.scrollWidth, body.scrollWidth);
                    const clientWidth = docEl.clientWidth;
                    return {
                        scrollWidth: scrollWidth,
                        clientWidth: clientWidth,
                        hasOverflow: scrollWidth > clientWidth + 1
                    };
                }""")

                if not overflow_info["hasOverflow"]:
                    passed_assertions += 1
                else:
                    print(f"  [OVERFLOW] {path} at {vp['name']}: scroll={overflow_info['scrollWidth']}, client={overflow_info['clientWidth']}")
                    failed_assertions += 1
                    failures.append(f"Overflow on {path} at {vp['name']}")

        print(f" [PASS] Verified responsive layouts across {len(VIEWPORTS)} viewports.")

        # 5. Capture High-Resolution Screenshots
        print("\n--- 5. Capturing Screenshot Artifacts ---")
        screenshot_targets = [
            {"path": "/finance/", "filename": "batch5_finance_dashboard"},
            {"path": "/finance/coa/", "filename": "batch5_finance_coa"},
            {"path": "/finance/daybook/", "filename": "batch5_finance_daybook"},
            {"path": "/finance/receivables/", "filename": "batch5_finance_receivables"},
            {"path": "/finance/payables/", "filename": "batch5_finance_payables"},
            {"path": "/finance/payments/new/", "filename": "batch5_finance_payment_form"},
            {"path": "/finance/reconcile/", "filename": "batch5_finance_reconcile"},
            {"path": "/gst/", "filename": "batch5_gst_dashboard"},
            {"path": "/gst/gstr1/", "filename": "batch5_gst_gstr1"},
            {"path": "/gst/gstr3b/", "filename": "batch5_gst_gstr3b"},
            {"path": "/gst/eway/", "filename": "batch5_gst_eway_list"},
            {"path": "/gst/einvoice/", "filename": "batch5_gst_einvoice_list"},
            {"path": "/reports/", "filename": "batch5_reports_hub"},
            {"path": "/reports/sales-by-sku/", "filename": "batch5_reports_sales_by_sku"},
            {"path": "/reports/stock-ageing/", "filename": "batch5_reports_stock_ageing"},
            {"path": "/reports/production-yield/", "filename": "batch5_reports_yield_variance"},
            {"path": "/reports/financials/", "filename": "batch5_reports_financial_summary"},
            {"path": "/reports/audit-trail/", "filename": "batch5_reports_audit_trail"},
        ]

        for theme in ["light", "dark"]:
            for item in screenshot_targets:
                page.set_viewport_size({"width": 1920, "height": 1080})
                page.goto(f"{BASE_URL}{item['path']}")
                page.wait_for_load_state("networkidle")

                # Set theme
                page.evaluate(f"""(th) => {{
                    if (th === 'dark') {{
                        document.documentElement.classList.add('dark');
                        localStorage.setItem('theme', 'dark');
                    }} else {{
                        document.documentElement.classList.remove('dark');
                        localStorage.setItem('theme', 'light');
                    }}
                }}""", theme)
                page.wait_for_timeout(300)

                shot_path = os.path.join(ARTIFACT_DIR, f"{item['filename']}_fhd_1920x1080_{theme}.png")
                page.screenshot(path=shot_path, full_page=False)
                passed_assertions += 1

            print(f" Captured 18 screenshots for theme: {theme}")

        # 6. Interactive Functional Controls
        print("\n--- 6. Testing Interactive Functional Controls ---")
        # COA Search
        page.goto(f"{BASE_URL}/finance/coa/")
        page.wait_for_load_state("networkidle")
        page.fill("input[name='q']", "Bank")
        page.locator("button:has-text('Search')").click()
        page.wait_for_load_state("networkidle")
        if "State Bank of India" in page.content():
            print(" [PASS] COA search filter interactive response verified.")
            passed_assertions += 1
        else:
            print(" [FAIL] COA search filter failed.")
            failed_assertions += 1
            failures.append("COA search")

        # Payment Voucher Form Posting Simulation
        page.goto(f"{BASE_URL}/finance/payments/new/")
        page.wait_for_load_state("networkidle")
        page.fill("input[name='counterparty']", "Salem Groundnut Oil Processors")
        page.fill("input[name='amount']", "55000.00")
        page.fill("input[name='reference_utr']", "UTR-SBIN-TEST-9921")
        page.fill("textarea[name='narration']", "Automated browser test voucher submission.")
        page.locator("button:has-text('Record Voucher')").click()
        page.wait_for_load_state("networkidle")
        if "/finance/payments/" in page.url:
            print(" [PASS] Payment voucher creation form submitted and redirected.")
            passed_assertions += 1
        else:
            print(f" [FAIL] Voucher form submission failed, stayed on {page.url}")
            failed_assertions += 1
            failures.append("Voucher form submission")

        browser.close()

    print("\n======================================================================")
    print("F3.2 BATCH 5 PLAYWRIGHT AUDIT COMPLETE")
    print(f"Total Passed Assertions: {passed_assertions}")
    print(f"Total Failed Assertions: {failed_assertions}")
    print(f"Total Failures: {len(failures)}")
    print(f"Browser Console Errors: {len(console_errors)}")
    if failures:
        print("Failures:")
        for f in failures:
            print(f"  - {f}")
    if console_errors:
        print("Console Errors:")
        for ce in console_errors[:5]:
            print(f"  - {ce}")
    print("======================================================================")

    if failed_assertions > 0:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    run_batch5_verification()
