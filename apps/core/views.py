"""
Core views: Healthz endpoint and Styleguide view.
"""

import os
from django.conf import settings
from django.db import DatabaseError, connection
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET


@require_GET
def healthz(request):
    """
    Lightweight healthcheck endpoint.
    Performs a database connectivity check and returns HTTP 200 on success,
    or HTTP 503 if the database is unreachable.
    Never exposes passwords, connection strings, or internal traces.
    """
    try:
        connection.ensure_connection()
        return JsonResponse(
            {"status": "ok", "service": "kaveri-foods-erp", "db": "healthy"}, status=200
        )
    except (DatabaseError, Exception):  # noqa: BLE001
        return JsonResponse(
            {"status": "error", "service": "kaveri-foods-erp", "db": "unavailable"},
            status=503,
        )


@require_GET
def service_worker_view(request):
    """Serve sw.js with proper javascript content-type."""
    sw_path = os.path.join(settings.BASE_DIR, "static", "sw.js")
    if os.path.exists(sw_path):
        return FileResponse(open(sw_path, "rb"), content_type="application/javascript")
    raise Http404("Service worker not found")



def styleguide_view(request):
    """Renders the comprehensive component library styleguide."""
    return render(
        request,
        "styleguide.html",
        {
            "title": "Styleguide - Kaveri Foods ERP",
        },
    )


def settings_view(request):
    """
    Renders the ERP Application Settings interface,
    including Hey Dragon AI Assistant ON/OFF configuration,
    display preferences, and system diagnostics.
    """
    return render(
        request,
        "settings/settings.html",
        {
            "title": "System Settings — Kaveri Foods ERP",
            "active_nav": "settings",
        },
    )


def offline_view(request):
    """Renders the offline fallback shell for PWA when disconnected."""
    return render(request, "offline.html")
