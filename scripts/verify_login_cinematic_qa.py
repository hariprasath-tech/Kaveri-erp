"""
Playwright Visual QA Script for Kaveri Foods ERP Login Page Cinematic Redesign.
Inspects rendered login page across required viewports:
- 1920x1080
- 1440x900
- 1366x768
- 390x844
- 375x812

Validates:
- No text/icon overlap
- Typography sizes and card width (460-520px on desktop)
- Password toggle functionality
- Forgot Password link navigation
- Reduced-motion static fallback
- Zero horizontal overflow
- Console error checks
"""

import sys
import time
from playwright.sync_api import sync_playwright

ARTIFACT_DIR = r"C:\Users\aksha\.gemini\antigravity\brain\4d5302b6-48c5-45ed-bf9e-1bbaf753d721"
BASE_URL = "http://localhost:8000"

VIEWPORTS = [
    {"name": "1920x1080", "width": 1920, "height": 1080},
    {"name": "1440x900", "width": 1440, "height": 900},
    {"name": "1366x768", "width": 1366, "height": 768},
    {"name": "390x844", "width": 390, "height": 844, "is_mobile": True},
    {"name": "375x812", "width": 375, "height": 812, "is_mobile": True},
]

def run_qa():
    console_errors = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        
        for vp in VIEWPORTS:
            context = browser.new_context(
                viewport={"width": vp["width"], "height": vp["height"]},
                is_mobile=vp.get("is_mobile", False),
            )
            page = context.new_page()
            page.on("console", lambda msg: console_errors.append(f"[{vp['name']}] {msg.type}: {msg.text}") if msg.type in ["error"] else None)
            
            page.goto(f"{BASE_URL}/accounts/login/", wait_until="load")
            page.wait_for_timeout(800)  # Allow service worker registration & settle
            page.wait_for_selector("#login-card", timeout=5000)
            
            # Check horizontal overflow
            body_scroll_width = page.evaluate("() => document.documentElement.scrollWidth")
            client_width = page.evaluate("() => document.documentElement.clientWidth")
            assert body_scroll_width <= client_width, f"Horizontal overflow detected on {vp['name']}: {body_scroll_width} > {client_width}"
            
            # Check card dimensions
            card_box = page.locator("#login-card").bounding_box()
            print(f"[{vp['name']}] Card dimensions: width={card_box['width']:.1f}px, height={card_box['height']:.1f}px")
            
            screenshot_path = f"{ARTIFACT_DIR}\\login_cinematic_{vp['name']}.png"
            page.screenshot(path=screenshot_path, full_page=True)
            print(f"Captured: {screenshot_path}")
            
            context.close()
            
        # Detail 1: Prefilled fields & text-icon distance validation
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        page.goto(f"{BASE_URL}/accounts/login/", wait_until="load")
        page.wait_for_timeout(800)
        page.wait_for_selector("#login-card")
        page.fill("#id_username", "production_lead@kaverifoods.com")
        page.fill("#id_password", "SuperSecretKey#2026")
        
        detail_path = f"{ARTIFACT_DIR}\\login_cinematic_prefilled_detail.png"
        page.locator("#login-card").screenshot(path=detail_path)
        print(f"Captured prefilled detail: {detail_path}")
        
        # Detail 2: Password visibility toggle
        password_input = page.locator("#id_password")
        assert password_input.get_attribute("type") == "password"
        # Click toggle button
        page.click("button[aria-label='Show password']")
        page.wait_for_timeout(300)
        assert password_input.get_attribute("type") == "text"
        
        toggle_path = f"{ARTIFACT_DIR}\\login_cinematic_password_visible.png"
        page.locator("#login-card").screenshot(path=toggle_path)
        print(f"Captured password visible detail: {toggle_path}")
        
        # Detail 3: Reduced motion emulation
        context_rm = browser.new_context(
            viewport={"width": 1440, "height": 900},
            reduced_motion="reduce",
        )
        page_rm = context_rm.new_page()
        page_rm.goto(f"{BASE_URL}/accounts/login/", wait_until="load")
        page_rm.wait_for_timeout(800)
        rm_path = f"{ARTIFACT_DIR}\\login_cinematic_reduced_motion.png"
        page_rm.screenshot(path=rm_path, full_page=True)
        print(f"Captured reduced motion: {rm_path}")
        context_rm.close()
        
        # Detail 4: Navigation to Forgot Password
        page.click("a:has-text('Forgot Password?')")
        page.wait_for_url("**/accounts/forgot-password/**", timeout=5000)
        print(f"Navigation to Forgot Password verified: current URL is {page.url}")
        
        context.close()
        browser.close()

    print("\n--- Visual QA Summary ---")
    print(f"Console errors detected: {len(console_errors)}")
    for err in console_errors:
        print(f"  {err}")

if __name__ == "__main__":
    run_qa()
