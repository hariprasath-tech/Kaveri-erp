"""
Comprehensive Playwright Visual QA and Interaction Test Suite for F3.2 Batch 1.
Validates:
- Application Shell (Expanded & Collapsed Desktop Sidebar)
- Mobile Drawer Navigation
- All 4 Role Dashboards (Executive, Salesman, Plant, Audit)
- Viewports: 1920x1080, 1440x900, 1366x768, 768x1024, 430x932, 390x844, 375x812
- Interactive Controls: Command Palette (Ctrl+K), Notifications, User Menu, Theme Toggle
- Horizontal Overflow & Console Error Audits
"""

import sys
import time
import urllib.request
from playwright.sync_api import sync_playwright

APP_DATA_ARTIFACT_DIR = r"C:\Users\aksha\.gemini\antigravity\brain\4d5302b6-48c5-45ed-bf9e-1bbaf753d721"
BASE_URL = "http://localhost:8000"

def wait_for_server(url=f"{BASE_URL}/healthz/", max_retries=15):
    for i in range(max_retries):
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    print("Server is ready and healthy.")
                    return True
        except Exception:
            time.sleep(1)
    print("Warning: server health check timed out, proceeding anyway.")
    return False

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

def save_screenshot(page, filename):
    path = f"{APP_DATA_ARTIFACT_DIR}\\{filename}"
    page.screenshot(path=path, full_page=True)
    print(f"Captured: {path}")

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

