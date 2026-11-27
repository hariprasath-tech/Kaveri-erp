"""
Render and verify Kaveri Foods ERP F1.1 Global Layout, Sidebar and Topbar.
Saves rendered HTML to static/layout_preview.html for visual verification.
"""
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django

django.setup()

from django.contrib.auth.models import User
from django.template.loader import render_to_string
from django.test import RequestFactory


def verify_and_save_layout_preview():
    factory = RequestFactory()
    request = factory.get("/accounts/admin-desk/")
    user = User(username="admin_user")
    request.user = user

    context = {
        "role_title": "Factory Admin Desk",
        "role_name": "admin_desk",
        "description": "Order inbox, verification, stock check, GST invoices, and dispatch.",
        "user": user,
        "active_nav": "orders",
    }

    html = render_to_string("accounts/role_placeholder.html", context, request=request)

    preview_path = BASE_DIR / "static" / "layout_preview.html"
    with open(preview_path, "w", encoding="utf-8") as f:
        # Use relative paths for direct browser viewing from static/
        static_html = html.replace('href="/static/', 'href="../static/').replace('src="/static/', 'src="../static/')
        f.write(static_html)

    print(f"Layout preview successfully generated at: {preview_path} ({len(html)} bytes)")


if __name__ == "__main__":
    verify_and_save_layout_preview()
