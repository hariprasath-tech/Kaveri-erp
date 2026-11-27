"""
Models for accounts and authentication: Email OTPs for registration and password recovery.
"""

import secrets
from datetime import timedelta
from typing import ClassVar

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password, make_password
from django.db import models
from django.utils import timezone

User = get_user_model()


class EmailOTP(models.Model):
    """
    Cryptographically secure single-use OTP for email verification and password recovery.
    Stored as a salted hash to prevent exposure if database snapshots are inspected.
    """

    PURPOSE_REGISTRATION = "registration"
    PURPOSE_PASSWORD_RESET = "password_reset"
    PURPOSE_CHOICES: ClassVar[list[tuple[str, str]]] = [
        (PURPOSE_REGISTRATION, "Registration Verification"),
        (PURPOSE_PASSWORD_RESET, "Password Reset"),
    ]

    EXPIRY_MINUTES = 5
    RESEND_COOLDOWN_SECONDS = 60
    MAX_FAILED_ATTEMPTS = 5

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="email_otps",
        null=True,
        blank=True,
    )
    email = models.EmailField(db_index=True)
    otp_hash = models.CharField(max_length=128)
    purpose = models.CharField(max_length=32, choices=PURPOSE_CHOICES, db_index=True)
    failed_attempts = models.PositiveIntegerField(default=0)
    is_used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    class Meta:
        ordering = ["-created_at"]  # noqa: RUF012
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["email", "purpose", "is_used"]),
        ]

    def __str__(self):
        return f"EmailOTP({self.email}, {self.purpose}, used={self.is_used})"

    @classmethod
    def generate_otp_code(cls, length: int = 6) -> str:
        """Generate a cryptographically secure 6-digit numeric OTP."""
        digits = "0123456789"
        return "".join(secrets.choice(digits) for _ in range(length))

    @classmethod
    def get_resend_cooldown_remaining(cls, email: str, purpose: str) -> int:
        """
        Returns seconds remaining until resend is allowed (0 if allowed immediately).
        """
        now = timezone.now()
        latest = (
            cls.objects.filter(
                email__iexact=email,
                purpose=purpose,
            )
            .order_by("-created_at")
            .first()
        )

        if not latest:
            return 0

        elapsed = (now - latest.created_at).total_seconds()
        remaining = cls.RESEND_COOLDOWN_SECONDS - int(elapsed)
        return max(0, remaining)

    @classmethod
    def create_for_purpose(
        cls, email: str, purpose: str, user=None
    ) -> tuple["EmailOTP", str]:
        """
        Creates a new hashed OTP record with a 5-minute expiry.
        Invalidates any prior unused OTPs for the same email and purpose.
        Returns (otp_instance, raw_code).
        """
        now = timezone.now()
        # Invalidate previous unused OTPs for this email and purpose
        cls.objects.filter(
            email__iexact=email,
            purpose=purpose,
            is_used=False,
        ).update(is_used=True)

        raw_code = cls.generate_otp_code()
        otp_hash = make_password(raw_code)
        expires_at = now + timedelta(minutes=cls.EXPIRY_MINUTES)

        otp = cls.objects.create(
            user=user,
            email=email.lower().strip(),
            otp_hash=otp_hash,
            purpose=purpose,
            expires_at=expires_at,
        )
        return otp, raw_code

    def is_expired(self) -> bool:
        return timezone.now() > self.expires_at

    def is_locked(self) -> bool:
        return self.failed_attempts >= self.MAX_FAILED_ATTEMPTS

    def verify(self, code: str) -> tuple[bool, str]:
        """
        Verifies code against hash with lockout and expiry checks.
        Returns (is_valid, error_message).
        """
        if self.is_used:
            return False, "This verification code has already been used."

        if self.is_expired():
            return (
                False,
                "This verification code has expired. Please request a new code.",
            )

        if self.is_locked():
            return (
                False,
                "Too many failed attempts. This code is locked. Please request a new code.",
            )

        clean_code = str(code).strip()
        if not check_password(clean_code, self.otp_hash):
            self.failed_attempts += 1
            self.save(update_fields=["failed_attempts"])
            remaining = self.MAX_FAILED_ATTEMPTS - self.failed_attempts
            if remaining <= 0:
                return (
                    False,
                    "Too many failed attempts. This code has been locked. Please request a new code.",
                )
            return (
                False,
                f"Invalid verification code. {remaining} attempt(s) remaining.",
            )

        # Successful verification
        self.is_used = True
        self.save(update_fields=["is_used"])
        return True, ""