def run_f3_2_qa():
    wait_for_server()
    console_errors = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        
        # -------------------------------------------------------------
        # 1. Multi-Viewport & Dashboard Visual QA (Owner Executive)
        # -------------------------------------------------------------
        print("\n--- Phase 1: Viewport & Shell Rendering ---")
        ctx_owner = create_auth_context(browser, "owner")
        page = ctx_owner.new_page()
        page.on("console", lambda msg: console_errors.append(f"[{msg.type}] {msg.text}") if msg.type in ["error"] else None)
        
        # Navigate to Executive Dashboard
        page.goto(f"{BASE_URL}/accounts/owner/", wait_until="load")
        page.wait_for_timeout(1000)
        page.wait_for_selector("aside[aria-label='Desktop Navigation']", timeout=10000)
        
        # 1.1 Executive Dashboard Desktop 1440x900 (Expanded Sidebar)
        save_screenshot(page, "f3_2_sidebar_expanded_1440x900.png")
        save_screenshot(page, "f3_2_dashboard_executive_1440x900.png")
        
        # 1.2 Test Desktop Sidebar Collapse / Expand
        print("Testing Desktop Sidebar Collapse...")
        collapse_btn = page.locator("#sidebar-collapse-btn")
        if collapse_btn.is_visible():
            collapse_btn.click()
            page.wait_for_timeout(400)
            aside_width = page.locator("aside[aria-label='Desktop Navigation']").bounding_box()["width"]
            print(f"Collapsed desktop aside width: {aside_width}px")
            save_screenshot(page, "f3_2_sidebar_collapsed_1440x900.png")
            # Expand it back
            collapse_btn.click()
            page.wait_for_timeout(400)
            aside_width_expanded = page.locator("aside[aria-label='Desktop Navigation']").bounding_box()["width"]
            print(f"Re-expanded desktop aside width: {aside_width_expanded}px")
            
        # 1.3 Executive Dashboard at 1920x1080
        page.set_viewport_size({"width": 1920, "height": 1080})
        page.wait_for_timeout(300)
        save_screenshot(page, "f3_2_shell_desktop_1920x1080.png")
        
        # 1.4 Laptop 1366x768
        page.set_viewport_size({"width": 1366, "height": 768})
        page.wait_for_timeout(300)
        save_screenshot(page, "f3_2_dashboard_laptop_1366x768.png")
        
        # 1.5 Tablet 768x1024
        page.set_viewport_size({"width": 768, "height": 1024})
        page.wait_for_timeout(300)
        save_screenshot(page, "f3_2_dashboard_tablet_768x1024.png")
        
        # 1.6 Mobile 430x932
        page.set_viewport_size({"width": 430, "height": 932})
        page.wait_for_timeout(300)
        save_screenshot(page, "f3_2_dashboard_mobile_430x932.png")
        
        # 1.7 Mobile 390x844
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(300)
        save_screenshot(page, "f3_2_dashboard_mobile_390x844.png")
        
        # 1.8 Mobile 375x812 & Mobile Drawer Test
        page.set_viewport_size({"width": 375, "height": 812})
        page.wait_for_timeout(300)
        save_screenshot(page, "f3_2_dashboard_mobile_375x812.png")
        
        # Open mobile drawer
        print("Testing Mobile Drawer open...")
        hamburger = page.locator("button[aria-label='Open sidebar navigation']")
        hamburger.click()
        page.wait_for_selector("aside[aria-label='Mobile Navigation']", state="visible", timeout=3000)
        page.wait_for_timeout(300)
        save_screenshot(page, "f3_2_mobile_drawer_navigation.png")
        
        # Close mobile drawer
        close_btn = page.locator("button[aria-label='Close sidebar']")
        close_btn.click()
        page.wait_for_selector("aside[aria-label='Mobile Navigation']", state="hidden", timeout=3000)
        page.wait_for_timeout(300)
        
        # -------------------------------------------------------------
        # 2. Interactive Controls Testing (Command Palette, Notifications, etc.)
        # -------------------------------------------------------------
        print("\n--- Phase 2: Interactive Controls Testing ---")
        page.set_viewport_size({"width": 1440, "height": 900})
        page.wait_for_timeout(300)
        
        # 2.1 Command Palette (Ctrl+K / Search Input Click)
        print("Testing Command Palette...")
        search_input = page.locator("input[aria-label='Global search']")
        search_input.click()
        page.wait_for_selector("#command-palette-modal", state="visible", timeout=3000)
        save_screenshot(page, "f3_2_command_palette_interaction.png")
        page.keyboard.press("Escape")
        page.wait_for_selector("#command-palette-modal", state="hidden", timeout=3000)
        
        # 2.2 Notifications Popover & Mark Read
        print("Testing Notifications Popover...")
        notif_btn = page.locator("button[aria-label='Notifications']")
        notif_btn.click()
        page.wait_for_selector("span:has-text('Factory Alerts & Updates')", state="visible", timeout=3000)
        save_screenshot(page, "f3_2_notifications_interaction.png")
        mark_read = page.locator("button:has-text('Mark read')")
        if mark_read.is_visible():
            mark_read.click()
            page.wait_for_timeout(200)
            assert not page.locator("#notification-badge").is_visible(), "Notification badge should be hidden after Mark Read"
        page.click("body", position={"x": 50, "y": 50})
        
        # 2.3 User Profile Menu
        print("Testing User Profile Dropdown...")
        user_menu_btn = page.locator("button[aria-label='User account menu']")
        user_menu_btn.click()
        page.wait_for_selector("span:has-text('Sign Out')", state="visible", timeout=3000)
        save_screenshot(page, "f3_2_user_menu_interaction.png")
        page.click("body", position={"x": 50, "y": 50})
        
        # 2.4 Theme Toggle
        print("Testing Theme Switch...")
        theme_btn = page.locator("button[aria-label='Toggle light or dark theme']")
        theme_btn.click()
        page.wait_for_timeout(300)
        is_dark = page.evaluate("() => document.documentElement.classList.contains('dark')")
        print(f"Theme toggled: html has 'dark' class = {is_dark}")
        save_screenshot(page, "f3_2_dark_mode_dashboard.png")
        # Toggle back to light
        theme_btn.click()
        page.wait_for_timeout(300)
        
        # -------------------------------------------------------------
        # 3. Horizontal Overflow Audit Across All Viewports
        # -------------------------------------------------------------
        print("\n--- Phase 3: Horizontal Overflow Audit ---")
        for vp in VIEWPORTS:
            page.set_viewport_size({"width": vp["width"], "height": vp["height"]})
            page.wait_for_timeout(200)
            scroll_width = page.evaluate("() => document.documentElement.scrollWidth")
            client_width = page.evaluate("() => document.documentElement.clientWidth")
            diff = scroll_width - client_width
            print(f"[{vp['name']}] scrollWidth={scroll_width}px, clientWidth={client_width}px -> Diff: {diff}px")
            assert scroll_width <= client_width, f"Horizontal overflow on {vp['name']}: {scroll_width} > {client_width}"
            
        ctx_owner.close()
        
        # -------------------------------------------------------------
        # 4. Other 3 Role Dashboards (Salesman, Plant, Audit)
        # -------------------------------------------------------------
        print("\n--- Phase 4: Other Role Dashboards Rendering ---")
        
        # Salesman
        ctx_sales = create_auth_context(browser, "salesman_a")
        page_sales = ctx_sales.new_page()
        page_sales.goto(f"{BASE_URL}/accounts/salesman/", wait_until="load")
        page_sales.wait_for_timeout(1000)
        page_sales.wait_for_selector("h1:has-text('Salesman Order Terminal')", timeout=10000)
        save_screenshot(page_sales, "f3_2_dashboard_salesman_1440x900.png")
        ctx_sales.close()
        
        # Plant Supervisor
        ctx_prod = create_auth_context(browser, "production")
        page_prod = ctx_prod.new_page()
        page_prod.goto(f"{BASE_URL}/accounts/production/", wait_until="load")
        page_prod.wait_for_timeout(1000)
        page_prod.wait_for_selector("h1:has-text('Plant Supervisor Operations Desk')", timeout=10000)
        save_screenshot(page_prod, "f3_2_dashboard_production_1440x900.png")
        ctx_prod.close()
        
        # Financial Auditor
        ctx_acc = create_auth_context(browser, "accountant")
        page_acc = ctx_acc.new_page()
        page_acc.goto(f"{BASE_URL}/accounts/accountant/", wait_until="load")
        page_acc.wait_for_timeout(1000)
        page_acc.wait_for_selector("h1:has-text('Financial Auditor & Control Center')", timeout=10000)
        save_screenshot(page_acc, "f3_2_dashboard_audit_1440x900.png")
        ctx_acc.close()
        
        browser.close()

    print("\n--- Interaction & Visual QA Completed Successfully ---")
    print(f"Console errors detected: {len(console_errors)}")
    for err in console_errors:
        print(f"  {err}")

if __name__ == "__main__":
    run_f3_2_qa()
