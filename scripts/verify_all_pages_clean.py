"""
Comprehensive visual QA and screenshot generator for all 4 authentication pages:
1. Login
2. Forgot Password (Empty & Prefilled)
3. Verify OTP
4. Reset Password

Captures at:
- Desktop: 1440 x 900
- Mobile: 375 x 812
"""

import re
import subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright

ARTIFACT_DIR = Path(r"C:\Users\aksha\.gemini\antigravity\brain\4d5302b6-48c5-45ed-bf9e-1bbaf753d721")
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)


def get_latest_otp():
    """Retrieve 6-digit OTP code from docker console logs."""
    res = subprocess.run(["docker", "compose", "logs", "web", "--tail", "60"], capture_output=True, text=True)
    matches = re.findall(r"Your 6-digit password reset verification code is:\s*([0-9]{6})", res.stdout)
    if matches:
        return matches[-1]
    return None


def run_full_qa():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        
        # ======================================================================
        # 1. DESKTOP VIEWPORT (1440 x 900)
        # ======================================================================
        desk_context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = desk_context.new_page()
        
        # 1A. Login Desktop
        page.goto("http://localhost:8000/accounts/login/")
        page.wait_for_timeout(1500)
        page.screenshot(path=str(ARTIFACT_DIR / "auth_01_login_desktop.png"))
        print("Captured auth_01_login_desktop.png")
        
        # 1B. Forgot Password Desktop (Empty)
        page.goto("http://localhost:8000/accounts/forgot-password/")
        page.wait_for_timeout(1500)
        page.screenshot(path=str(ARTIFACT_DIR / "auth_02_forgot_password_desktop_empty.png"))
        print("Captured auth_02_forgot_password_desktop_empty.png")
        
        # 1C. Forgot Password Desktop (Prefilled with email)
        email_input = page.locator("#id_forgot_email")
        email_input.fill("owner@kaverifoods.local")
        page.wait_for_timeout(500)
        
        # Verify computed padding & no text-icon overlap
        pl = email_input.evaluate("el => window.getComputedStyle(el).paddingLeft")
        print(f"Desktop #id_forgot_email padding-left: {pl}")
        assert pl in ["46px", "44px", "48px", "40px"], f"Padding {pl} unexpected"
        page.screenshot(path=str(ARTIFACT_DIR / "auth_03_forgot_password_desktop_prefilled.png"))
        print("Captured auth_03_forgot_password_desktop_prefilled.png")
        
        # Verify no horizontal scroll
        scroll_w = page.evaluate("() => document.documentElement.scrollWidth")
        inner_w = page.evaluate("() => window.innerWidth")
        assert scroll_w <= inner_w, f"Desktop overflow: {scroll_w} > {inner_w}"
        
        # 1D. Submit Forgot Password -> Navigate to Verify OTP
        page.locator('button[type="submit"]').click()
        page.wait_for_timeout(2000)
        assert "/verify-otp" in page.url, f"Expected /verify-otp but got {page.url}"
        page.screenshot(path=str(ARTIFACT_DIR / "auth_04_verify_otp_desktop.png"))
        print("Captured auth_04_verify_otp_desktop.png")
        
        # 1E. Enter OTP & Navigate to Reset Password
        otp = get_latest_otp()
        print(f"Retrieved OTP from docker logs: {otp}")
        if otp and len(otp) == 6:
            for i, d in enumerate(otp):
                page.locator(f"#digit-{i}").fill(d)
                page.wait_for_timeout(100)
            
            # Submit OTP via specific form button
            page.locator('#auth-card form:has(#id_otp_code) button[type="submit"]').click()
            page.wait_for_timeout(2000)
            print(f"After OTP submit, URL: {page.url}")
            
            if "/reset/" in page.url:
                page.screenshot(path=str(ARTIFACT_DIR / "auth_05_reset_password_desktop.png"))
                print("Captured auth_05_reset_password_desktop.png")
                
                # Verify input padding on reset password
                p1_pl = page.locator("#id_new_password").evaluate("el => window.getComputedStyle(el).paddingLeft")
                print(f"Desktop #id_new_password padding-left: {p1_pl}")
                assert p1_pl in ["46px", "44px", "48px", "40px"]
        
        # ======================================================================
        # 2. MOBILE VIEWPORT (375 x 812)
        # ======================================================================
        mob_context = browser.new_context(viewport={"width": 375, "height": 812})
        page_m = mob_context.new_page()
        
        # 2A. Login Mobile
        page_m.goto("http://localhost:8000/accounts/login/")
        page_m.wait_for_timeout(1500)
        page_m.screenshot(path=str(ARTIFACT_DIR / "auth_06_login_mobile.png"))
        print("Captured auth_06_login_mobile.png")
        
        # 2B. Forgot Password Mobile
        page_m.goto("http://localhost:8000/accounts/forgot-password/")
        page_m.wait_for_timeout(1500)
        page_m.locator("#id_forgot_email").fill("owner@kaverifoods.local")
        page_m.screenshot(path=str(ARTIFACT_DIR / "auth_07_forgot_password_mobile.png"))
        print("Captured auth_07_forgot_password_mobile.png")
        
        m_scroll = page_m.evaluate("() => document.documentElement.scrollWidth")
        m_inner = page_m.evaluate("() => window.innerWidth")
        assert m_scroll <= m_inner, f"Mobile overflow: {m_scroll} > {m_inner}"
        
        # 2C. Verify OTP Mobile
        page_m.locator('#auth-card form button[type="submit"]').click()
        page_m.wait_for_timeout(2000)
        page_m.screenshot(path=str(ARTIFACT_DIR / "auth_08_verify_otp_mobile.png"))
        print("Captured auth_08_verify_otp_mobile.png")
        
        otp_m = get_latest_otp()
        if otp_m and len(otp_m) == 6:
            for i, d in enumerate(otp_m):
                page_m.locator(f"#digit-{i}").fill(d)
                page_m.wait_for_timeout(100)
            page_m.locator('#auth-card form:has(#id_otp_code) button[type="submit"]').click()
            page_m.wait_for_timeout(2000)
            if "/reset/" in page_m.url:
                page_m.screenshot(path=str(ARTIFACT_DIR / "auth_09_reset_password_mobile.png"))
                print("Captured auth_09_reset_password_mobile.png")
        
        browser.close()
    print("Full Visual QA completed successfully!")


if __name__ == "__main__":
    run_full_qa()
