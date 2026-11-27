from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1920, "height": 1080})
    page = context.new_page()
    page.goto("http://127.0.0.1:8000/accounts/login/")
    page.fill("#id_username", "owner")
    page.fill("#id_password", "Demo@1234")
    page.click("button[type='submit']")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(500)
    
    # Toggle to dark theme
    page.evaluate("""() => {
        document.documentElement.classList.add('dark');
        localStorage.setItem('kaveri-theme', 'dark');
    }""")
    page.wait_for_timeout(500)
    page.screenshot(path="artifacts/ui_verification/dashboard_user_bg_dark.png")
    print("Saved dark theme screenshot!")
    browser.close()
