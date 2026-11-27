"""
Render and verify Kaveri Foods ERP F1.2 & F1.2.1 Authentication & Recovery Pages.
Saves rendered HTML previews for visual verification across desktop and mobile.
"""

import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django

django.setup()

from django.template.loader import render_to_string
from django.test import Client, RequestFactory

from apps.accounts.forms import (
    ForgotPasswordRequestForm,
    KaveriLoginForm,
    KaveriRegistrationForm,
    OTPVerificationForm,
    SetNewPasswordForm,
)


def write_preview(filename: str, html: str):
    path = BASE_DIR / "static" / filename
    static_html = html.replace('href="/static/', 'href="../static/').replace(
        'src="/static/', 'src="../static/'
    )
    with open(path, "w", encoding="utf-8") as f:
        f.write(static_html)
    print(f"Preview saved: {path} ({len(html)} bytes)")


def generate_all_auth_previews():
    factory = RequestFactory()

    demo_users = [
        {"role": "Salesman A", "username": "salesman_a"},
        {"role": "Salesman B", "username": "salesman_b"},
        {"role": "Admin", "username": "admin_user"},
        {"role": "Production", "username": "production"},
        {"role": "Accountant", "username": "accountant"},
        {"role": "Owner", "username": "owner"},
    ]

    # 1. Normal Login Preview
    req_login = factory.get("/accounts/login/")
    html_login = render_to_string(
        "accounts/login.html",
        {
            "form": KaveriLoginForm(),
            "demo_mode": True,
            "demo_users": demo_users,
        },
        request=req_login,
    )
    write_preview("login_preview.html", html_login)

    # 2. Invalid Credentials Login Preview
    client = Client(headers={"host": "localhost"})
    resp_err = client.post(
        "/accounts/login/", {"username": "wrong_user", "password": "BadPassword"}
    )
    write_preview("login_error_preview.html", resp_err.content.decode())

    # 3. Registration Page Preview
    req_reg = factory.get("/accounts/register/")
    html_reg = render_to_string(
        "accounts/register.html",
        {"form": KaveriRegistrationForm()},
        request=req_reg,
    )
    write_preview("register_preview.html", html_reg)

    # 4. Verify Email OTP Preview
    req_verify = factory.get("/accounts/register/verify-otp/")
    html_verify = render_to_string(
        "accounts/verify_email_otp.html",
        {
            "form": OTPVerificationForm(),
            "email": "operator.murukku@kaverifoods.com",
            "cooldown": 48,
        },
        request=req_verify,
    )
    write_preview("verify_email_otp_preview.html", html_verify)

    # 5. Forgot Password Preview
    req_forgot = factory.get("/accounts/forgot-password/")
    html_forgot = render_to_string(
        "accounts/forgot_password.html",
        {"form": ForgotPasswordRequestForm()},
        request=req_forgot,
    )
    write_preview("forgot_password_preview.html", html_forgot)

    # 6. Verify Reset OTP Preview
    req_reset_otp = factory.get("/accounts/forgot-password/verify-otp/")
    html_reset_otp = render_to_string(
        "accounts/verify_reset_otp.html",
        {
            "form": OTPVerificationForm(),
            "email": "supervisor@kaverifoods.com",
            "cooldown": 35,
        },
        request=req_reset_otp,
    )
    write_preview("verify_reset_otp_preview.html", html_reset_otp)

    # 7. Set New Password Preview
    req_reset_pw = factory.get("/accounts/forgot-password/reset/")
    html_reset_pw = render_to_string(
        "accounts/reset_password.html",
        {
            "form": SetNewPasswordForm(),
            "username": "supervisor_plant1",
        },
        request=req_reset_pw,
    )
    write_preview("reset_password_preview.html", html_reset_pw)


if __name__ == "__main__":
    generate_all_auth_previews()
