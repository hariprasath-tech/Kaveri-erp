from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context()
    page = context.new_page()
    page.goto("http://localhost:8000/accounts/login/")
    page.fill("#id_username", "owner")
    page.fill("#id_password", "Demo@1234")
    page.click("button[type='submit']")
    page.wait_for_url("**/accounts/owner/**", timeout=10000)
    print("Navigated to:", page.url)
    page.wait_for_selector("aside[aria-label='Desktop Navigation']", timeout=10000)
    print("Desktop navigation found!")
    browser.close()
