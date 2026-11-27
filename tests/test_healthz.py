"""
Integration test for the /healthz endpoint.
Verifies HTTP 200 when database is healthy and 503 when database is unreachable.
"""

from unittest.mock import patch

import pytest
from django.db import DatabaseError


@pytest.mark.django_db
def test_healthz_healthy(client):
    """When PostgreSQL is healthy, /healthz returns 200 with JSON status."""
    response = client.get("/healthz")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["db"] == "healthy"
    assert data["service"] == "kaveri-foods-erp"


@pytest.mark.django_db
def test_healthz_unhealthy(client):
    """When database connection fails, /healthz returns 503 without leaking secrets."""
    with patch(
        "django.db.connection.ensure_connection",
        side_effect=DatabaseError("Connection refused"),
    ):
        response = client.get("/healthz")
        assert response.status_code == 503
        data = response.json()
        assert data["status"] == "error"
        assert data["db"] == "unavailable"
        # Verify no credentials leaked
        assert "password" not in response.content.decode().lower()
        assert "postgres://" not in response.content.decode().lower()
