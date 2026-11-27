"""
Django admin configuration for accounts app.
"""

from django.contrib import admin

from apps.accounts.models import EmailOTP


@admin.register(EmailOTP)
class EmailOTPAdmin(admin.ModelAdmin):
    list_display = ("email", "purpose", "failed_attempts", "is_used", "created_at", "expires_at")
    list_filter = ("purpose", "is_used", "created_at")
    search_fields = ("email",)
    readonly_fields = ("otp_hash", "created_at", "expires_at")
