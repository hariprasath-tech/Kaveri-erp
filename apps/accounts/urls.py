"""
Accounts URL routing for Kaveri Foods ERP.
Includes authentication, registration, OTP verification, password recovery, and role portals.
"""

from django.urls import path

from apps.accounts import views

app_name = "accounts"

urlpatterns = [
    # Core Authentication
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    # Registration & Email Verification
    path("register/", views.register_view, name="register"),
    path("register/verify-otp/", views.verify_email_otp_view, name="verify_email_otp"),
    path("register/resend-otp/", views.resend_email_otp_view, name="resend_email_otp"),
    # Password Recovery
    path("forgot-password/", views.forgot_password_view, name="forgot_password"),
    path(
        "forgot-password/verify-otp/",
        views.verify_reset_otp_view,
        name="verify_reset_otp",
    ),
    path(
        "forgot-password/resend-otp/",
        views.resend_reset_otp_view,
        name="resend_reset_otp",
    ),
    path("forgot-password/reset/", views.reset_password_view, name="reset_password"),
    # Role Landing Endpoints
    path("landing/", views.role_landing, name="landing"),
    path("salesman/", views.salesman_landing, name="salesman_landing"),
    path("admin-desk/", views.admin_landing, name="admin_landing"),
    path("production/", views.production_landing, name="production_landing"),
    path("accountant/", views.accountant_landing, name="accountant_landing"),
    path("owner/", views.owner_landing, name="owner_landing"),
]
