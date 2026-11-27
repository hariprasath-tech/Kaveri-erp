"""
Playwright Visual QA and Verification Suite for Kaveri Foods ERP F3.2 Batch 3.
Audits all Batch 3 modules:
1. Module 3: Procurement & Vendor Management (/procurement/, /procurement/orders/, /procurement/orders/new/, /procurement/orders/101/, /procurement/receipts/, /procurement/receipts/201/, /procurement/bills/)
2. Module 6: Quality Control & Lab Testing (/qc/, /qc/inward/, /qc/inward/301/test/, /qc/inprocess/, /qc/finished/, /qc/quarantine/)
3. Module 5: Production Planning & Manufacturing (/production/, /production/bom/, /production/bom/401/, /production/runs/, /production/runs/501/, /production/requisitions/)
4. Multi-viewport testing (1920x1080, 1440x900, 1366x768, 768x1024, 430x932, 390x844, 375x812)
5. Dark mode rendering & Console error audit
"""

import sys
import time
import urllib.request
from playwright.sync_api import sync_playwright

APP_DATA_ARTIFACT_DIR = r"c:\Users\aksha\OneDrive\Documents\nit"
APP_BRAIN_ARTIFACT_DIR = r"C:\Users\aksha\.gemini\antigravity\brain\4d5302b6-48c5-45ed-bf9e-1bbaf753d721"
BASE_URL = "http://localhost:8000"

VIEWPORTS = [
    {"name": "desktop_1920x1080", "width": 1920, "height": 1080, "is_mobile": False},
    {"name": "desktop_1440x900", "width": 1440, "height": 900, "is_mobile": False},
    {"name": "laptop_1366x768", "width": 1366, "height": 768, "is_mobile": False},
    {"name": "tablet_768x1024", "width": 768, "height": 1024, "is_mobile": True},
    {"name": "mobile_430x932", "width": 430, "height": 932, "is_mobile": True},
    {"name": "mobile_390x844", "width": 390, "height": 844, "is_mobile": True},
    {"name": "mobile_375x812", "width": 375, "height": 812, "is_mobile": True},
]


SESSION_KEYS = {
    "owner": "w787nb53fnebb6ymj5xfbdhrhk03seq5",
    "salesman_a": "7spyh0v1tpqe7onxsnw7vzs7g38ekk3a",
    "production": "9d6io94qdgwu3wng2ghdpou3shdhgftl",
    "accountant": "kjrd1ejvt8z9tbu88ay2qg1o2ha15450",
    "admin_user": "6vzeay1b50jojx8ya09n8l9x7glnqtd7",
}


def wait_for_server(url=f"{BASE_URL}/healthz", max_retries=15):
    for i in range(max_retries):
        try:
            with urllib.request.urlopen(url, timeout=3) as resp:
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
            page.screenshot(path=path, full_page=True, timeout=15000)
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


def goto_page(page, url):
    page.goto(url, wait_until="load")
    page.wait_for_timeout(400)


def check_overflow(page, page_label, vp_name):
    metrics = page.evaluate("""() => {
        return {
            scrollWidth: document.documentElement.scrollWidth,
            clientWidth: document.documentElement.clientWidth,
            innerWidth: window.innerWidth
        };
    }""")
    overflow = metrics["scrollWidth"] - metrics["innerWidth"]
    if overflow > 1:
        print(f"[FAIL] Overflow on {page_label} ({vp_name}): Diff = {overflow}px (scroll={metrics['scrollWidth']}, win={metrics['innerWidth']})")
    else:
        print(f"[PASS] Overflow on {page_label} ({vp_name}): Diff = 0px")
    return overflow <= 1


