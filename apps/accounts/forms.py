"""
Authentication forms for Kaveri Foods ERP.
Includes login, registration, email OTP verification, and password recovery forms.
"""

from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db.models import Q

User = get_user_model()


class KaveriLoginForm(AuthenticationForm):
    """
    Operator terminal authentication form with strict unverified account detection.
    """

    username = forms.CharField(
        widget=forms.TextInput(
            attrs={
                "id": "id_username",
                "class": "w-full h-[52px] rounded-xl border border-white/20 bg-[#04120c]/70 text-white pl-12 pr-4 text-base placeholder:text-emerald-200/50 focus:border-emerald-700 focus:outline-none focus:ring-1 focus:ring-emerald-700 transition-colors auth-input-with-icon",
                "placeholder": "Enter username",
                "autocomplete": "username",
                "autofocus": True,
            }
        )
    )
    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "id": "id_password",
                "class": "w-full h-[52px] rounded-xl border border-white/20 bg-[#04120c]/70 text-white pl-12 pr-12 text-base placeholder:text-emerald-200/50 focus:border-emerald-700 focus:outline-none focus:ring-1 focus:ring-emerald-700 transition-colors auth-input-with-icon",
                "placeholder": "Enter password",
                "autocomplete": "current-password",
            }
        )
    )

    def clean(self):
        username = self.cleaned_data.get("username")
        password = self.cleaned_data.get("password")

        if username is not None and password:
            username_clean = str(username).strip()
            self.user_cache = authenticate(
                self.request, username=username_clean, password=password
            )
            if self.user_cache is None:
                # Check candidate account status: unverified/inactive or unusable password
                try:
                    candidate = User.objects.filter(
                        username__iexact=username_clean
                    ).first()
                    if candidate is None:
                        email_candidates = list(
                            User.objects.filter(email__iexact=username_clean)[:2]
                        )
                        if len(email_candidates) == 1:
                            candidate = email_candidates[0]
                        elif len(email_candidates) > 1:
                            # Ambiguous duplicate email: fail safely without leaking account state
                            candidate = None

                    if candidate:
                        if not candidate.is_active:
                            raise ValidationError(
                                "Account not activated. Please verify your email before logging in.",
                                code="unverified_account",
                            )
                        if not candidate.has_usable_password():
                            raise ValidationError(
                                "This account has an unusable password. Please use 'Forgot Password?' below to establish your password via email OTP.",
                                code="unusable_password",
                            )
                except ValidationError:
                    raise
                except Exception:
                    pass

                raise ValidationError(
                    "Invalid username or password. Please verify your credentials and try again.",
                    code="invalid_login",
                )
            else:
                self.confirm_login_allowed(self.user_cache)

        return self.cleaned_data


