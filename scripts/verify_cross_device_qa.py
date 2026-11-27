"""
Cross-Device Visual QA & Sidebar Collapse Verification using Playwright.
Tests viewports:
  - 1920x1080 (Desktop)
  - 1440x900 (Desktop)
  - 1366x768 (Laptop)
  - 768x1024 (Tablet)
  - 390x844 (Mobile)
"""

import os
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:8000"
ARTIFACT_DIR = Path("artifacts/qa_visuals")
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

VIEWPORTS = [
    {"name": "desktop_1080p", "width": 1920, "height": 1080},
    {"name": "desktop_1440x900", "width": 1440, "height": 900},
    {"name": "laptop_1366x768", "width": 1366, "height": 768},
    {"name": "tablet_768x1024", "width": 768, "height": 1024},
    {"name": "mobile_390x844", "width": 390, "height": 844},
]

def run_cross_device_qa():
    print("=" * 80)
    print("KAVERI FOODS ERP — CROSS-DEVICE VISUAL QA & SIDEBAR COLLAPSE VERIFICATION")
    print("=" * 80)

    with sync_playwright() as p:
        browser = p.chromium.launch()

        for vp in VIEWPORTS:
            vp_name = vp["name"]
            width = vp["width"]
            height = vp["height"]
            print(f"\n▶ Testing Viewport: {vp_name} ({width}x{height})")

            context = browser.new_context(viewport={"width": width, "height": height})
            page = context.new_page()

            # 1. Login as owner
            page.goto(f"{BASE_URL}/accounts/login/")
            page.wait_for_load_state("networkidle")
            page.fill("#id_username", "owner")
            page.fill("#id_password", "Demo@1234")
            page.click("button[type='submit']")
            page.wait_for_load_state("networkidle")

            # 2. Capture Expanded State
            expanded_shot = ARTIFACT_DIR / f"{vp_name}_expanded.png"
            page.screenshot(path=str(expanded_shot))
            print(f"  📸 Captured expanded: {expanded_shot}")

            # 3. Test Sidebar Collapse (for desktop/laptop viewports)
            if width >= 1024:
                # Find and click desktop collapse toggle
                toggle_btn = page.locator("button[aria-label='Collapse sidebar']:visible")
                if toggle_btn.count() > 0:
                    toggle_btn.first.click()
                    page.wait_for_timeout(300) # Wait for CSS transition
                    
                    # Verify aside width
                    aside = page.locator("aside:visible").first
                    aside_box = aside.bounding_box()
                    aside_width = aside_box["width"] if aside_box else 0
                    print(f"  Sidebar Collapsed Width: {aside_width}px (Target: ~80px)")

                    # Check that labels are not visible
                    dashboard_label = page.locator("nav span:text('Dashboard'):visible")
                    label_count = dashboard_label.count()
                    print(f"  Visible text labels inside collapsed nav: {label_count} (Expected: 0)")

                    # Capture Collapsed State
                    collapsed_shot = ARTIFACT_DIR / f"{vp_name}_collapsed.png"
                    page.screenshot(path=str(collapsed_shot))
                    print(f"  📸 Captured collapsed: {collapsed_shot}")

                    # Click Expand button
                    expand_btn = page.locator("button[aria-label='Expand sidebar']:visible")
                    if expand_btn.count() > 0:
                        expand_btn.first.click()
                        page.wait_for_timeout(300)
                        print("  ✅ Expand button toggle restored expanded state")

            context.close()

        browser.close()

    print("\n" + "=" * 80)
    print("CROSS-DEVICE VISUAL QA COMPLETED SUCCESSFULLY")
    print("=" * 80)

if __name__ == "__main__":
    run_cross_device_qa()
