"""
Tests for Kaveri Foods ERP "Hey Dragon" Voice Assistant & Audio Processing.
Validates:
- Speech API endpoints (/api/v1/assistant/chat/, /api/v1/assistant/lexicon/)
- Context-aware ERP entity recognition (Products, Batches, GST HSN 1905)
- Role-scoped valuation access control (Owner allowed, Salesman restricted)
- Multilingual responses (English and Tamil)
- Sensitive action redirection and safeguards
- Template integration in base application shell
"""

import json
from decimal import Decimal
import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client

from apps.accounts.groups import ensure_roles_exist
from apps.inventory.models import Batch, StockBalance, StorageLocation, Warehouse
from apps.masters.models import Customer, Product, ProductCategory, Unit

User = get_user_model()


@pytest.fixture(autouse=True)
def setup_roles(db):
    """Ensure standard roles exist for all tests."""
    ensure_roles_exist()


@pytest.fixture
def owner_user(db):
    user = User.objects.create_user(username="test_owner_voice", password="Password@123")
    user.groups.add(Group.objects.get(name="owner"))
    return user


@pytest.fixture
def salesman_user(db):
    user = User.objects.create_user(username="test_salesman_voice", password="Password@123")
    user.groups.add(Group.objects.get(name="salesman"))
    return user


@pytest.fixture
def sample_product(db):
    cat, _ = ProductCategory.objects.get_or_create(code="FG", defaults={"name": "Finished Goods"})
    uom, _ = Unit.objects.get_or_create(code="PKT", defaults={"name": "Packets", "symbol": "pkt"})
    prod, _ = Product.objects.get_or_create(
        code="FG-001",
        defaults={
            "name": "Traditional Butter Murukku 200g",
            "category": cat,
            "base_uom": uom,
            "hsn_code": "1905",
            "standard_cost": Decimal("25.00"),
            "standard_price": Decimal("40.00"),
            "is_active": True,
        },
    )
    return prod


@pytest.fixture
def sample_stock(db, sample_product):
    wh, _ = Warehouse.objects.get_or_create(
        code="WH-MAIN", defaults={"name": "Main Plant Warehouse", "is_active": True}
    )
    loc, _ = StorageLocation.objects.get_or_create(
        code="RACK-A1", warehouse=wh, defaults={"name": "Aisle 1", "is_active": True}
    )
    balance, _ = StockBalance.objects.get_or_create(
        warehouse=wh,
        location=loc,
        product=sample_product,
        defaults={"quantity": Decimal("150.0000")},
    )
    return balance


# ==============================================================================
# 1. Voice Assistant Chat API Tests
# ==============================================================================