class KaveriRegistrationForm(forms.Form):
    """
    Operator registration form with client/server validation and unique email enforcement.
    """

    username = forms.CharField(
        max_length=150,
        min_length=3,
        widget=forms.TextInput(
            attrs={
                "id": "id_reg_username",
                "class": "w-full rounded-md border border-line bg-surface pl-10 pr-3.5 py-2.5 text-sm text-ink placeholder:text-ink-muted/60 focus:border-emerald-700 focus:outline-none focus:ring-1 focus:ring-emerald-700 transition-colors",
                "placeholder": "Choose a username",
                "autocomplete": "username",
                "autofocus": True,
            }
        ),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(
            attrs={
                "id": "id_reg_email",
                "class": "w-full rounded-md border border-line bg-surface pl-10 pr-3.5 py-2.5 text-sm text-ink placeholder:text-ink-muted/60 focus:border-emerald-700 focus:outline-none focus:ring-1 focus:ring-emerald-700 transition-colors",
                "placeholder": "operator@company.com",
                "autocomplete": "email",
            }
        )
    )
    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "id": "id_reg_password",
                "class": "w-full rounded-md border border-line bg-surface pl-10 pr-10 py-2.5 text-sm text-ink placeholder:text-ink-muted/60 focus:border-emerald-700 focus:outline-none focus:ring-1 focus:ring-emerald-700 transition-colors",
                "placeholder": "Create a strong password",
                "autocomplete": "new-password",
            }
        )
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "id": "id_reg_confirm_password",
                "class": "w-full rounded-md border border-line bg-surface pl-10 pr-10 py-2.5 text-sm text-ink placeholder:text-ink-muted/60 focus:border-emerald-700 focus:outline-none focus:ring-1 focus:ring-emerald-700 transition-colors",
                "placeholder": "Confirm your password",
                "autocomplete": "new-password",
            }
        )
    )

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if not username.replace("_", "").isalnum():
            raise ValidationError(
                "Username may only contain letters, numbers, and underscores."
            )
        # Check active users
        if User.objects.filter(username__iexact=username, is_active=True).exists():
            raise ValidationError("A user with this username already exists.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email, is_active=True).exists():
            raise ValidationError("A user with this email address already exists.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password and confirm_password:
            if password != confirm_password:
                self.add_error("confirm_password", "Passwords do not match.")
            else:
                validate_password(password)

        return cleaned_data


class ForgotPasswordRequestForm(forms.Form):
    """
    Password recovery email form.
    """

    email = forms.EmailField(
        widget=forms.EmailInput(
            attrs={
                "id": "id_forgot_email",
                "class": "w-full rounded-xl border border-white/20 bg-[#04120c]/65 text-white pl-11 pr-3.5 py-2.5 text-sm placeholder:text-emerald-200/50 focus:border-emerald-400 focus:bg-[#04120c]/90 focus:outline-none focus:ring-2 focus:ring-emerald-400/25 transition-all auth-input-with-icon",
                "placeholder": "Enter your registered email address",
                "autocomplete": "email",
                "autofocus": True,
            }
        )
    )

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()


class OTPVerificationForm(forms.Form):
    """
    6-digit numeric OTP entry form with strict validation.
    """

    otp_code = forms.CharField(
        max_length=6,
        min_length=6,
        widget=forms.TextInput(
            attrs={
                "id": "id_otp_code",
                "class": "w-full font-mono font-bold tracking-[0.5em] text-center text-xl rounded-md border border-line bg-surface py-3 text-ink placeholder:text-ink-muted/40 focus:border-emerald-700 focus:outline-none focus:ring-1 focus:ring-emerald-700 transition-colors",
                "placeholder": "000000",
                "inputmode": "numeric",
                "pattern": "[0-9]{6}",
                "maxlength": "6",
                "autocomplete": "one-time-code",
                "autofocus": True,
            }
        ),
    )

    def clean_otp_code(self):
        code = self.cleaned_data["otp_code"].strip()
        if not (code.isdigit() and len(code) == 6):
            raise ValidationError("Please enter a valid 6-digit numeric verification code.")
        return code


class SetNewPasswordForm(forms.Form):
    """
    New password selection form during recovery flow.
    """

    new_password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "id": "id_new_password",
                "class": "w-full rounded-xl border border-white/20 bg-[#04120c]/65 text-white pl-11 pr-10 py-2.5 text-sm placeholder:text-emerald-200/50 focus:border-emerald-400 focus:bg-[#04120c]/90 focus:outline-none focus:ring-2 focus:ring-emerald-400/25 transition-all auth-input-with-icon",
                "placeholder": "Enter your new password",
                "autocomplete": "new-password",
                "autofocus": True,
            }
        )
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "id": "id_confirm_password",
                "class": "w-full rounded-xl border border-white/20 bg-[#04120c]/65 text-white pl-11 pr-10 py-2.5 text-sm placeholder:text-emerald-200/50 focus:border-emerald-400 focus:bg-[#04120c]/90 focus:outline-none focus:ring-2 focus:ring-emerald-400/25 transition-all auth-input-with-icon",
                "placeholder": "Confirm your new password",
                "autocomplete": "new-password",
            }
        )
    )

    def __init__(self, user=None, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        new_password = cleaned_data.get("new_password")
        confirm_password = cleaned_data.get("confirm_password")

        if new_password and confirm_password:
            if new_password != confirm_password:
                self.add_error("confirm_password", "Passwords do not match.")
            else:
                validate_password(new_password, user=self.user)

        return cleaned_data
