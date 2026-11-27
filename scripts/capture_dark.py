from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    context = browser.new_context(viewport={'width': 1440, 'height': 900})
    page = context.new_page()
    page.goto('http://localhost:8000/accounts/forgot-password/')
    page.wait_for_timeout(1600)
    page.evaluate("document.documentElement.classList.add('dark')")
    page.locator('#id_forgot_email').fill('operator@kaverifoods.local')
    page.screenshot(path=r'C:\Users\aksha\.gemini\antigravity\brain\4d5302b6-48c5-45ed-bf9e-1bbaf753d721\auth_before_forgot_dark.png')
    browser.close()
print('Dark mode captured successfully')
