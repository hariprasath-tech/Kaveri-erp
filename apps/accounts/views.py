"""
Authentication and role landing views for Kaveri Foods ERP.
Includes registration, email OTP verification, and password recovery.
"""

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from apps.accounts.decorators import role_required
from apps.accounts.emails import (
    send_password_reset_otp_email,
    send_registration_otp_email,
)
from apps.accounts.forms import (
    ForgotPasswordRequestForm,
    KaveriLoginForm,
    KaveriRegistrationForm,
    OTPVerificationForm,
    SetNewPasswordForm,
)
from apps.accounts.models import EmailOTP

User = get_user_model()


def home_redirect(request):
    """Redirects authenticated users to their landing page, unauthenticated to login."""
    if request.user.is_authenticated:
        return redirect("accounts:landing")
    return redirect("accounts:login")


@require_http_methods(["GET", "POST"])
def login_view(request):
    """Login view with demo mode username hints and unverified status alerts."""
    if request.user.is_authenticated:
        return redirect("accounts:landing")

    if request.method == "POST":
        form = KaveriLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            next_url = request.GET.get("next") or "accounts:landing"
            return redirect(next_url)
    else:
        form = KaveriLoginForm(request)

    return render(
        request,
        "accounts/login.html",
        {
            "form": form,
            "demo_mode": getattr(settings, "DEMO_MODE", False),
        },
    )


@require_POST
def logout_view(request):
    """POST-only CSRF-protected logout view."""
    logout(request)
    return redirect("accounts:login")


# ==============================================================================
# Registration & Email OTP Verification Views
# ==============================================================================


@require_http_methods(["GET", "POST"])
def register_view(request):
    """
    Operator registration view. Creates unverified user and dispatches 6-digit OTP.
    """
    if request.user.is_authenticated:
        return redirect("accounts:landing")

    if request.method == "POST":
        form = KaveriRegistrationForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data["username"]
            email = form.cleaned_data["email"]
            password = form.cleaned_data["password"]

            # If an unverified user exists with the same username or email, update it
            unverified_user = User.objects.filter(
                username__iexact=username, is_active=False
            ).first()
            if not unverified_user:
                unverified_user = User.objects.filter(
                    email__iexact=email, is_active=False
                ).first()

            if unverified_user:
                user = unverified_user
                user.username = username
                user.email = email
                user.set_password(password)
                user.save()
            else:
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    is_active=False,
                )

            # Generate and dispatch 6-digit OTP
            _otp, raw_code = EmailOTP.create_for_purpose(
                email=email,
                purpose=EmailOTP.PURPOSE_REGISTRATION,
                user=user,
            )
            send_registration_otp_email(
                email=email,
                otp_code=raw_code,
                username=user.username,
            )

            # Persist session state for verification step
            request.session["verify_user_id"] = user.id
            request.session["verify_email"] = user.email

            messages.info(
                request,
                f"A 6-digit verification code has been sent to {email}.",
            )
            return redirect("accounts:verify_email_otp")
    else:
        form = KaveriRegistrationForm()

    return render(request, "accounts/register.html", {"form": form})


@require_http_methods(["GET", "POST"])
def verify_email_otp_view(request):
    """
    Verifies 6-digit registration OTP and activates the operator account.
    """
    email = request.session.get("verify_email")
    user_id = request.session.get("verify_user_id")

    if not email or not user_id:
        messages.error(
            request, "Verification session expired. Please register again."
        )
        return redirect("accounts:register")

    cooldown = EmailOTP.get_resend_cooldown_remaining(
        email, EmailOTP.PURPOSE_REGISTRATION
    )

    if request.method == "POST":
        form = OTPVerificationForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data["otp_code"]
            active_otp = (
                EmailOTP.objects.filter(
                    email__iexact=email,
                    purpose=EmailOTP.PURPOSE_REGISTRATION,
                    is_used=False,
                )
                .order_by("-created_at")
                .first()
            )

            if not active_otp:
                form.add_error(
                    "otp_code",
                    "No active verification code found. Please request a new code.",
                )
            else:
                success, error_msg = active_otp.verify(code)
                if success:
                    try:
                        user = User.objects.get(id=user_id)
                        user.is_active = True
                        user.save(update_fields=["is_active"])

                        # Cleanup session
                        request.session.pop("verify_email", None)
                        request.session.pop("verify_user_id", None)

                        messages.success(
                            request,
                            "Your email has been verified and your account is now active! Please sign in.",
                        )
                        return redirect("accounts:login")
                    except User.DoesNotExist:
                        form.add_error(
                            "otp_code", "User record not found. Please register again."
                        )
                else:
                    form.add_error("otp_code", error_msg)
    else:
        form = OTPVerificationForm()

    return render(
        request,
        "accounts/verify_email_otp.html",
        {
            "form": form,
            "email": email,
            "cooldown": cooldown,
        },
    )


