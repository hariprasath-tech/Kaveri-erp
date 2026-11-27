"""
Custom authentication backend for Kaveri Foods ERP.
Enables case-insensitive authentication via username OR registered email address.
Protects against timing attacks and account enumeration using valid dummy password hashing.
Fails safely on ambiguous duplicate email matches.
"""

from typing import Any
from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.hashers import check_password, make_password
from django.http import HttpRequest

UserModel = get_user_model()

# Precomputed valid encoded dummy password hash using default hasher to prevent timing attacks
# without incurring overhead of generating a new hash on each non-existent lookup.
DUMMY_PASSWORD_HASH = make_password("kaveri_auth_dummy_secret_not_real_user")


class EmailOrUsernameModelBackend(ModelBackend):
    """
    Allows operators to authenticate using either their case-insensitive username
    or their case-insensitive registered email address.
    Strictly verifies user active status and password hashes without security compromises.
    """

    def authenticate(
        self,
        request: HttpRequest | None = None,
        username: str | None = None,
        password: str | None = None,
        **kwargs: Any,
    ) -> Any:
        if username is None:
            username = kwargs.get(UserModel.USERNAME_FIELD)

        if not username or not password:
            return None

        clean_username = str(username).strip()

        try:
            # First check unique username (case-insensitive)
            user = UserModel.objects.filter(username__iexact=clean_username).first()

            if user is None:
                # Check registered email (case-insensitive)
                email_matches = list(
                    UserModel.objects.filter(email__iexact=clean_username)[:2]
                )
                if len(email_matches) == 1:
                    user = email_matches[0]
                elif len(email_matches) > 1:
                    # Ambiguous duplicate email: fail safely to prevent unauthorized collision
                    check_password(password, DUMMY_PASSWORD_HASH)
                    return None
        except Exception:
            return None

        if user is None:
            # Mitigate timing attacks by verifying password against valid dummy hash
            check_password(password, DUMMY_PASSWORD_HASH)
            return None

        if user.check_password(password) and self.user_can_authenticate(user):
            return user

        return None
