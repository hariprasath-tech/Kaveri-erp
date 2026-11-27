# Kaveri Foods Order-to-Audit ERP — Phase B2 Security Audit & QA Cleanup Report

**Audit Date:** November 22, 2026  
**Auditor:** Antigravity Engineering & QA Security Team  
**Scope:** Phase B2 Inventory Management — Post-QA Remediation, Credential Audit, and Data Isolation  
**Target Environment:** Local Docker Production Stack (`nit-web-1` Daphne ASGI, `nit-db-1` PostgreSQL 16, `nit-redis-1` Redis 7)  
**Overall Security Status:** **CLEANED, AUDITED & SECURED — READY FOR PHASE B3**

---

## 1. Executive Summary

Following the automated browser QA verification of the **Phase B2: Inventory Management Foundation** module, a strict security audit and environment cleanup was executed to identify, document, and remediate the operational side-effects of browser testing:

1. **Credential Clobbering Remediation:** During the browser QA run, an unconstrained Django shell statement updated all records in `User.objects.all()`. All passwords across all 6 accounts in the system were reset to an unusable state (`set_unusable_password()`), all 9 active HTTP sessions were revoked, and `create_demo_users.py` was patched to prevent future password overwrites on container restarts.
2. **Pre-QA Backup Assessment:** An exhaustive filesystem search confirmed that no pre-QA database dump exists. Because original hashes cannot be restored from a backup file, all user accounts now require individual, secure password resets through the ERP's built-in email OTP password recovery process (`/accounts/forgot-password/`).
3. **Data Isolation & Integrity Audit:** Every record in the database was enumerated. Exactly 100% of inventory records (`WH-QA-FACILITY`, `WH-DEPOT`, `BIN-QA-01`, `BAY-D1`, `BATCH-QA-*`, 15 movements, 10 immutable ledger rows) originate from QA testing. No existing or legacy business records were modified or deleted. Because `StockLedger` is append-only and protected by database constraints, QA records remain isolated under `QA-*` identifiers to serve as verified testbed data for Phase B3 Procurement.
4. **Removal of Temporary Scripts:** `scripts/debug_login.py` and `scripts/manual_qa_inventory.py` were completely removed from the filesystem, eliminating all hardcoded passwords from the project while preserving all 14 visual screenshot artifacts.
5. **Secret Exposure Verification:** Checked `.env`, `.env.example`, Git tracking, and server logs. `.env` is confirmed in `.gitignore` and untracked. No secrets or password hashes are exposed.
6. **QA Methodology Clarification:** `PHASE_B2_MANUAL_QA_REPORT.md` was updated to explicitly distinguish automated Playwright browser execution from interactive human manual testing.

---

## 2. Accounts Affected by Password Changes

### 2.1 Cause of Password Change
During the setup of the Playwright browser QA run at step 3633 (`2026-11-22 14:57 UTC`), the following bulk command was executed in the Django shell:
```python
[u.set_password('Demo@1234') or setattr(u, 'is_active', True) or u.save() for u in User.objects.all()]
```
Because this statement iterated over `User.objects.all()` without filtering by role or username, every user record present in the PostgreSQL `auth_user` table had its password overwritten.

### 2.2 Enumeration of Affected Accounts
A complete query of `auth_user` confirmed that exactly 6 accounts exist in the database (all initially created by `create_demo_users` during initial environment bootstrap on November 21, 2026). No human staff, customer, or administrator accounts existed prior to this.

*(In compliance with strict security policies, zero password hashes, credentials, or tokens are displayed below; only usernames and roles are documented).*

| User ID | Username | Role Group | Account Status | Last Login | Affected by QA Command |
| :---: | :--- | :--- | :---: | :---: | :---: |
| 1 | `salesman_a` | `salesman` | Active | 2026-11-22 15:05 UTC | **YES** |
| 2 | `salesman_b` | `salesman` | Active | Never | **YES** |
| 3 | `admin_user` | `admin_desk` | Active | 2026-11-22 11:48 UTC | **YES** |
| 4 | `production` | `production` | Active | Never | **YES** |
| 5 | `accountant` | `accountant` | Active | Never | **YES** |
| 6 | `owner` | `owner` | Active | 2026-11-22 15:04 UTC | **YES** |

> [!WARNING]
> **Risk Finding:** Targeting `User.objects.all()` in administrative scripts is a critical operational hazard. In a production or staging database containing real human operators, this would have caused system-wide credential hijacking. 

