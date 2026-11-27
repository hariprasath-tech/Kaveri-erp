"""
Views for Kaveri Foods ERP Voice & Chat Assistant API.
Provides role-scoped answers, ERP entity canonicalization,
and strict permission checks powered by DragonAIService.
"""

import json
from decimal import Decimal
from typing import Any

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods, require_POST

from apps.api.assistant.services.ai_gateway import DragonAIService
from apps.inventory.models import Warehouse
from apps.masters.models import Customer, Product


@login_required
@require_POST
def assistant_chat_view(request):
    """
    Processes natural language voice/text queries scoped by user role.
    Delegates to DragonAIService with strict server-side RBAC and read-only tools.
    """
    try:
        data = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)

    user = request.user
    message = (data.get("message") or "").strip()
    language = data.get("language") or "en-IN"
    session_id = data.get("session_id") or request.session.session_key or "default"
    client_ip = request.META.get("REMOTE_ADDR")

    if not message:
        return JsonResponse({"error": "Message parameter is required."}, status=400)

    # Delegate query to DragonAIService
    response = DragonAIService.process_query(
        user=user,
        message=message,
        language=language,
        session_id=session_id,
        client_ip=client_ip,
    )

    return JsonResponse(response)


@login_required
@require_http_methods(["GET"])
def assistant_lexicon_view(request):
    """
    Returns active database entities (products, customers, warehouses)
    for client-side speech recognition vocabulary biasing.
    """
    products = list(
        Product.objects.filter(is_active=True).values("code", "name", "category__name")[:50]
    )
    customers = list(Customer.objects.filter(is_active=True).values("code", "name")[:50])
    warehouses = list(Warehouse.objects.filter(is_active=True).values("code", "name"))

    return JsonResponse(
        {
            "products": products,
            "customers": customers,
            "warehouses": warehouses,
            "seller": "Kaveri Foods",
        }
    )
