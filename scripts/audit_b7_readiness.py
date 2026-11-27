import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
import django
django.setup()

from django.apps import apps
from django.db import connection

print("=== REGISTERED APPS ===")
for app in apps.get_app_configs():
    if app.name.startswith("apps."):
        print(f"App: {app.label} ({app.name}) - path: {app.path}")

print("\n=== REGISTERED MODELS ===")
for model in apps.get_models():
    print(f"{model._meta.app_label}.{model.__name__} (table: {model._meta.db_table})")

print("\n=== POSTGRESQL TABLES ===")
with connection.cursor() as cursor:
    cursor.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' ORDER BY table_name;")
    tables = [r[0] for r in cursor.fetchall()]
    print(f"Total tables: {len(tables)}")
    for t in tables:
        print(f"  {t}")

print("\n=== MIGRATIONS TABLE ===")
with connection.cursor() as cursor:
    cursor.execute("SELECT app, name, applied FROM django_migrations ORDER BY applied;")
    for row in cursor.fetchall():
        print(f"  {row[0]}: {row[1]} (applied {row[2]})")
