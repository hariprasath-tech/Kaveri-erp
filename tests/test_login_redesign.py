"""
Unit and integration tests for F1.2 Login Page Redesign and Authentication Flow.
"""

import pytest
from django.contrib.auth.models import Group, User
from django.test import Client

from apps.accounts.forms import KaveriLoginForm
from apps.accounts.groups import ensure_roles_exist


@pytest.mark.django_db
def test_login_form_field_attributes():
    """Verify input attributes: autocomplete, autofocus, ids, and styling classes."""
    form = KaveriLoginForm()
    username_widget = form.fields["username"].widget
    password_widget = form.fields["password"].widget

    assert username_widget.attrs["id"] == "id_username"
    assert username_widget.attrs["autocomplete"] == "username"
    assert username_widget.attrs["autofocus"] is True
    assert "border-emerald-700" in username_widget.attrs["class"]

    assert password_widget.attrs["id"] == "id_password"
    assert password_widget.attrs["autocomplete"] == "current-password"
    assert "border-emerald-700" in password_widget.attrs["class"]


@pytest.mark.django_db
def test_login_page_renders_split_screen_structure(client: Client):
    """Verify desktop two-column split screen and mobile structure."""
    response = client.get("/accounts/login/")
    assert response.status_code == 200
    html = response.content.decode()

    # Left Section: Brand & continuous manufacturing workflow
    assert "Kaveri Foods" in html
    assert "Order-to-Audit ERP" in html
    assert "Continuous Audit Workflow" in html
    assert "Batch BOM & Variance Engine" in html
    assert "Gapless GST Tax Invoicing" in html

    # Right Section: Login terminal card
    assert "Sign in to Terminal" in html
    assert 'name="username"' in html
    assert 'name="password"' in html
    assert 'id="id_username"' in html
    assert 'id="id_password"' in html

    # Password visibility toggle button
    assert 'aria-label="Show password"' in html or 'showPassword' in html
    assert "submitting" in html
    assert 'csrfmiddlewaretoken' in html


@pytest.mark.django_db
def test_login_invalid_credentials_shows_error(client: Client):
    """Submitting invalid credentials displays an alert banner without traceback."""
    response = client.post(
        "/accounts/login/",
        {"username": "nonexistent_operator", "password": "WrongPassword123"},
    )
    assert response.status_code == 200
    html = response.content.decode()
    assert "Authentication Failed" in html
    assert "Invalid username or password" in html
    assert 'role="alert"' in html


@pytest.mark.django_db
def test_login_successful_authentication_and_redirect(client: Client):
    """Valid credentials authenticate operator and redirect to landing or next URL."""
    ensure_roles_exist()
    user = User.objects.create_user(username="valid_admin", password="SecretPassword123")
    user.groups.add(Group.objects.get(name="admin_desk"))

    # Direct login
    response = client.post(
        "/accounts/login/",
        {"username": "valid_admin", "password": "SecretPassword123"},
        follow=False,
    )
    assert response.status_code == 302
    assert response.url == "/accounts/landing/"

    # Login with ?next= parameter
    client.logout()
    response_next = client.post(
        "/accounts/login/?next=/accounts/admin-desk/",
        {"username": "valid_admin", "password": "SecretPassword123"},
        follow=False,
    )
    assert response_next.status_code == 302
    assert response_next.url == "/accounts/admin-desk/"


@pytest.mark.django_db
def test_already_authenticated_user_redirected(client: Client):
    """Already authenticated user visiting /accounts/login/ is redirected to landing."""
    user = User.objects.create_user(username="already_logged_in", password="Password123")
    client.force_login(user)

    response = client.get("/accounts/login/")
    assert response.status_code == 302
    assert response.url == "/accounts/landing/"


@pytest.mark.django_db
def test_demo_credentials_removed_from_login_page(client: Client, settings):
    """Verify demo credentials, default password, and autofill buttons are removed from login."""
    settings.DEMO_MODE = True
    response_demo = client.get("/accounts/login/")
    content_demo = response_demo.content.decode()
    assert "Demo Credentials (Autofill)" not in content_demo
    assert "Default Password: Demo@1234" not in content_demo
    assert "Demo Active" not in content_demo
    assert "salesman_a" not in content_demo
    assert "admin_user" not in content_demo

    settings.DEMO_MODE = False
    response_prod = client.get("/accounts/login/")
    content_prod = response_prod.content.decode()
    assert "Demo Credentials (Autofill)" not in content_prod
    assert "Default Password: Demo@1234" not in content_prod
