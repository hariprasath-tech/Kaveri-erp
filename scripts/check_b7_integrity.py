import os
import sys
import django

sys.path.insert(0, '/app')
os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
django.setup()

from django.db import connection

print("=== B7 TABLES AND ROW COUNTS ===")
with connection.cursor() as cursor:
    cursor.execute("""
        SELECT table_name FROM information_schema.tables 
        WHERE table_schema = 'public' 
        AND (table_name LIKE 'procurement_%' OR table_name LIKE 'qc_%')
        ORDER BY table_name;
    """)
    b7_tables = [r[0] for r in cursor.fetchall()]
    for tbl in b7_tables:
        cursor.execute(f"SELECT count(*) FROM {tbl};")
        cnt = cursor.fetchone()[0]
        print(f"{tbl}: {cnt} rows")

print("\n=== TOTAL PUBLIC TABLES IN POSTGRESQL ===")
with connection.cursor() as cursor:
    cursor.execute("SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public';")
    print(f"Total tables: {cursor.fetchone()[0]}")

print("\n=== INVENTORY AND LEDGER RECORD INTEGRITY ===")
with connection.cursor() as cursor:
    cursor.execute("SELECT count(*) FROM inventory_stockledger;")
    print(f"inventory_stockledger: {cursor.fetchone()[0]} rows")
    cursor.execute("SELECT count(*) FROM inventory_stockbalance;")
    print(f"inventory_stockbalance: {cursor.fetchone()[0]} rows")
    cursor.execute("SELECT count(*) FROM inventory_batch;")
    print(f"inventory_batch: {cursor.fetchone()[0]} rows")
