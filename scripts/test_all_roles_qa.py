"""
Automated Role-Wise Functional QA & Permission Verification Script for Kaveri Foods ERP.
Tests all 6 demo accounts:
  1. Factory Owner (owner)
  2. Factory Admin (admin_user)
  3. Production Supervisor (production)
  4. Accountant / Auditor (accountant)
  5. Salesman A (salesman_a)
  6. Salesman B (salesman_b)
"""

import sys
import os
import re
import requests

BASE_URL = "http://127.0.0.1:8000"
PASSWORD = "Demo@1234"

ROLES_CONFIG = [
    {
        "role": "Factory Owner",
        "username": "owner",
        "expected_landing": "/accounts/owner/",
        "allowed_paths": [
            "/accounts/owner/",
            "/masters/",
            "/inventory/",
            "/production/",
            "/sales/",
            "/dispatch/",
            "/finance/",
            "/gst/",
            "/reports/",
            "/settings/",
            "/settings/users/",
        ],
        "forbidden_paths": []
    },
    {
        "role": "Factory Admin",
        "username": "admin_user",
        "expected_landing": "/accounts/admin-desk/",
        "allowed_paths": [
            "/accounts/admin-desk/",
            "/masters/",
            "/imports/",
            "/inventory/",
            "/sales/",
            "/dispatch/",
            "/settings/",
        ],
        "forbidden_paths": [
            "/accounts/owner/",
        ]
    },
    {
        "role": "Production Supervisor",
        "username": "production",
        "expected_landing": "/accounts/production/",
        "allowed_paths": [
            "/accounts/production/",
            "/production/",
            "/qc/",
            "/inventory/",
        ],
        "forbidden_paths": [
            "/accounts/owner/",
            "/settings/users/",
            "/finance/",
        ]
    },
    {
        "role": "Accountant / Auditor",
        "username": "accountant",
        "expected_landing": "/accounts/accountant/",
        "allowed_paths": [
            "/accounts/accountant/",
            "/finance/",
            "/gst/",
            "/reports/",
        ],
        "forbidden_paths": [
            "/accounts/owner/",
            "/settings/users/",
        ]
    },
    {
        "role": "Salesman A",
        "username": "salesman_a",
        "expected_landing": "/accounts/salesman/",
        "allowed_paths": [
            "/accounts/salesman/",
            "/sales/catalog/",
            "/sales/commissions/",
        ],
        "forbidden_paths": [
            "/accounts/owner/",
            "/settings/users/",
            "/finance/",
            "/production/",
        ]
    },
    {
        "role": "Salesman B",
        "username": "salesman_b",
        "expected_landing": "/accounts/salesman/",
        "allowed_paths": [
            "/accounts/salesman/",
            "/sales/catalog/",
            "/sales/commissions/",
        ],
        "forbidden_paths": [
            "/accounts/owner/",
            "/settings/users/",
            "/finance/",
            "/production/",
        ]
    },
]

def run_role_qa():
    print("=" * 80)
    print("KAVERI FOODS ERP — ROLE-WISE FUNCTIONAL & PERMISSION AUDIT")
    print("=" * 80)

    overall_passed = True
    results_summary = []

    for role_item in ROLES_CONFIG:
        role_name = role_item["role"]
        username = role_item["username"]
        expected_landing = role_item["expected_landing"]
        allowed_paths = role_item["allowed_paths"]
        forbidden_paths = role_item["forbidden_paths"]

        print(f"\n▶ Testing Role: {role_name} (Username: '{username}')")
        session = requests.Session()

        # Step 1: Fetch Login Page & Extract CSRF
        login_url = f"{BASE_URL}/accounts/login/"
        resp = session.get(login_url)
        if resp.status_code != 200:
            print(f"  ❌ FAILED: Login page unreachable (HTTP {resp.status_code})")
            overall_passed = False
            continue

        csrf_match = re.search(r'name="csrfmiddlewaretoken"\s+value="([^"]+)"', resp.text)
        csrf_token = csrf_match.group(1) if csrf_match else ""

        # Step 2: Perform Login POST
        login_data = {
            "username": username,
            "password": PASSWORD,
            "csrfmiddlewaretoken": csrf_token
        }
        headers = {"Referer": login_url}
        post_resp = session.post(login_url, data=login_data, headers=headers, allow_redirects=True)

        landing_path = post_resp.url.replace(BASE_URL, "")
        login_success = post_resp.status_code == 200 and "accounts/login" not in landing_path
        
        landing_match = landing_path.startswith(expected_landing) or landing_path == expected_landing
        
        print(f"  Login: {'✅ SUCCESS' if login_success else '❌ FAILED'}")
        print(f"  Landing URL: {landing_path} (Expected: {expected_landing}) -> {'✅ MATCH' if landing_match else '⚠️ REDIRECT DIVERGENCE'}")

        # Step 3: Test Allowed Paths
        allowed_results = []
        for path in allowed_paths:
            full_url = f"{BASE_URL}{path}"
            r = session.get(full_url, allow_redirects=True)
            status = "✅ PASS" if r.status_code == 200 else f"⚠️ HTTP {r.status_code}"
            allowed_results.append((path, r.status_code, status))

        print("  Accessible Modules:")
        for p, code, st in allowed_results:
            print(f"    - {p}: {st}")

        # Step 4: Test Forbidden / Restricted Paths
        forbidden_results = []
        for path in forbidden_paths:
            full_url = f"{BASE_URL}{path}"
            r = session.get(full_url, allow_redirects=False)
            is_blocked = (r.status_code in [302, 403]) or ("login" in r.headers.get("Location", ""))
            status = "✅ BLOCKED (Enforced)" if is_blocked else f"❌ ACCESSIBLE (Leak: HTTP {r.status_code})"
            forbidden_results.append((path, r.status_code, status))

        if forbidden_results:
            print("  Security & RBAC Enforcement:")
            for p, code, st in forbidden_results:
                print(f"    - {p}: {st}")

        # Step 5: Logout with CSRF
        landing_soup_token = ""
        landing_match = re.search(r'name="csrfmiddlewaretoken"\s+value="([^"]+)"', post_resp.text)
        if landing_match:
            landing_soup_token = landing_match.group(1)
        logout_resp = session.post(
            f"{BASE_URL}/accounts/logout/",
            data={"csrfmiddlewaretoken": landing_soup_token},
            headers={"Referer": post_resp.url}
        )
        print(f"  Session Cleanup: {'✅ LOGGED OUT' if logout_resp.status_code in [200, 302] else '⚠️ LOGOUT ' + str(logout_resp.status_code)}")

        role_passed = login_success and (not any("❌" in st for _, _, st in forbidden_results))
        results_summary.append({
            "role": role_name,
            "username": username,
            "login": "PASS" if login_success else "FAIL",
            "landing": landing_path,
            "rbac": "PASS" if role_passed else "FAIL"
        })

    print("\n" + "=" * 80)
    print("FINAL ROLE QA SUMMARY MATRIX")
    print("=" * 80)
    for r in results_summary:
        print(f"  {r['role']} ({r['username']}): Login={r['login']}, RBAC={r['rbac']}, Landing={r['landing']}")
    print("=" * 80)

if __name__ == "__main__":
    run_role_qa()
