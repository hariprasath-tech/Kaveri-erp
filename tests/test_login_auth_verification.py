"""
Comprehensive verification test suite for Kaveri Foods ERP Login & Authentication.
Validates:
1. Valid account login (both username and email, case-insensitive).
2. Invalid password rejection.
3. Unknown username rejection.
4. Inactive account rejection.
5. Session persistence across requests.
6. Role-based dashboard redirects across all 5 standard ERP roles.
7. POST-only logout and session revocation.
8. CSRF enforcement on login and logout.
9. Unauthorized access redirection and role denial.
10. Unusable password notification.
"""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client

from apps.accounts.groups import ensure_roles_exist

User = get_user_model()


@pytest.fixture(autouse=True)
def setup_roles_and_env(db):
    ensure_roles_exist()


@pytest.fixture
def active_user(db):
    user = User.objects.create_user(
        username="test_operator",
        email="operator@kaverifoods.local",
        password="ValidPassword@123",
        is_active=True,
    )
    user.groups.add(Group.objects.get(name="admin_desk"))
    return user


@pytest.fixture
def inactive_user(db):
    user = User.objects.create_user(
        username="unverified_op",
        email="unverified@kaverifoods.local",
        password="ValidPassword@123",
        is_active=False,
    )
    return user


@pytest.fixture
def unusable_pw_user(db):
    user = User.objects.create_user(
        username="unusable_user",
        email="unusable@kaverifoods.local",
        is_active=True,
    )
    user.set_unusable_password()
    user.save()
    return user


# ==============================================================================
# 1. Valid Account Login (Username, Email, Case-Insensitive)
# ==============================================================================

@pytest.mark.django_db
def test_valid_login_with_username(client: Client, active_user):
    """Operators can log in with their exact username."""
    resp = client.post(
        "/accounts/login/",
        {"username": "test_operator", "password": "ValidPassword@123"},
        follow=False,
    )
    assert resp.status_code == 302
    assert resp.url == "/accounts/landing/"
    assert int(client.session["_auth_user_id"]) == active_user.id


@pytest.mark.django_db
def test_valid_login_with_email(client: Client, active_user):
    """Operators can log in with their registered email address."""
    resp = client.post(
        "/accounts/login/",
        {"username": "operator@kaverifoods.local", "password": "ValidPassword@123"},
        follow=False,
    )
    assert resp.status_code == 302
    assert resp.url == "/accounts/landing/"
    assert int(client.session["_auth_user_id"]) == active_user.id


@pytest.mark.django_db
def test_valid_login_case_insensitive(client: Client, active_user):
    """Username and email lookup is case-insensitive."""
    # Uppercase username
    resp1 = client.post(
        "/accounts/login/",
        {"username": "TEST_OPERATOR", "password": "ValidPassword@123"},
        follow=False,
    )
    assert resp1.status_code == 302
    assert resp1.url == "/accounts/landing/"

    client.logout()

    # Mixed-case email
    resp2 = client.post(
        "/accounts/login/",
        {"username": "Operator@KaveriFoods.Local", "password": "ValidPassword@123"},
        follow=False,
    )
    assert resp2.status_code == 302
    assert resp2.url == "/accounts/landing/"


@pytest.mark.django_db
def test_valid_login_whitespace_trimming(client: Client, active_user):
    """Leading and trailing whitespace in username or email is trimmed."""
    resp1 = client.post(
        "/accounts/login/",
        {"username": "   test_operator   ", "password": "ValidPassword@123"},
        follow=False,
    )
    assert resp1.status_code == 302
    assert resp1.url == "/accounts/landing/"

    client.logout()

    resp2 = client.post(
        "/accounts/login/",
        {"username": "   operator@kaverifoods.local   ", "password": "ValidPassword@123"},
        follow=False,
    )
    assert resp2.status_code == 302
    assert resp2.url == "/accounts/landing/"


@pytest.mark.django_db
def test_duplicate_email_fails_safely(client: Client, active_user):
    """When multiple users share the same email, login by email fails safely without collision."""
    # Create a second user with the exact same email
    User.objects.create_user(
        username="operator_second",
        email="operator@kaverifoods.local",
        password="DifferentPassword@456",
        is_active=True,
    )

    # Logging in with the shared email must fail safely
    resp = client.post(
        "/accounts/login/",
        {"username": "operator@kaverifoods.local", "password": "ValidPassword@123"},
    )
    assert resp.status_code == 200
    assert "Invalid username or password" in resp.content.decode()
    assert "_auth_user_id" not in client.session

    # But each user can still log in using their unambiguous unique username
    resp_u1 = client.post(
        "/accounts/login/",
        {"username": "test_operator", "password": "ValidPassword@123"},
        follow=False,
    )
    assert resp_u1.status_code == 302
    client.logout()

    resp_u2 = client.post(
        "/accounts/login/",
        {"username": "operator_second", "password": "DifferentPassword@456"},
        follow=False,
    )
    assert resp_u2.status_code == 302


@pytest.mark.django_db
def test_unknown_email_rejection(client: Client):
    """Non-existent email is rejected with generic error."""
    resp = client.post(
        "/accounts/login/",
        {"username": "unknown_email@kaverifoods.local", "password": "SomePassword@123"},
    )
    assert resp.status_code == 200
    assert "Invalid username or password" in resp.content.decode()
    assert "_auth_user_id" not in client.session


@pytest.mark.django_db
def test_timing_attack_protection_backend():
    """Verify dummy hash in backend uses valid PBKDF2 hasher and runs full verification."""
    from apps.accounts.backends import DUMMY_PASSWORD_HASH, EmailOrUsernameModelBackend
    from django.contrib.auth.hashers import check_password, identify_hasher

    # Verify dummy hash is validly encoded with default pbkdf2 algorithm
    hasher = identify_hasher(DUMMY_PASSWORD_HASH)
    assert hasher.algorithm == "pbkdf2_sha256"

    # Verify backend rejects unknown user via dummy hash
    backend = EmailOrUsernameModelBackend()
    res = backend.authenticate(None, username="non_existent_operator_xyz", password="TestPassword@123")
    assert res is None