@require_POST
def resend_email_otp_view(request):
    """
    Handles cooldown-guarded resend requests for registration OTP.
    """
    email = request.session.get("verify_email")
    user_id = request.session.get("verify_user_id")

    if not email or not user_id:
        messages.error(request, "Session expired. Please register again.")
        return redirect("accounts:register")

    cooldown = EmailOTP.get_resend_cooldown_remaining(
        email, EmailOTP.PURPOSE_REGISTRATION
    )
    if cooldown > 0:
        messages.error(
            request, f"Please wait {cooldown} seconds before requesting a new code."
        )
        return redirect("accounts:verify_email_otp")

    try:
        user = User.objects.get(id=user_id)
        _otp, raw_code = EmailOTP.create_for_purpose(
            email=email,
            purpose=EmailOTP.PURPOSE_REGISTRATION,
            user=user,
        )
        send_registration_otp_email(
            email=email,
            otp_code=raw_code,
            username=user.username,
        )
        messages.success(
            request, "A new verification code has been sent to your email."
        )
    except User.DoesNotExist:
        messages.error(request, "User record not found. Please register again.")
        return redirect("accounts:register")

    return redirect("accounts:verify_email_otp")


# ==============================================================================
# Forgot Password & Password Recovery Views
# ==============================================================================


@require_http_methods(["GET", "POST"])
def forgot_password_view(request):
    """
    Password reset request view with enumeration protection.
    """
    if request.user.is_authenticated:
        return redirect("accounts:landing")

    if request.method == "POST":
        form = ForgotPasswordRequestForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"]
            cooldown = EmailOTP.get_resend_cooldown_remaining(
                email, EmailOTP.PURPOSE_PASSWORD_RESET
            )

            user = User.objects.filter(email__iexact=email, is_active=True).first()
            if user and cooldown == 0:
                _otp, raw_code = EmailOTP.create_for_purpose(
                    email=email,
                    purpose=EmailOTP.PURPOSE_PASSWORD_RESET,
                    user=user,
                )
                send_password_reset_otp_email(
                    email=email,
                    otp_code=raw_code,
                    username=user.username,
                )

            # Store email in session regardless of whether user exists (prevents enumeration)
            request.session["reset_email"] = email

            messages.info(
                request,
                "If an account with this email exists, a 6-digit verification code has been sent.",
            )
            return redirect("accounts:verify_reset_otp")
    else:
        form = ForgotPasswordRequestForm()

    return render(request, "accounts/forgot_password.html", {"form": form})


@require_http_methods(["GET", "POST"])
def verify_reset_otp_view(request):
    """
    Verifies 6-digit password recovery OTP.
    """
    email = request.session.get("reset_email")
    if not email:
        messages.error(request, "Please enter your email to recover your password.")
        return redirect("accounts:forgot_password")

    cooldown = EmailOTP.get_resend_cooldown_remaining(
        email, EmailOTP.PURPOSE_PASSWORD_RESET
    )

    if request.method == "POST":
        form = OTPVerificationForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data["otp_code"]
            user = User.objects.filter(email__iexact=email, is_active=True).first()

            if not user:
                # Obscure whether account exists
                form.add_error(
                    "otp_code", "Invalid or expired verification code."
                )
            else:
                active_otp = (
                    EmailOTP.objects.filter(
                        email__iexact=email,
                        purpose=EmailOTP.PURPOSE_PASSWORD_RESET,
                        is_used=False,
                    )
                    .order_by("-created_at")
                    .first()
                )

                if not active_otp:
                    form.add_error(
                        "otp_code",
                        "No active verification code found. Please request a new code.",
                    )
                else:
                    success, error_msg = active_otp.verify(code)
                    if success:
                        # Authorize the password reset in session
                        request.session["reset_verified_email"] = email
                        request.session["reset_verified_user_id"] = user.id
                        return redirect("accounts:reset_password")
                    else:
                        form.add_error("otp_code", error_msg)
    else:
        form = OTPVerificationForm()

    return render(
        request,
        "accounts/verify_reset_otp.html",
        {
            "form": form,
            "email": email,
            "cooldown": cooldown,
        },
    )


