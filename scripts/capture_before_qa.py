"""
Capture 'before' state of authentication pages across desktop (1440x900) and mobile (375x812).
"""
from pathlib import Path
from playwright.sync_api import sync_playwright

ARTIFACT_DIR = Path(r"C:\Users\aksha\.gemini\antigravity\brain\4d5302b6-48c5-45ed-bf9e-1bbaf753d721")
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

def capture_before():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        
        # 1. Desktop 1440x900
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        
        # Forgot password empty
        page.goto("http://localhost:8000/accounts/forgot-password/")
        page.wait_for_load_state("networkidle")
        page.screenshot(path=str(ARTIFACT_DIR / "auth_before_forgot_password_desktop.png"))
        print("Captured auth_before_forgot_password_desktop.png")
        
        # Inspect input styles & overlap
        email_input = page.locator("#id_forgot_email")
        padding_left = email_input.evaluate("el => window.getComputedStyle(el).paddingLeft")
        print(f"Computed padding-left on #id_forgot_email: {padding_left}")
        
        # Fill email and capture detail
        email_input.fill("operator@kaverifoods.local")
        page.screenshot(path=str(ARTIFACT_DIR / "auth_before_email_overlap_detail.png"))
        print("Captured auth_before_email_overlap_detail.png")
        
        # Login page desktop
        page.goto("http://localhost:8000/accounts/login/")
        page.wait_for_load_state("networkidle")
        page.screenshot(path=str(ARTIFACT_DIR / "auth_before_login_desktop.png"))
        print("Captured auth_before_login_desktop.png")
        
        # 2. Mobile 375x812
        page_mobile = browser.new_page(viewport={"width": 375, "height": 812})
        page_mobile.goto("http://localhost:8000/accounts/forgot-password/")
        page_mobile.wait_for_load_state("networkidle")
        page_mobile.screenshot(path=str(ARTIFACT_DIR / "auth_before_forgot_password_mobile.png"))
        print("Captured auth_before_forgot_password_mobile.png")
        
        browser.close()

if __name__ == "__main__":
    capture_before()
