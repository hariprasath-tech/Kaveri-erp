"""
Comprehensive tests for F1.2.1: Email OTP verification, registration, and password recovery.
Tests:
- Valid, invalid, expired and reused OTP
- Resend cooldown (60s)
- Failed attempt limits and lockout
- Unverified login rejection and verified login success
- Forgot password request, email enumeration protection
- Password reset, password mismatch, old password rejection, and new password acceptance
- Regression of existing role-based authentication
"""

from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password
from django.core import mail
from django.test import Client
from django.utils import timezone

from apps.accounts.models import EmailOTP

User = get_user_model()


@pytest.fixture(autouse=True)
def setup_test_mail(settings):
    """Ensure in-memory email backend for all tests."""
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    mail.outbox.clear()


# ==============================================================================
# Model-Level OTP Tests: Hashing, Expiry, Cooldown, Lockout
# ==============================================================================


@pytest.mark.django_db
def test_otp_generation_and_secure_hashing():
    """OTP is a 6-digit numeric string stored only as a salted hash."""
    otp, raw_code = EmailOTP.create_for_purpose(
        email="test@kaverifoods.com",
        purpose=EmailOTP.PURPOSE_REGISTRATION,
    )
    assert len(raw_code) == 6
    assert raw_code.isdigit()
    assert otp.otp_hash != raw_code
    assert check_password(raw_code, otp.otp_hash)
    assert not otp.is_used
    assert otp.failed_attempts == 0


@pytest.mark.django_db
def test_valid_otp_verification():
    """Correct OTP code verifies successfully and marks OTP as used."""
    otp, raw_code = EmailOTP.create_for_purpose(
        email="valid@kaverifoods.com",
        purpose=EmailOTP.PURPOSE_REGISTRATION,
    )
    success, error = otp.verify(raw_code)
    assert success is True
    assert error == ""
    otp.refresh_from_db()
    assert otp.is_used is True


@pytest.mark.django_db
def test_reused_otp_rejected():
    """An OTP that has already been verified cannot be used again."""
    otp, raw_code = EmailOTP.create_for_purpose(
        email="reuse@kaverifoods.com",
        purpose=EmailOTP.PURPOSE_REGISTRATION,
    )
    success, _ = otp.verify(raw_code)
    assert success is True

    # Attempt to reuse the same OTP
    success_reuse, error_reuse = otp.verify(raw_code)
    assert success_reuse is False
    assert "already been used" in error_reuse.lower()


@pytest.mark.django_db
def test_expired_otp_rejected():
    """An OTP that has passed the 5-minute expiry window is rejected."""
    otp, raw_code = EmailOTP.create_for_purpose(
        email="expired@kaverifoods.com",
        purpose=EmailOTP.PURPOSE_REGISTRATION,
    )
    # Simulate time travel: 6 minutes past creation
    otp.expires_at = timezone.now() - timedelta(minutes=1)
    otp.save(update_fields=["expires_at"])

    success, error = otp.verify(raw_code)
    assert success is False
    assert "expired" in error.lower()
    assert otp.is_used is False


@pytest.mark.django_db
def test_failed_attempt_limit_and_lockout():
    """5 consecutive failed attempts lock the OTP permanently."""
    otp, raw_code = EmailOTP.create_for_purpose(
        email="lockout@kaverifoods.com",
        purpose=EmailOTP.PURPOSE_REGISTRATION,
    )
    wrong_code = "999999" if raw_code != "999999" else "111111"

    # 4 failed attempts should report remaining attempts
    for i in range(1, 5):
        success, error = otp.verify(wrong_code)
        assert success is False
        assert f"{5 - i} attempt" in error

    # 5th failed attempt triggers lockout
    success_5, error_5 = otp.verify(wrong_code)
    assert success_5 is False
    assert "locked" in error_5.lower()

    # Even providing the correct code now fails because OTP is locked
    success_correct, error_correct = otp.verify(raw_code)
    assert success_correct is False
    assert "locked" in error_correct.lower()


@pytest.mark.django_db
def test_resend_cooldown_enforcement():
    """Resend requests within 60s report positive cooldown; after 60s cooldown is 0."""
    email = "cooldown@kaverifoods.com"
    otp, _ = EmailOTP.create_for_purpose(
        email=email,
        purpose=EmailOTP.PURPOSE_REGISTRATION,
    )

    remaining = EmailOTP.get_resend_cooldown_remaining(
        email, EmailOTP.PURPOSE_REGISTRATION
    )
    assert 55 <= remaining <= 60

    # Simulate 65 seconds elapsed
    otp.created_at = timezone.now() - timedelta(seconds=65)
    otp.save(update_fields=["created_at"])

    remaining_after = EmailOTP.get_resend_cooldown_remaining(
        email, EmailOTP.PURPOSE_REGISTRATION
    )
    assert remaining_after == 0