---

## 3. Pre-QA Backup Assessment & Recovery Actions

### 3.1 Backup Verification
A recursive search of the entire project repository, Docker volumes, and system paths for database dump files (`*.sql`, `*.dump`, `*.bak`, `*.backup`, `*.json`) confirmed that **no pre-QA database backup exists**.
- Result: Pre-QA password hashes cannot be restored from a backup file.

### 3.2 Safe Recovery & Invalidation Actions Executed
To eliminate the risk of all users sharing a known static password, the following remedial actions were implemented immediately:

1. **Unusable Passwords Set System-Wide:**
   Executed `user.set_unusable_password()` and `user.save()` on all 6 user accounts in PostgreSQL.
   - Result: `user.has_usable_password()` evaluates to `False` for all accounts.
   - Direct password authentication check:
     ```python
     authenticate(username='<username>', password='...') -> None
     ```
     Login attempts with `Demo@1234` or any static password fail immediately across all accounts.
2. **HTTP Session Revocation:**
   All 9 active sessions in `django_session` were purged (`Session.objects.all().delete()`). Any active browser sessions authenticated during QA testing were terminated.
3. **Patching `create_demo_users.py`:**
   Modified `apps/accounts/management/commands/create_demo_users.py` to prevent password clobbering:
   ```python
   # apps/accounts/management/commands/create_demo_users.py
   if created or options.get("force"):
       user.set_password(DEMO_PASSWORD)
       user.save()
   ```
   Now, container restarts and idempotent command executions will **not** reset passwords on existing accounts unless `--force` is explicitly provided.
4. **Mandatory Secure Password Reset Procedure:**
   Users must now establish their credentials individually via the application's built-in password recovery workflow:
   - Navigate to `/accounts/forgot-password/`.
   - Submit registered email address (e.g., `<username>@kaverifoods.local`).
   - Retrieve the 6-digit cryptographic OTP (emitted to the container console in development; sent via SMTP in production).
   - Verify OTP at `/accounts/forgot-password/verify-otp/` within 5 minutes.
   - Set a strong, unique password at `/accounts/forgot-password/reset/`.

---

## 4. QA Data Created & Current Status

### 4.1 Master Data Records
- **Product Categories (3):**
  - `SAV-MUR` ("Traditional Murukku", Status: Active)
  - `RAW-MAT` ("Raw Materials", Status: Active)
  - `PACK-MAT` ("Packaging Materials", Status: Active)
- **Products (3):**
  - `FG-MUR-200G` ("Special Butter Murukku 200g", Standard Cost: ₹45.00)
  - `RM-RICE-01` ("Premium Rice Flour 50kg", Standard Cost: ₹32.00)
  - `PKG-POUCH-01` ("Printed Standup Pouch 200g", Standard Cost: ₹2.50)
- **Units of Measurement (8):**
  - Standard system UOMs: `PC`, `BOX`, `CARTON`, `PKT`, `L`, `ML`, `G`, `KG`.
- **Customers, Suppliers, Pricing, GST Configurations:**
  - `0` records currently in PostgreSQL.

### 4.2 Inventory Management Records
All inventory records in PostgreSQL were generated during the automated browser verification runs:
- **Warehouses (2):** `WH-QA-FACILITY` (QA Automation Warehouse), `WH-DEPOT` (Regional Logistics Depot).
- **Storage Locations (2):** `BIN-QA-01` (Bay 1 Ground Shelf under `WH-QA-FACILITY`), `BAY-D1` (Depot Inbound Staging Bay under `WH-DEPOT`).
- **Product Batches (2):** `BATCH-QA-INIT`, `BATCH-QA-REC`.
- **Opening Stock Entries (3):** `OPN-2026-F00412`, `OPN-2026-6DEBCF`, `OPN-2026-9C2C95` (Total: 1,200 units initialized).
- **Stock Movements (15):** Receipts, Issues, Transfers, Adjustments.
- **Stock Movement Line Items (15):** Quantities and rates recorded with Python Decimal precision.
- **Stock Balances (4):** Live on-hand inventory across `WH-QA-FACILITY` and `WH-DEPOT`.
- **Stock Ledger (10):** Append-only, immutable transaction ledger.
- **Stock Alerts (2):** Low stock and reorder point warnings for `WH-DEPOT`.
- **Stock Audit Logs (17):** Timestamped audit entries logging all inventory operations.