def run_f3_2_batch3_qa():
    wait_for_server()
    console_errors = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # Context for Owner Role (Full operations access)
        context = create_auth_context(browser, "owner", viewport={"width": 1440, "height": 900})
        page = context.new_page()
        page.on("console", lambda msg: console_errors.append(f"[{msg.type}] {msg.text}") if msg.type == "error" else None)

        print("\n=== Phase 0: Authenticated as Owner via Session ===")

        # -------------------------------------------------------------
        # Module 3: Procurement & Vendor Management
        # -------------------------------------------------------------
        print("\n=== Phase 1: Module 3 - Procurement & Inward Supply Chain ===")

        # 1. Procurement Dashboard
        goto_page(page, f"{BASE_URL}/procurement/")
        page.wait_for_selector("h1:has-text('Procurement')", timeout=10000)
        save_screenshot(page, "f3_2_batch3_procurement_dashboard_1440x900.png")

        # 2. Purchase Orders Register
        goto_page(page, f"{BASE_URL}/procurement/orders/")
        page.wait_for_selector("h1:has-text('Purchase Orders')", timeout=10000)
        save_screenshot(page, "f3_2_batch3_po_list_1440x900.png")

        # 3. Create Purchase Order Form
        goto_page(page, f"{BASE_URL}/procurement/orders/new/")
        page.wait_for_selector("input[name='po_number']", timeout=10000)
        save_screenshot(page, "f3_2_batch3_po_form_1440x900.png")

        # 4. Purchase Order Detail / Slip
        goto_page(page, f"{BASE_URL}/procurement/orders/101/")
        page.wait_for_selector("h1:has-text('PREVIEW-PO-2026-0801')", timeout=10000)
        save_screenshot(page, "f3_2_batch3_po_detail_1440x900.png")

        # 5. Goods Receipt Notes Register
        goto_page(page, f"{BASE_URL}/procurement/receipts/")
        page.wait_for_selector("h1:has-text('Goods Receipt Notes')", timeout=10000)
        save_screenshot(page, "f3_2_batch3_grn_list_1440x900.png")

        # 6. GRN Inward Receipt Form
        goto_page(page, f"{BASE_URL}/procurement/receipts/new/")
        page.wait_for_selector("input[name='grn_number']", timeout=10000)
        save_screenshot(page, "f3_2_batch3_grn_form_1440x900.png")

        # 7. GRN Detail Slip
        goto_page(page, f"{BASE_URL}/procurement/receipts/201/")
        page.wait_for_selector("h1:has-text('PREVIEW-GRN-2026-0201')", timeout=10000)
        save_screenshot(page, "f3_2_batch3_grn_detail_1440x900.png")

        # 8. Vendor Bills 3-Way Match Register
        goto_page(page, f"{BASE_URL}/procurement/bills/")
        page.wait_for_selector("h1:has-text('Vendor Commercial Bills')", timeout=10000)
        save_screenshot(page, "f3_2_batch3_bill_list_1440x900.png")

        # 9. 3-Way Match Verification View
        goto_page(page, f"{BASE_URL}/procurement/bills/new/")
        page.wait_for_selector("input[name='vendor_invoice_no']", timeout=10000)
        save_screenshot(page, "f3_2_batch3_bill_form_1440x900.png")

        # -------------------------------------------------------------
        # Module 6: Quality Control & Lab Testing
        # -------------------------------------------------------------
        print("\n=== Phase 2: Module 6 - Quality Control & Lab Testing ===")

        # 10. QC Dashboard
        goto_page(page, f"{BASE_URL}/qc/")
        page.wait_for_selector("h1:has-text('Quality Assurance')", timeout=10000)
        save_screenshot(page, "f3_2_batch3_qc_dashboard_1440x900.png")

        # 11. Inward Lab Testing Register
        goto_page(page, f"{BASE_URL}/qc/inward/")
        page.wait_for_selector("h1:has-text('Inward Material QC Inspection')", timeout=10000)
        save_screenshot(page, "f3_2_batch3_qc_inward_list_1440x900.png")

        # 12. Inward Lab Test Slip Detail
        goto_page(page, f"{BASE_URL}/qc/inward/301/test/")
        page.wait_for_selector("h1:has-text('PREVIEW-QC-IN-2026-0101')", timeout=10000)
        save_screenshot(page, "f3_2_batch3_qc_inward_form_1440x900.png")

        # 13. In-Process Frying Temperature & Salt Log
        goto_page(page, f"{BASE_URL}/qc/inprocess/")
        page.wait_for_selector("h1:has-text('In-Process Frying')", timeout=10000)
        save_screenshot(page, "f3_2_batch3_qc_inprocess_list_1440x900.png")

        # 14. Finished Goods Quality Release Certificates
        goto_page(page, f"{BASE_URL}/qc/finished/")
        page.wait_for_selector("h1:has-text('Finished Goods Quality Release Certificates')", timeout=10000)
        save_screenshot(page, "f3_2_batch3_qc_finished_list_1440x900.png")

        # 15. Quarantine Register (Bay Q-01)
        goto_page(page, f"{BASE_URL}/qc/quarantine/")
        page.wait_for_selector("h1:has-text('Quarantine & Rejected Material Register')", timeout=10000)
        save_screenshot(page, "f3_2_batch3_qc_quarantine_list_1440x900.png")

        # -------------------------------------------------------------
        # Module 5: Production Planning & Manufacturing
        # -------------------------------------------------------------
        print("\n=== Phase 3: Module 5 - Production Planning & Manufacturing ===")

        # 16. Production Dashboard
        goto_page(page, f"{BASE_URL}/production/")
        page.wait_for_selector("h1:has-text('Plant Operations')", timeout=10000)
        save_screenshot(page, "f3_2_batch3_production_dashboard_1440x900.png")

        # 17. Bill of Materials (BOM) Recipes Directory
        goto_page(page, f"{BASE_URL}/production/bom/")
        page.wait_for_selector("h1:has-text('Bill of Materials (BOM) Recipes')", timeout=10000)
        save_screenshot(page, "f3_2_batch3_bom_list_1440x900.png")

        # 18. BOM Recipe Builder Form
        goto_page(page, f"{BASE_URL}/production/bom/new/")
        page.wait_for_selector("h1:has-text('Create Recipe')", timeout=10000)
        save_screenshot(page, "f3_2_batch3_bom_form_1440x900.png")

        # 19. BOM Recipe Detail (Owner - Full Costing Rollup)
        goto_page(page, f"{BASE_URL}/production/bom/401/")
        page.wait_for_selector("h1:has-text('Traditional Butter Murukku')", timeout=10000)
        save_screenshot(page, "f3_2_batch3_bom_detail_owner_1440x900.png")

        # 20. Production Batch Runs Register
        goto_page(page, f"{BASE_URL}/production/runs/")
        page.wait_for_selector("h1:has-text('Production Batch Runs')", timeout=10000)
        save_screenshot(page, "f3_2_batch3_run_list_1440x900.png")

        # 21. Production Run Detail & Telemetry
        goto_page(page, f"{BASE_URL}/production/runs/501/")
        page.wait_for_selector("h1:has-text('Traditional Butter Murukku')", timeout=10000)
        save_screenshot(page, "f3_2_batch3_run_detail_1440x900.png")

        # 22. Production Output & Scrap Posting Modal/Form
        goto_page(page, f"{BASE_URL}/production/runs/501/output/")
        page.wait_for_selector("h1:has-text('Post Batch Yield & Scrap')", timeout=10000)
        save_screenshot(page, "f3_2_batch3_run_output_form_1440x900.png")

        # 23. Floor Material Requisitions
        goto_page(page, f"{BASE_URL}/production/requisitions/")
        page.wait_for_selector("h1:has-text('Floor Material Requisitions')", timeout=10000)
        save_screenshot(page, "f3_2_batch3_requisition_list_1440x900.png")

        # -------------------------------------------------------------
        # Phase 4: Scoped Costing Verification (Production Role)
        # -------------------------------------------------------------
        print("\n=== Phase 4: Role Scoping - Production User BOM Cost Masking ===")
        ctx_prod = create_auth_context(browser, "production", viewport={"width": 1440, "height": 900})
        page_prod = ctx_prod.new_page()

        goto_page(page_prod, f"{BASE_URL}/production/bom/401/")
        page_prod.wait_for_selector("h1", timeout=10000)
        prod_content = page_prod.content()
        assert "CONFIDENTIAL (Role Restricted)" in prod_content, "Production user must see CONFIDENTIAL cost note"
        assert "Costing Rollup & Price Guidance" not in prod_content, "Costing rollup must not render for production role"
        save_screenshot(page_prod, "f3_2_batch3_bom_detail_production_masked_1440x900.png")
        print("[PASS] Scoped costing on BOM detail verified for production user.")
        ctx_prod.close()

        # -------------------------------------------------------------
        # Phase 5: Responsive Cross-Device Viewport Verification
        # -------------------------------------------------------------
        print("\n=== Phase 5: Responsive Viewport Testing (7 Viewports) ===")
        for vp in VIEWPORTS:
            ctx_vp = create_auth_context(browser, "owner", viewport={"width": vp["width"], "height": vp["height"]}, is_mobile=vp["is_mobile"])
            p_vp = ctx_vp.new_page()

            for test_url, label in [
                ("/procurement/", "Procurement Dashboard"),
                ("/procurement/orders/", "PO List"),
                ("/qc/", "QC Dashboard"),
                ("/production/", "Production Dashboard"),
                ("/production/bom/401/", "BOM Detail"),
            ]:
                goto_page(p_vp, f"{BASE_URL}{test_url}")
                check_overflow(p_vp, label, vp["name"])

            if vp["name"] == "tablet_768x1024":
                save_screenshot(p_vp, "f3_2_batch3_production_dashboard_tablet_768x1024.png")
            elif vp["name"] == "mobile_390x844":
                save_screenshot(p_vp, "f3_2_batch3_procurement_dashboard_mobile_390x844.png")
                save_screenshot(p_vp, "f3_2_batch3_production_dashboard_mobile_390x844.png")

            ctx_vp.close()

        # -------------------------------------------------------------
        # Phase 6: Dark Theme Verification
        # -------------------------------------------------------------
        print("\n=== Phase 6: Dark Theme Rendering ===")
        page.evaluate("""() => {
            document.documentElement.classList.add('dark');
            localStorage.setItem('theme', 'dark');
        }""")
        goto_page(page, f"{BASE_URL}/procurement/")
        save_screenshot(page, "f3_2_batch3_procurement_dark_1440x900.png")

        goto_page(page, f"{BASE_URL}/production/")
        save_screenshot(page, "f3_2_batch3_production_dark_1440x900.png")

        print("\n=== Phase 7: Console Error Audit ===")
        print(f"Total Console Errors Detected: {len(console_errors)}")
        if console_errors:
            for err in console_errors:
                print(f"  - {err}")

        browser.close()

    print("\n[SUCCESS] F3.2 Batch 3 Playwright Visual QA and Verification Completed.")


if __name__ == "__main__":
    run_f3_2_batch3_qa()
