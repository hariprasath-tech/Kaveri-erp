"""
Email delivery services for Kaveri Foods ERP authentication flows.
"""

import logging

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def send_registration_otp_email(email: str, otp_code: str, username: str = "") -> bool:
    """
    Sends 6-digit registration activation OTP to user's registered email.
    """
    subject = "[Kaveri Foods ERP] Verify Your Email Address"
    greeting_name = username or email.split("@")[0]
    plain_message = f"""Hello {greeting_name},

Thank you for registering with Kaveri Foods Order-to-Audit ERP.

Your 6-digit email verification code is:

    {otp_code}

This verification code expires in 5 minutes.
For your security, never share this code with anyone.

If you did not initiate this request, please disregard this email.

Kaveri Foods ERP Security Team
Centre for Digital Infrastructure, NIT Tiruchirappalli
"""

    html_message = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>Verify Your Email</title>
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #fafaf9; margin: 0; padding: 24px; color: #1c1917;">
  <div style="max-width: 520px; margin: 0 auto; background-color: #ffffff; border: 1px solid #e7e5e4; border-radius: 8px; padding: 32px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);">
    <div style="border-bottom: 2px solid #164e3b; padding-bottom: 16px; margin-bottom: 24px;">
      <h1 style="color: #164e3b; margin: 0; font-size: 20px; font-weight: 700; letter-spacing: -0.5px;">Kaveri Foods ERP</h1>
      <p style="margin: 4px 0 0; font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: #78716c;">Order-to-Audit Manufacturing System</p>
    </div>
    
    <p style="font-size: 14px; line-height: 1.5; color: #292524;">Hello <strong>{greeting_name}</strong>,</p>
    <p style="font-size: 14px; line-height: 1.5; color: #292524;">Please enter the following 6-digit verification code to activate your ERP terminal account:</p>
    
    <div style="margin: 28px 0; text-align: center;">
      <span style="display: inline-block; font-size: 32px; font-weight: 800; font-family: monospace; letter-spacing: 8px; color: #164e3b; background-color: #f5f5f4; border: 1px solid #d6d3d1; border-radius: 6px; padding: 12px 24px;">{otp_code}</span>
    </div>
    
    <p style="font-size: 12px; color: #78716c; line-height: 1.5;">This code expires in <strong>5 minutes</strong>. If you did not request this verification code, please ignore this email.</p>
    
    <div style="margin-top: 32px; padding-top: 16px; border-top: 1px solid #e7e5e4; font-size: 11px; color: #a8a29e; text-align: center;">
      Kaveri Foods ERP • Centre for Digital Infrastructure, NIT Tiruchirappalli
    </div>
  </div>
</body>
</html>
"""

    from_email = getattr(settings, "DEFAULT_FROM_EMAIL", "Kaveri Foods ERP <noreply@kaverifoods.local>")
    try:
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=from_email,
            recipient_list=[email],
            html_message=html_message,
            fail_silently=False,
        )
        if settings.DEBUG:
            logger.debug("Sent registration OTP email to %s", email)
        return True
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to send registration OTP email to %s: %s", email, exc)
        return False


def send_password_reset_otp_email(email: str, otp_code: str, username: str = "") -> bool:
    """
    Sends 6-digit password reset OTP to user's registered email.
    """
    subject = "[Kaveri Foods ERP] Password Reset Verification Code"
    greeting_name = username or email.split("@")[0]
    plain_message = f"""Hello {greeting_name},

A password reset request was initiated for your Kaveri Foods ERP account.

Your 6-digit verification code is:

    {otp_code}

This code expires in 5 minutes.
For your security, never share this code with anyone.

If you did not request a password reset, your account is secure and you may safely ignore this message.

Kaveri Foods ERP Security Team
Centre for Digital Infrastructure, NIT Tiruchirappalli
"""

    html_message = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>Reset Your Password</title>
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #fafaf9; margin: 0; padding: 24px; color: #1c1917;">
  <div style="max-width: 520px; margin: 0 auto; background-color: #ffffff; border: 1px solid #e7e5e4; border-radius: 8px; padding: 32px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);">
    <div style="border-bottom: 2px solid #ea580c; padding-bottom: 16px; margin-bottom: 24px;">
      <h1 style="color: #164e3b; margin: 0; font-size: 20px; font-weight: 700; letter-spacing: -0.5px;">Kaveri Foods ERP</h1>
      <p style="margin: 4px 0 0; font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: #ea580c; font-weight: 600;">Password Recovery Request</p>
    </div>
    
    <p style="font-size: 14px; line-height: 1.5; color: #292524;">Hello <strong>{greeting_name}</strong>,</p>
    <p style="font-size: 14px; line-height: 1.5; color: #292524;">We received a request to reset your password. Use the verification code below to authorize the reset:</p>
    
    <div style="margin: 28px 0; text-align: center;">
      <span style="display: inline-block; font-size: 32px; font-weight: 800; font-family: monospace; letter-spacing: 8px; color: #ea580c; background-color: #fff7ed; border: 1px solid #fed7aa; border-radius: 6px; padding: 12px 24px;">{otp_code}</span>
    </div>
    
    <p style="font-size: 12px; color: #78716c; line-height: 1.5;">This code expires in <strong>5 minutes</strong>. If you did not request a password reset, you can safely ignore this message.</p>
    
    <div style="margin-top: 32px; padding-top: 16px; border-top: 1px solid #e7e5e4; font-size: 11px; color: #a8a29e; text-align: center;">
      Kaveri Foods ERP • Centre for Digital Infrastructure, NIT Tiruchirappalli
    </div>
  </div>
</body>
</html>
"""

    from_email = getattr(settings, "DEFAULT_FROM_EMAIL", "Kaveri Foods ERP <noreply@kaverifoods.local>")
    try:
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=from_email,
            recipient_list=[email],
            html_message=html_message,
            fail_silently=False,
        )
        if settings.DEBUG:
            logger.debug("Sent password reset OTP email to %s", email)
        return True
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to send password reset OTP email to %s: %s", email, exc)
        return False
