import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from django.test import Client
from django.contrib.auth import get_user_model
from playwright.sync_api import sync_playwright

ARTIFACT_DIR = Path(r"C:\Users\aksha\.gemini\antigravity\brain\4d5302b6-48c5-45ed-bf9e-1bbaf753d721")

User = get_user_model()
owner = User.objects.get(username='owner')
client = Client(headers={'host': 'localhost'})
session = client.session
session['reset_verified_user_id'] = owner.id
session['reset_verified_email'] = owner.email
session.save()

resp = client.get('/accounts/forgot-password/reset/')
print('Reset password view status:', resp.status_code)
html = resp.content.decode()

preview_path = Path('static/reset_password_preview.html')
# Fix static paths for preview
rendered_html = html.replace('href="/static/', 'href="../static/').replace('src="/static/', 'src="../static/')
preview_path.write_text(rendered_html, encoding='utf-8')
print('Preview saved to', preview_path)

# Now take screenshot of reset password with Playwright
import asyncio
asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

with sync_playwright() as p:
    browser = p.chromium.launch()
    # Desktop
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.goto(f"file:///{preview_path.resolve()}")
    page.wait_for_timeout(1000)
    page.screenshot(path=str(ARTIFACT_DIR / "auth_05_reset_password_desktop.png"))
    print("Captured auth_05_reset_password_desktop.png")
    
    # Mobile
    page_m = browser.new_page(viewport={"width": 375, "height": 812})
    page_m.goto(f"file:///{preview_path.resolve()}")
    page_m.wait_for_timeout(1000)
    page_m.screenshot(path=str(ARTIFACT_DIR / "auth_09_reset_password_mobile.png"))
    print("Captured auth_09_reset_password_mobile.png")
    browser.close()