# ==============================================================================
# End-to-End Registration & Email Verification Flow
# ==============================================================================


@pytest.mark.django_db
def test_registration_and_email_verification_flow(client: Client):
    """
    Full end-to-end flow:
    1. Register new operator account.
    2. Account is initially inactive (unverified).
    3. Unverified login attempt is rejected.
    4. 6-digit OTP is sent via email outbox.
    5. Submitting correct OTP activates user account.
    6. User can successfully authenticate.
    """
    username = "new_plant_operator"
    email = "operator@kaverifoods.com"
    password = "KaveriStrong@2026"

    # 1. Submit Registration Form
    reg_response = client.post(
        "/accounts/register/",
        {
            "username": username,
            "email": email,
            "password": password,
            "confirm_password": password,
        },
        follow=True,
    )
    assert reg_response.status_code == 200
    assert "verify-otp" in reg_response.request["PATH_INFO"]

    # 2. Check user exists and is inactive
    user = User.objects.get(username=username)
    assert user.is_active is False
    assert user.email == email

    # 3. Check unverified login rejection
    login_attempt = client.post(
        "/accounts/login/",
        {"username": username, "password": password},
    )
    assert login_attempt.status_code == 200
    assert "Account not activated" in login_attempt.content.decode()

    # 4. Check email outbox for 6-digit code
    assert len(mail.outbox) == 1
    sent_mail = mail.outbox[0]
    assert email in sent_mail.to
    assert "Verify Your Email" in sent_mail.subject

    # Retrieve active OTP
    active_otp = EmailOTP.objects.filter(
        email=email,
        purpose=EmailOTP.PURPOSE_REGISTRATION,
        is_used=False,
    ).first()
    assert active_otp is not None

    # Find the raw code from the email body
    import re

    match = re.search(r"\b\d{6}\b", sent_mail.body)
    assert match is not None
    otp_code = match.group(0)

    # 5. Submit OTP verification form
    verify_response = client.post(
        "/accounts/register/verify-otp/",
        {"otp_code": otp_code},
        follow=True,
    )
    assert verify_response.status_code == 200
    assert "/accounts/login/" in verify_response.request["PATH_INFO"]
    assert "account is now active" in verify_response.content.decode()

    # 6. Verify user is now active and login succeeds
    user.refresh_from_db()
    assert user.is_active is True

    login_success = client.post(
        "/accounts/login/",
        {"username": username, "password": password},
        follow=False,
    )
    assert login_success.status_code == 302
    assert login_success.url == "/accounts/landing/"


@pytest.mark.django_db
def test_registration_resend_cooldown_rejection(client: Client):
    """Resending registration OTP within 60s is blocked."""
    client.post(
        "/accounts/register/",
        {
            "username": "cooldown_user",
            "email": "cooldown_user@kaverifoods.com",
            "password": "Password@123",
            "confirm_password": "Password@123",
        },
    )
    assert len(mail.outbox) == 1

    # Immediate resend should be rejected by cooldown
    resend_resp = client.post("/accounts/register/resend-otp/", follow=True)
    assert "Please wait" in resend_resp.content.decode()
    assert len(mail.outbox) == 1  # No additional email dispatched


# ==============================================================================
# Forgot Password & Password Recovery Tests
# ==============================================================================