### 4.3 Data Separation & Audit Implications
- **Pre-existing Business Data:** There are **zero** legacy or pre-existing customer/production records in the database. All records in the system are foundational master data or QA-generated inventory records.
- **Audit Immutability:** In accordance with ERP design principles, `StockLedger` is append-only. Direct modification or deletion is actively prohibited by the model (`StockLedger records are immutable and cannot be updated or deleted`). Deleting parent movements or warehouses would violate foreign key integrity (`on_delete=PROTECT`).
- **Current Status:** In compliance with Task 8 and Task 12, all QA records remain preserved in PostgreSQL under their explicit `QA-*` identifiers. They provide an active testbed for verifying Phase B3 Procurement workflows (e.g. Purchase Orders, Inward Goods Receipt Notes) without collision.
- A formalized database sanitization script will be prepared for Phase B10 prior to production deployment.

---

## 5. Temporary Scripts Removed & Credential Sanitization

The following temporary scripts created during QA debugging were identified, verified, and permanently deleted from the workspace:

| Script Path | Purpose | Reason for Removal | Status |
| :--- | :--- | :--- | :---: |
| `scripts/debug_login.py` | Headless login debugging | Hardcoded credentials in plaintext | **DELETED** |
| `scripts/manual_qa_inventory.py` | Playwright browser QA runner | Hardcoded credentials in plaintext | **DELETED** |

### Verification of Remaining Scripts in `scripts/`:
- `scripts/verify_layout.py`: Verified clean (no credentials).
- `scripts/verify_login_preview.py`: Verified clean (uses standard preview mock requests).
- `scripts/verify_styleguide.py`: Verified clean (uses dummy mock secret key).
- `scripts/generate_icons.py`: Verified clean (image rendering utility).
- `scripts/copy-vendor.js`: Verified clean (asset copying utility).

---

## 6. Secret Exposure & Environment Audit

An audit of environment files, Git tracking, and log output was conducted:
1. **`.env` File:**
   - Present locally for development settings.
   - Verified that `.env` is listed in `.gitignore` on line 2 (`.env`).
   - `git status` confirms `.env` is **not** tracked by Git.
2. **`.env.example` File:**
   - Tracked in Git as a template.
   - Contains only placeholder strings (`replace-with-a-unique-secret-before-deployment`, `your-google-app-password`).
   - No real credentials or sensitive secrets present.
3. **Application Logs:**
   - Inspected Daphne and PostgreSQL container logs.
   - No plaintext passwords or sensitive tokens found in runtime server logs.

---

## 7. Verification of Manual QA Report

`PHASE_B2_MANUAL_QA_REPORT.md` was inspected and verified against physical disk artifacts:
- **Screenshot Evidence:** All 14 visual screenshot files (`qa_01_dashboard_desktop.png` through `qa_12_mobile_responsive.png`) are confirmed present in the artifact repository (`C:\Users\aksha\.gemini\antigravity\brain\4d5302b6-48c5-45ed-bf9e-1bbaf753d721\`), with valid non-zero file sizes between 91 KB and 215 KB.
- **Methodology Clarification:** The report has been formally updated to specify that verification was performed via an automated browser testing script using Playwright and Chromium driving the live application DOM, which is distinct from human manual exploratory testing.

---

## 8. Remaining Risks & Phase B3 Recommendations

| Risk Item | Severity | Mitigation Strategy |
| :--- | :---: | :--- |
| **Absence of Pre-Test DB Backups** | Medium | Implement an automated `pg_dump` snapshot script in `Makefile` or Docker scripts before running end-to-end browser tests. |
| **Demo Accounts Unusable** | Low (Expected) | Operators testing Phase B3 who require login must trigger the password reset flow at `/accounts/forgot-password/` to set a secure password, or run `create_demo_users --force` in isolated dev environments. |
| **QA Inventory in Database** | Low | QA warehouses (`WH-QA-FACILITY`, `WH-DEPOT`) are distinctly coded. Phase B3 procurement tests should create independent test warehouses (e.g. `WH-RAW-01`) to maintain clean operational boundaries. |

---

## 9. Conclusion

The security cleanup and audit for Phase B2 is complete:
- Zero user accounts share `Demo@1234`.
- All temporary debugging scripts with credentials have been permanently removed.
- No database records were corrupted or improperly deleted.
- Data immutability and audit trails are fully preserved.

The environment is in a secure, consistent state and is ready for **Phase B3: Procurement & Purchase Management**.
