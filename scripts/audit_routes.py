import os
import sys
import django

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.urls import get_resolver

resolver = get_resolver()

def list_urls(patterns, prefix=""):
    routes = []
    for p in patterns:
        if hasattr(p, "url_patterns"):
            routes.extend(list_urls(p.url_patterns, prefix + str(p.pattern)))
        else:
            routes.append(prefix + str(p.pattern))
    return routes

all_routes = list_urls(resolver.url_patterns)
print(f"TOTAL_URL_ROUTES: {len(all_routes)}")

sales_routes = [r for r in all_routes if "sales" in r]
dispatch_routes = [r for r in all_routes if "dispatch" in r]
print(f"Sales Routes ({len(sales_routes)}):")
for r in sales_routes:
    print(f"  {r}")

print(f"\nDispatch Routes ({len(dispatch_routes)}):")
for r in dispatch_routes:
    print(f"  {r}")