@require_POST
def resend_reset_otp_view(request):
    """
    Handles cooldown-guarded resend requests for password reset OTP.
    """
    email = request.session.get("reset_email")
    if not email:
        messages.error(request, "Session expired. Please enter your email.")
        return redirect("accounts:forgot_password")

    cooldown = EmailOTP.get_resend_cooldown_remaining(
        email, EmailOTP.PURPOSE_PASSWORD_RESET
    )
    if cooldown > 0:
        messages.error(
            request, f"Please wait {cooldown} seconds before requesting a new code."
        )
        return redirect("accounts:verify_reset_otp")

    user = User.objects.filter(email__iexact=email, is_active=True).first()
    if user:
        _otp, raw_code = EmailOTP.create_for_purpose(
            email=email,
            purpose=EmailOTP.PURPOSE_PASSWORD_RESET,
            user=user,
        )
        send_password_reset_otp_email(
            email=email,
            otp_code=raw_code,
            username=user.username,
        )

    messages.success(
        request,
        "If an account with this email exists, a new verification code has been sent.",
    )
    return redirect("accounts:verify_reset_otp")


@require_http_methods(["GET", "POST"])
def reset_password_view(request):
    """
    Sets new password for the verified recovery session.
    """
    user_id = request.session.get("reset_verified_user_id")
    email = request.session.get("reset_verified_email")

    if not user_id or not email:
        messages.error(
            request,
            "Password reset authorization has expired. Please request a new code.",
        )
        return redirect("accounts:forgot_password")

    user = get_object_or_404(User, id=user_id, is_active=True)

    if request.method == "POST":
        form = SetNewPasswordForm(user=user, data=request.POST)
        if form.is_valid():
            new_password = form.cleaned_data["new_password"]
            user.set_password(new_password)
            user.save(update_fields=["password"])

            # Invalidate all prior password reset OTPs for this user
            EmailOTP.objects.filter(
                user=user,
                purpose=EmailOTP.PURPOSE_PASSWORD_RESET,
            ).update(is_used=True)

            # Clear recovery session state
            request.session.pop("reset_email", None)
            request.session.pop("reset_verified_email", None)
            request.session.pop("reset_verified_user_id", None)

            messages.success(
                request,
                "Your password has been successfully reset! Please sign in with your new credentials.",
            )
            return redirect("accounts:login")
    else:
        form = SetNewPasswordForm(user=user)

    return render(
        request,
        "accounts/reset_password.html",
        {"form": form, "username": user.username},
    )


# ==============================================================================
# Role Landing Views
# ==============================================================================


@login_required
def role_landing(request):
    """Dispatches the user to their designated role landing page."""
    user = request.user
    if user.is_superuser:
        return redirect("accounts:owner_landing")

    groups = set(user.groups.values_list("name", flat=True))
    if "owner" in groups:
        return redirect("accounts:owner_landing")
    elif "admin_desk" in groups:
        return redirect("accounts:admin_landing")
    elif "salesman" in groups:
        return redirect("accounts:salesman_landing")
    elif "production" in groups:
        return redirect("accounts:production_landing")
    elif "accountant" in groups:
        return redirect("accounts:accountant_landing")

    return redirect("accounts:owner_landing")