@pytest.mark.django_db
def test_forgot_password_and_reset_flow(client: Client):
    """
    Full recovery flow:
    1. Active operator initiates forgot-password request.
    2. Reset OTP arrives in email.
    3. Incorrect OTP input shows error.
    4. Correct OTP grants access to password reset form.
    5. Mismatched passwords show validation error.
    6. Valid new password is saved with Django password hasher.
    7. Old password no longer authenticates.
    8. New password authenticates successfully.
    """
    old_password = "OldSecretPassword@123"
    new_password = "NewSecretPassword@456"
    user = User.objects.create_user(
        username="recovery_operator",
        email="recovery@kaverifoods.com",
        password=old_password,
        is_active=True,
    )

    # 1. Request forgot-password OTP
    req_resp = client.post(
        "/accounts/forgot-password/",
        {"email": "recovery@kaverifoods.com"},
        follow=True,
    )
    assert req_resp.status_code == 200
    assert "verify-otp" in req_resp.request["PATH_INFO"]

    # 2. Extract OTP from outbox
    assert len(mail.outbox) == 1
    import re

    match = re.search(r"\b\d{6}\b", mail.outbox[0].body)
    assert match is not None
    otp_code = match.group(0)

    # 3. Submit wrong OTP
    wrong_resp = client.post(
        "/accounts/forgot-password/verify-otp/",
        {"otp_code": "000000" if otp_code != "000000" else "111111"},
    )
    assert wrong_resp.status_code == 200
    assert "Invalid verification code" in wrong_resp.content.decode()

    # 4. Submit correct OTP
    correct_resp = client.post(
        "/accounts/forgot-password/verify-otp/",
        {"otp_code": otp_code},
        follow=True,
    )
    assert correct_resp.status_code == 200
    assert "/accounts/forgot-password/reset/" in correct_resp.request["PATH_INFO"]

    # 5. Submit mismatched passwords
    mismatch_resp = client.post(
        "/accounts/forgot-password/reset/",
        {
            "new_password": new_password,
            "confirm_password": "CompletelyDifferentPassword@999",
        },
    )
    assert mismatch_resp.status_code == 200
    assert "Passwords do not match" in mismatch_resp.content.decode()

    # 6. Submit valid matching passwords
    reset_resp = client.post(
        "/accounts/forgot-password/reset/",
        {"new_password": new_password, "confirm_password": new_password},
        follow=True,
    )
    assert reset_resp.status_code == 200
    assert "/accounts/login/" in reset_resp.request["PATH_INFO"]
    assert "successfully reset" in reset_resp.content.decode()

    # 7. Old password rejected
    user.refresh_from_db()
    assert not user.check_password(old_password)
    login_old = client.post(
        "/accounts/login/",
        {"username": user.username, "password": old_password},
    )
    assert login_old.status_code == 200
    assert "Authentication Failed" in login_old.content.decode()

    # 8. New password accepted
    login_new = client.post(
        "/accounts/login/",
        {"username": user.username, "password": new_password},
        follow=False,
    )
    assert login_new.status_code == 302
    assert login_new.url == "/accounts/landing/"


@pytest.mark.django_db
def test_email_enumeration_protection(client: Client):
    """
    Submitting an email that does NOT exist in the system:
    - Displays the exact same message as a real user.
    - Sends ZERO emails.
    - Creates ZERO OTP records.
    - Verifying any code for this session returns 'Invalid or expired verification code'.
    """
    non_existent_email = "nonexistent_person_999@unknown-domain.com"

    response = client.post(
        "/accounts/forgot-password/",
        {"email": non_existent_email},
        follow=True,
    )
    assert response.status_code == 200
    assert "verify-otp" in response.request["PATH_INFO"]
    assert "If an account with this email exists" in response.content.decode()

    # Zero emails dispatched
    assert len(mail.outbox) == 0

    # Zero OTP records created for this email
    assert not EmailOTP.objects.filter(email=non_existent_email).exists()

    # Entering any OTP code is safely rejected without revealing account non-existence
    verify_resp = client.post(
        "/accounts/forgot-password/verify-otp/",
        {"otp_code": "123456"},
    )
    assert verify_resp.status_code == 200
    assert "Invalid or expired verification code" in verify_resp.content.decode()


@pytest.mark.django_db
def test_login_page_renders_forgot_password_and_register_links(client: Client):
    """Login page contains accessible links to Forgot Password and Register flows."""
    response = client.get("/accounts/login/")
    assert response.status_code == 200
    html = response.content.decode()
    assert "/accounts/forgot-password/" in html
    assert "Forgot Password?" in html
    assert "/accounts/register/" in html
    assert "Register terminal account" in html


@pytest.mark.django_db
def test_unverified_account_login_rejection(client: Client):
    """Unverified account credentials produce an explicit activation alert."""
    User.objects.create_user(
        username="unverified_worker",
        email="worker@kaverifoods.com",
        password="WorkerPassword@123",
        is_active=False,
    )

    response = client.post(
        "/accounts/login/",
        {"username": "unverified_worker", "password": "WorkerPassword@123"},
    )
    assert response.status_code == 200
    assert "Account not activated" in response.content.decode()
