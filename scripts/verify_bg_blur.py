from playwright.sync_api import sync_playwright
from pathlib import Path

out_dir = Path("artifacts/ui_verification")
out_dir.mkdir(parents=True, exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1920, "height": 1080})
    
    # 1. Test Login Page
    print("Testing Login page...")
    page.goto("http://127.0.0.1:8000/accounts/login/")
    page.wait_for_load_state("networkidle")
    
    # Check no video tag
    videos = page.locator("video").count()
    print(f"Login video elements count (should be 0): {videos}")
    assert videos == 0, f"Expected 0 video tags on login, found {videos}"
    
    # Check background image has blur
    bg_style = page.evaluate("() => window.getComputedStyle(document.querySelector('.cinematic-bg')).filter")
    print(f"Login background filter: {bg_style}")
    assert "blur" in bg_style, "Expected blur in login background filter"
    
    # Screenshot login
    login_shot = out_dir / "login_blurred_bg.png"
    page.screenshot(path=str(login_shot))
    print(f"Saved login screenshot: {login_shot}")
    
    # 2. Login as Owner & Test Dashboard
    print("Logging in as owner to test ERP background...")
    page.fill("#id_username", "owner")
    page.fill("#id_password", "Demo@1234")
    page.click("button[type='submit']")
    page.wait_for_load_state("networkidle")
    
    # Check no video tag in app
    app_videos = page.locator("video").count()
    print(f"App video elements count (should be 0): {app_videos}")
    assert app_videos == 0, f"Expected 0 video tags on dashboard, found {app_videos}"
    
    # Check app background image
    app_bg = page.locator("#factory-bg-image")
    print(f"App factory-bg-image element count: {app_bg.count()}")
    assert app_bg.count() == 1, "Expected 1 factory-bg-image element"
    
    filter_val = page.evaluate("() => window.getComputedStyle(document.querySelector('#factory-bg-image')).filter")
    bg_img = page.evaluate("() => window.getComputedStyle(document.querySelector('#factory-bg-image')).backgroundImage")
    print(f"App background filter: {filter_val}")
    print(f"App background image: {bg_img}")
    assert "blur" in filter_val, "Expected blur in app background filter"
    assert "factory_production" in bg_img, "Expected factory_production image in app background"
    
    # Screenshot owner dashboard
    dash_shot = out_dir / "dashboard_blurred_bg.png"
    page.screenshot(path=str(dash_shot))
    print(f"Saved dashboard screenshot: {dash_shot}")
    
    browser.close()

print("\nAll UI/UX background and legibility assertions passed with flying colors!")