@role_required("salesman")
def salesman_landing(request):
    from apps.core.fixtures import get_salesman_preview_data
    from apps.masters.models import Customer, Product

    preview_data = get_salesman_preview_data()
    recent_customers = Customer.objects.filter(is_active=True).order_by("-created_at")[:5]
    catalog_count = Product.objects.filter(is_active=True).count()

    return render(
        request,
        "dashboard/salesman.html",
        {
            "role_title": "Salesman Portal",
            "role_name": "salesman",
            "active_nav": "sales",
            "preview_data": preview_data,
            "recent_customers": recent_customers,
            "catalog_count": catalog_count,
        },
    )


@role_required("admin_desk")
def admin_landing(request):
    from apps.core.fixtures import get_executive_preview_data
    from apps.inventory.models import StockMovement
    from apps.inventory.services import get_inventory_dashboard_metrics
    from apps.masters.models import Product

    inventory_metrics = get_inventory_dashboard_metrics()
    preview_data = get_executive_preview_data()
    total_products = Product.objects.filter(is_active=True).count()
    recent_movements = (
        StockMovement.objects.select_related("from_warehouse", "to_warehouse", "created_by")
        .order_by("-created_at")[:5]
    )

    return render(
        request,
        "dashboard/executive.html",
        {
            "role_title": "Factory Admin Desk",
            "role_name": "admin_desk",
            "active_nav": "orders",
            "inventory_metrics": inventory_metrics,
            "preview_data": preview_data,
            "total_products": total_products,
            "recent_movements": recent_movements,
        },
    )


@role_required("production")
def production_landing(request):
    from apps.core.fixtures import get_plant_supervisor_preview_data
    from apps.inventory.models import Batch, StockAlert

    preview_data = get_plant_supervisor_preview_data()
    active_batches = (
        Batch.objects.filter(status="ACTIVE")
        .select_related("product")
        .order_by("expiry_date")[:5]
    )
    active_batches_count = Batch.objects.filter(status="ACTIVE").count()
    recent_alerts = StockAlert.objects.filter(is_resolved=False).order_by("-created_at")[:5]
    active_alerts_count = StockAlert.objects.filter(is_resolved=False).count()

    return render(
        request,
        "dashboard/plant.html",
        {
            "role_title": "Production Supervisor Desk",
            "role_name": "production",
            "active_nav": "production",
            "preview_data": preview_data,
            "active_batches": active_batches,
            "active_batches_count": active_batches_count,
            "recent_alerts": recent_alerts,
            "active_alerts_count": active_alerts_count,
        },
    )


@role_required("accountant")
def accountant_landing(request):
    from apps.core.fixtures import get_financial_auditor_preview_data
    from apps.inventory.models import StockLedger
    from apps.inventory.services import get_inventory_dashboard_metrics

    preview_data = get_financial_auditor_preview_data()
    inventory_metrics = get_inventory_dashboard_metrics()
    ledger_count = StockLedger.objects.count()
    recent_ledger = (
        StockLedger.objects.select_related("product", "warehouse", "location")
        .order_by("-created_at")[:8]
    )

    return render(
        request,
        "dashboard/audit.html",
        {
            "role_title": "Accountant & Audit Portal",
            "role_name": "accountant",
            "active_nav": "finance",
            "preview_data": preview_data,
            "inventory_metrics": inventory_metrics,
            "ledger_count": ledger_count,
            "recent_ledger": recent_ledger,
        },
    )


@role_required("owner")
def owner_landing(request):
    from apps.core.fixtures import get_executive_preview_data
    from apps.inventory.models import StockMovement
    from apps.inventory.services import get_inventory_dashboard_metrics
    from apps.masters.models import Product

    inventory_metrics = get_inventory_dashboard_metrics()
    preview_data = get_executive_preview_data()
    total_products = Product.objects.filter(is_active=True).count()
    recent_movements = (
        StockMovement.objects.select_related("from_warehouse", "to_warehouse", "created_by")
        .order_by("-created_at")[:5]
    )

    return render(
        request,
        "dashboard/executive.html",
        {
            "role_title": "Factory Owner Executive Dashboard",
            "role_name": "owner",
            "active_nav": "dashboard",
            "inventory_metrics": inventory_metrics,
            "preview_data": preview_data,
            "total_products": total_products,
            "recent_movements": recent_movements,
        },
    )