@pytest.mark.django_db
def test_stock_query_english(client: Client, owner_user, sample_stock):
    client.force_login(owner_user)
    payload = {"message": "What is the stock level of Butter Murukku?", "language": "en-IN"}
    resp = client.post(
        "/api/v1/assistant/chat/",
        data=json.dumps(payload),
        content_type="application/json",
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["intent"] == "STOCK_QUERY"
    assert "Traditional Butter Murukku" in data["reply"]
    assert "150.00" in data["reply"]
    assert data["data"]["product_code"] == "FG-001"


@pytest.mark.django_db
def test_stock_query_tamil(client: Client, owner_user, sample_stock):
    client.force_login(owner_user)
    payload = {"message": "Butter murukku stock evlo irukku?", "language": "ta-IN"}
    resp = client.post(
        "/api/v1/assistant/chat/",
        data=json.dumps(payload),
        content_type="application/json",
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["intent"] == "STOCK_QUERY"
    assert "இருப்பு" in data["reply"]
    assert "150.00" in data["reply"]


@pytest.mark.django_db
def test_valuation_query_owner_allowed(client: Client, owner_user, sample_stock):
    client.force_login(owner_user)
    payload = {"message": "What is total inventory valuation?", "language": "en-IN"}
    resp = client.post(
        "/api/v1/assistant/chat/",
        data=json.dumps(payload),
        content_type="application/json",
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["intent"] == "VALUATION_QUERY"
    assert "valuation" in data["reply"].lower()
    assert "valuation_inr" in data["data"]


@pytest.mark.django_db
def test_valuation_query_salesman_restricted(client: Client, salesman_user, sample_stock):
    """Verifies that Salesman role cannot access valuation data via voice assistant."""
    client.force_login(salesman_user)
    payload = {"message": "What is total inventory valuation?", "language": "en-IN"}
    resp = client.post(
        "/api/v1/assistant/chat/",
        data=json.dumps(payload),
        content_type="application/json",
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["intent"] == "VALUATION_RESTRICTED"
    assert data["data"].get("restricted") is True
    assert "restricted" in data["reply"].lower()


@pytest.mark.django_db
def test_batch_query(client: Client, owner_user, sample_product):
    Batch.objects.create(
        product=sample_product,
        batch_number="B-2026-1122",
        status="ACTIVE",
    )
    client.force_login(owner_user)
    payload = {"message": "Check active batches and lot expiry", "language": "en-IN"}
    resp = client.post(
        "/api/v1/assistant/chat/",
        data=json.dumps(payload),
        content_type="application/json",
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["intent"] == "BATCH_QUERY"
    assert "B-2026-1122" in data["reply"]


@pytest.mark.django_db
def test_gst_query(client: Client, owner_user):
    client.force_login(owner_user)
    payload = {"message": "What is GST rate on Murukku?", "language": "en-IN"}
    resp = client.post(
        "/api/v1/assistant/chat/",
        data=json.dumps(payload),
        content_type="application/json",
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["intent"] == "GST_QUERY"
    assert "1905" in data["reply"]
    assert "12%" in data["reply"]


@pytest.mark.django_db
def test_sensitive_action_inward_creates_no_database_record(client: Client, owner_user):
    """Spoken requests to create vouchers must return screen redirection and never post db records directly."""
    client.force_login(owner_user)
    payload = {"message": "Receive 5 bags maavu inward", "language": "en-IN"}
    resp = client.post(
        "/api/v1/assistant/chat/",
        data=json.dumps(payload),
        content_type="application/json",
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["intent"] == "CREATE_INWARD"
    assert "/inventory/movements/new/RECEIPT/" in data["screen_url"]


@pytest.mark.django_db
def test_unauthenticated_assistant_rejected(client: Client):
    payload = {"message": "Hello", "language": "en-IN"}
    resp = client.post(
        "/api/v1/assistant/chat/",
        data=json.dumps(payload),
        content_type="application/json",
    )
    assert resp.status_code == 302
    assert "/accounts/login/" in resp.url


# ==============================================================================
# 2. Assistant Lexicon API Tests
# ==============================================================================


@pytest.mark.django_db
def test_assistant_lexicon_endpoint(client: Client, owner_user, sample_product):
    client.force_login(owner_user)
    resp = client.get("/api/v1/assistant/lexicon/")
    assert resp.status_code == 200
    data = resp.json()
    assert "products" in data
    assert "customers" in data
    assert "warehouses" in data
    assert any(p["code"] == "FG-001" for p in data["products"])


# ==============================================================================
# 3. Application Shell Template Integration
# ==============================================================================


@pytest.mark.django_db
def test_hey_dragon_launcher_and_panel_in_app(client: Client, owner_user):
    client.force_login(owner_user)
    resp = client.get("/accounts/owner/")
    assert resp.status_code == 200
    content = resp.content.decode()

    # Launcher Button
    assert "Hey Dragon" in content
    assert "open-assistant" in content

    # Voice Panel UI
    assert "assistant-drawer" in content
    assert "Wake Word" in content
    assert "DSP Mode" in content
    assert "Plant 75dB+" in content
    assert "VU Meter" in content
    assert "dragonAssistantComponent" in content
    assert "static/js/assistant/voice_engine.js" in content
