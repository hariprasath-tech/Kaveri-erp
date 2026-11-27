import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()

from django.db import connection
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.sessions.models import Session

User = get_user_model()

print("=" * 60)
print("PRE-B8 BASELINE AUDIT DATA CAPTURE")
print("=" * 60)

with connection.cursor() as cursor:
    cursor.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY table_name;")
    tables = [r[0] for r in cursor.fetchall()]
    print(f"Total Public Tables: {len(tables)}")
    table_counts = {}
    for t in tables:
        cursor.execute(f'SELECT count(*) FROM "{t}";')
        cnt = cursor.fetchone()[0]
        table_counts[t] = cnt
        print(f"  {t}: {cnt}")

print("\nAuthentication & Sessions Baseline:")
print(f"  User Accounts: {User.objects.count()}")
print(f"  Auth Groups: {Group.objects.count()} -> {[g.name for g in Group.objects.all()]}")
print(f"  Permissions: {Permission.objects.count()}")
print(f"  Active Sessions: {Session.objects.count()}")
print("=" * 60)
