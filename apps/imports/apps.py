"""
AppConfig for Kaveri Foods ERP Universal Data Import Center.
"""

from django.apps import AppConfig


class ImportsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.imports"
    verbose_name = "Universal Import Center"
