"""
Unit and integration tests for apps.accounts.
Tests role creation, demo users, login, POST-only logout, and role access decorators.
"""

import pytest
from django.contrib.auth.models import Group, User
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from django.test import RequestFactory

from apps.accounts.decorators import role_required
from apps.accounts.groups import ROLES, ensure_roles_exist


@pytest.mark.django_db
def test_ensure_roles_exist_idempotent():
    """Ensures that all 5 ERP groups are created and running twice creates no duplicates."""
    groups_1 = ensure_roles_exist()
    assert len(groups_1) == 5
    for role in ROLES:
        assert Group.objects.filter(name=role).exists()

    # Run second time - counts must remain identical
    groups_2 = ensure_roles_exist()
    assert len(groups_2) == 5
    assert Group.objects.filter(name__in=ROLES).count() == 5


@pytest.mark.django_db
def test_create_demo_users_command(settings):
    """Verifies that create_demo_users creates all 6 demo accounts with roles."""
    settings.DEMO_MODE = True
    call_command("create_demo_users")

    expected_users = [
        ("salesman_a", "salesman"),
        ("salesman_b", "salesman"),
        ("admin_user", "admin_desk"),
        ("production", "production"),
        ("accountant", "accountant"),
        ("owner", "owner"),
    ]

    for username, role in expected_users:
        user = User.objects.get(username=username)
        assert user.check_password("Demo@1234")
        assert user.groups.filter(name=role).exists()

    # Rerun idempotency check
    call_command("create_demo_users")
    assert User.objects.filter(username__in=[u[0] for u in expected_users]).count() == 6


@pytest.mark.django_db
def test_create_demo_users_disabled_in_production(settings):
    """When DEMO_MODE is False, command does not create demo users without --force."""
    settings.DEMO_MODE = False
    User.objects.all().delete()
    call_command("create_demo_users")
    assert User.objects.filter(username="salesman_a").count() == 0


@pytest.mark.django_db
def test_post_only_logout(client):
    """Logout requires POST; GET returns 405 Method Not Allowed."""
    # GET request must fail
    response_get = client.get("/accounts/logout/")
    assert response_get.status_code == 405

    # POST request succeeds
    response_post = client.post("/accounts/logout/")
    assert response_post.status_code == 302
    assert response_post.url == "/accounts/login/"


@pytest.mark.django_db
def test_role_required_decorator_access():
    """Authorized role user can access decorated view."""

    @role_required("admin_desk")
    def sample_view(request):
        from django.http import HttpResponse

        return HttpResponse("Allowed")

    factory = RequestFactory()

    # 1. User with admin_desk role
    ensure_roles_exist()
    user = User.objects.create_user(username="test_admin")
    user.groups.add(Group.objects.get(name="admin_desk"))

    req = factory.get("/test/")
    req.user = user
    resp = sample_view(req)
    assert resp.status_code == 200
    assert resp.content.decode() == "Allowed"


@pytest.mark.django_db
def test_role_required_decorator_denial():
    """User with wrong role raises 403 PermissionDenied."""

    @role_required("admin_desk")
    def sample_view(request):
        from django.http import HttpResponse

        return HttpResponse("Allowed")

    factory = RequestFactory()
    ensure_roles_exist()

    # User with salesman role attempting to access admin_desk
    user = User.objects.create_user(username="test_salesman")
    user.groups.add(Group.objects.get(name="salesman"))

    req = factory.get("/test/")
    req.user = user

    with pytest.raises(PermissionDenied):
        sample_view(req)
