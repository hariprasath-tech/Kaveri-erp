import os
import sys
import django

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.db import connection
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.contrib.sessions.models import Session
from apps.inventory.models import StockLedger, StockBalance, StockMovement, Batch, Warehouse, StorageLocation

User = get_user_model()

print("--- USERS AUDIT ---")
users = User.objects.all().order_by("id")
print(f"Total Users: {users.count()}")
for u in users:
    groups = [g.name for g in u.groups.all()]
    print(f"User ID: {u.id}, Username: {u.username}, IsActive: {u.is_active}, IsStaff: {u.is_staff}, Groups: {groups}")

print("\n--- GROUPS AUDIT ---")
groups = Group.objects.all().order_by("id")
print(f"Total Groups: {groups.count()}")
for g in groups:
    print(f"Group ID: {g.id}, Name: {g.name}, UserCount: {g.user_set.count()}")

print("\n--- SESSIONS AUDIT ---")
sessions = Session.objects.all()
print(f"Total Active Sessions: {sessions.count()}")
valid_sessions = [s.expire_date for s in sessions]
if valid_sessions:
    print(f"Session Expiry Dates Range: {min(valid_sessions)} to {max(valid_sessions)}")

print("\n--- PERMISSIONS AUDIT ---")
perms = Permission.objects.all()
print(f"Total Permissions: {perms.count()}")
b9_cts = ContentType.objects.filter(app_label__in=["sales", "dispatch"])
print(f"B9 Content Types ({b9_cts.count()}): {[f'{ct.app_label}.{ct.model}' for ct in b9_cts]}")
b9_perms = Permission.objects.filter(content_type__in=b9_cts)
print(f"B9 Permissions Count: {b9_perms.count()}")
print(f"Pre-B9 Permissions: {perms.count() - b9_perms.count()} (Expected: 180)")

print("\n--- INVENTORY AUDIT ---")
print(f"StockLedger count: {StockLedger.objects.count()}")
print(f"StockBalance count: {StockBalance.objects.count()}")
print(f"StockMovement count: {StockMovement.objects.count()}")
print(f"Batch count: {Batch.objects.count()}")
print(f"Warehouse count: {Warehouse.objects.count()}")
print(f"StorageLocation count: {StorageLocation.objects.count()}")

for sb in StockBalance.objects.all():
    print(f"Balance: {sb.product.code} @ {sb.warehouse.code} / {sb.location.code if sb.location else 'None'} Lot: {sb.batch.batch_number if sb.batch else 'None'} Qty: {sb.quantity}")

print("\n--- TABLE COUNT AUDIT ---")
with connection.cursor() as cursor:
    cursor.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename;")
    all_tables = [r[0] for r in cursor.fetchall()]
    print(f"Total Tables: {len(all_tables)}")
    b9_tables = [t for t in all_tables if t.startswith("sales_") or t.startswith("dispatch_")]
    print(f"New B9 Tables ({len(b9_tables)}): {b9_tables}")
    non_b9 = [t for t in all_tables if t not in b9_tables]
    print(f"Original Baseline Tables ({len(non_b9)}): {len(non_b9)} present.")