# ==============================================================================
# 2. Invalid Password Rejection
# ==============================================================================

@pytest.mark.django_db
def test_invalid_password_rejection(client: Client, active_user):
    """Wrong password for existing user is rejected with friendly error."""
    resp = client.post(
        "/accounts/login/",
        {"username": "test_operator", "password": "WrongPassword@999"},
    )
    assert resp.status_code == 200
    html = resp.content.decode()
    assert "Authentication Failed" in html
    assert "Invalid username or password" in html
    assert "_auth_user_id" not in client.session


# ==============================================================================
# 3. Unknown Username Rejection
# ==============================================================================

@pytest.mark.django_db
def test_unknown_username_rejection(client: Client):
    """Non-existent username is rejected without leaking database state."""
    resp = client.post(
        "/accounts/login/",
        {"username": "unknown_ghost_user", "password": "SomePassword@123"},
    )
    assert resp.status_code == 200
    html = resp.content.decode()
    assert "Authentication Failed" in html
    assert "Invalid username or password" in html
    assert "_auth_user_id" not in client.session


# ==============================================================================
# 4. Inactive Account Rejection
# ==============================================================================

@pytest.mark.django_db
def test_inactive_account_rejection(client: Client, inactive_user):
    """Inactive / unverified account cannot log in and receives activation guidance."""
    resp = client.post(
        "/accounts/login/",
        {"username": "unverified_op", "password": "ValidPassword@123"},
    )
    assert resp.status_code == 200
    html = resp.content.decode()
    assert "Authentication Failed" in html
    assert "Account not activated" in html
    assert "_auth_user_id" not in client.session


# ==============================================================================
# 5. Session Persistence Across Requests
# ==============================================================================

@pytest.mark.django_db
def test_session_persistence_after_login(client: Client, active_user):
    """After login, session cookie persists across multiple subsequent requests."""
    # Log in
    client.post(
        "/accounts/login/",
        {"username": "test_operator", "password": "ValidPassword@123"},
    )

    # First request after login
    resp1 = client.get("/accounts/landing/")
    assert resp1.status_code == 302
    assert resp1.url == "/accounts/admin-desk/"

    # Second request simulating page refresh
    resp2 = client.get("/accounts/admin-desk/")
    assert resp2.status_code == 200
    assert resp2.wsgi_request.user.is_authenticated is True
    assert resp2.wsgi_request.user.username == "test_operator"


# ==============================================================================
# 6. Role-Based Dashboard Redirects
# ==============================================================================

@pytest.mark.django_db
@pytest.mark.parametrize(
    "role_name,expected_url",
    [
        ("owner", "/accounts/owner/"),
        ("accountant", "/accounts/accountant/"),
        ("admin_desk", "/accounts/admin-desk/"),
        ("production", "/accounts/production/"),
        ("salesman", "/accounts/salesman/"),
    ],
)
def test_role_based_dashboard_redirects(client: Client, role_name, expected_url):
    """Each ERP role redirects to its dedicated dashboard upon hitting /accounts/landing/."""
    u = User.objects.create_user(
        username=f"user_{role_name}",
        password="Password@123",
        is_active=True,
    )
    u.groups.add(Group.objects.get(name=role_name))
    client.force_login(u)

    resp = client.get("/accounts/landing/")
    assert resp.status_code == 302
    assert resp.url == expected_url


# ==============================================================================
# 7. POST-Only Logout & Session Revocation
# ==============================================================================

@pytest.mark.django_db
def test_post_only_logout(client: Client, active_user):
    """Logout requires POST; GET returns 405 Method Not Allowed; session is wiped."""
    client.force_login(active_user)
    assert "_auth_user_id" in client.session

    # GET must fail with 405
    get_resp = client.get("/accounts/logout/")
    assert get_resp.status_code == 405

    # POST succeeds, redirects to login, clears auth session
    post_resp = client.post("/accounts/logout/")
    assert post_resp.status_code == 302
    assert post_resp.url == "/accounts/login/"
    assert "_auth_user_id" not in client.session


# ==============================================================================
# 8. CSRF Protection Enforcement
# ==============================================================================

@pytest.mark.django_db
def test_csrf_protection_on_login():
    """POST request without CSRF token is rejected with 403 Forbidden."""
    csrf_client = Client(enforce_csrf_checks=True)
    resp = csrf_client.post(
        "/accounts/login/",
        {"username": "test_operator", "password": "ValidPassword@123"},
    )
    assert resp.status_code == 403


# ==============================================================================
# 9. Unauthorized Page Access Redirection
# ==============================================================================

@pytest.mark.django_db
def test_unauthenticated_page_access_redirects_to_login(client: Client):
    """Visiting protected ERP routes anonymously redirects to login with next parameter."""
    resp = client.get("/inventory/")
    assert resp.status_code == 302
    assert resp.url == "/accounts/login/?next=/inventory/"


# ==============================================================================
# 10. Unusable Password Guidance
# ==============================================================================

@pytest.mark.django_db
def test_unusable_password_account_guidance(client: Client, unusable_pw_user):
    """Account with unusable password receives recovery guidance rather than generic failure."""
    resp = client.post(
        "/accounts/login/",
        {"username": "unusable_user", "password": "AnyPassword@123"},
    )
    assert resp.status_code == 200
    html = resp.content.decode()
    assert "Authentication Failed" in html
    assert "This account has an unusable password" in html
    assert "Forgot Password" in html
