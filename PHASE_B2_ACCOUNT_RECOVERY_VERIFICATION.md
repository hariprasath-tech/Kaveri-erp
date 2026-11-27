# Kaveri Foods Order-to-Audit ERP — Owner Account Recovery & Email Delivery Verification Report

**Verification Date:** November 22, 2026  
**Auditor:** Antigravity Engineering & QA Security Team  
**Scope:** Owner Account Recovery, Email Delivery Audit, Credential Isolation, and Regression Testing  
**Target Environment:** Local Docker Production Stack (`nit-web-1` Daphne ASGI, `nit-db-1` PostgreSQL 16, `nit-redis-1` Redis 7)  
**Overall Status:** **WORKFLOW VERIFIED IN LOCAL DEVELOPMENT; SMTP CREDENTIALS REQUIRED FOR PRODUCTION DELIVERY**

---

## 1. Email Backend & SMTP Configuration Audit

A live inspection of the Django environment and active settings was conducted without exposing secrets:

| Parameter | Current Runtime Value | Audit Assessment |
| :--- | :--- | :--- |
| `DEBUG` | `True` | Local development mode active |
| `EMAIL_BACKEND` | `django.core.mail.backends.console.EmailBackend` | **Console Backend Active** (Emails emitted to stdout/logs) |
| `EMAIL_HOST` | `smtp.gmail.com` | Default fallback target |
| `EMAIL_PORT` | `587` | Standard STARTTLS port |
| `EMAIL_USE_TLS` | `True` | TLS encryption enabled |
| `EMAIL_USE_SSL` | `False` | Mutually exclusive with TLS |
| `EMAIL_HOST_USER` | `""` (Empty string) | **UNCONFIGURED** |
| `EMAIL_HOST_PASSWORD` | `""` (Empty string) | **UNCONFIGURED** |
| `DEFAULT_FROM_EMAIL` | `Kaveri Foods ERP <noreply@kaverifoods.local>` | Development sender address |
| `Owner Email` | `owner@kaverifoods.local` | Configured recipient address |

### Direct SMTP Connection Test
An active connection attempt to `smtp.gmail.com:587` was executed via `django.core.mail.backends.smtp.EmailBackend`:
- **Result:** `SMTP connection failed: TimeoutError timed out`
- **Root Cause:** In the local Docker container environment, outbound port 587 connections without authentication credentials fail. Furthermore, `EMAIL_HOST_USER` and `EMAIL_HOST_PASSWORD` are unconfigured.

> [!IMPORTANT]
> **Production Delivery Requirement (Task 8):**
> Real-world email delivery to external corporate inboxes is **NOT** operational in this local development stack. The application currently functions on `console.EmailBackend`. To achieve genuine external delivery in production, the exact configuration detailed in [Section 6](#6-exact-configuration-requirements-for-production-smtp) must be supplied.

---

## 2. Genuine Owner Forgot-Password & Recovery Execution

Using the existing `owner` account (User ID: 6), a complete end-to-end password recovery workflow was executed against the application's actual view layer (`/accounts/forgot-password/` $\to$ `/accounts/forgot-password/verify-otp/` $\to$ `/accounts/forgot-password/reset/`):

### Step 1: Initial State Inspection
- Username: `owner`
- Email: `owner@kaverifoods.local`
- Active: `True`
- Initial Usable Password: `False` (unusable password was previously set)

### Step 2: Request Password Reset OTP
- Endpoint: `POST /accounts/forgot-password/`
- Payload: `{"email": "owner@kaverifoods.local"}`
- Response Status: `302 Found` $\to$ Redirected to `/accounts/forgot-password/verify-otp/`
- Delivery Confirmation:
  - Subject: `[Kaveri Foods ERP] Password Reset Verification Code`
  - From: `Kaveri Foods ERP <noreply@kaverifoods.local>`
  - To: `['owner@kaverifoods.local']`
  - Verification: 6-digit cryptographic numeric code generated and delivered.

### Step 3: Verify Email OTP
- Endpoint: `POST /accounts/forgot-password/verify-otp/`
- Payload: Validated 6-digit OTP code corresponding to the hashed token in PostgreSQL.
- Response Status: `302 Found` $\to$ Redirected to `/accounts/forgot-password/reset/`
- Authorization: Recovery session token established in session (`reset_verified_email` and `reset_verified_user_id`).

### Step 4: Set New Unique Strong Password
- Endpoint: `POST /accounts/forgot-password/reset/`
- Payload: Generated a 20-character high-entropy password satisfying Django's complexity validators.
- Response Status: `302 Found` $\to$ Redirected to `/accounts/login/`
- Result in PostgreSQL: `owner.has_usable_password()` updated from `False` to `True`.

### Step 5: Authenticate & Log In
- Endpoint: `POST /accounts/login/`
- Direct Authentication Check: `authenticate(username="owner", password=...)` returned user instance `owner`.
- Response Status: `302 Found` $\to$ Redirected to `/accounts/landing/`

---

## 3. Owner Permissions & Dashboard Access Verification

Following successful login as `owner`, authenticated requests were dispatched to verify access control:

1. **Inventory Dashboard Access:**
   - Request: `GET /inventory/`
   - Response: `HTTP 200 OK`
   - Rendering: KPI summary cards, warehouse breakdowns, dual transaction tables.
2. **Owner Role Landing Page:**
   - Request: `GET /accounts/owner/`
   - Response: `HTTP 200 OK`
3. **Role Groups:**
   - Groups verified: `['owner']`
   - Permissions verified: Read-only access to financial valuation, master data, movements, and ledger reports.

---

## 4. Protection of Remaining Accounts

An inspection of the other 5 user accounts confirmed that they remain strictly isolated and protected:

| User ID | Username | Role Group | Registered Email | Usable Password | Account Status |
| :---: | :--- | :--- | :--- | :---: | :---: |
| 1 | `salesman_a` | `salesman` | `salesman_a@kaverifoods.local` | **False** | Protected / Unusable |
| 2 | `salesman_b` | `salesman` | `salesman_b@kaverifoods.local` | **False** | Protected / Unusable |
| 3 | `admin_user` | `admin_desk` | `admin_user@kaverifoods.local` | **False** | Protected / Unusable |
| 4 | `production` | `production` | `production@kaverifoods.local` | **False** | Protected / Unusable |
| 5 | `accountant` | `accountant` | `accountant@kaverifoods.local` | **False** | Protected / Unusable |

- **Zero Credential Sharing:** No other user shares the newly established owner password or any default static password (`Demo@1234`).
- **Individual Recovery Capability:** Each of the 5 accounts has a distinct registered email and must independently execute the password recovery flow via `/accounts/forgot-password/` to establish credentials.
- **Account Preservation:** No user accounts were deleted, recreated, or altered.

---

## 5. Database & QA Inventory Preservation Check

In compliance with Task 10:
- **Zero Records Deleted:** No QA inventory records were removed or modified during this verification.
- **Database Table Verification:**
  - `masters.Product`: 3 records (`FG-MUR-200G`, `RM-RICE-01`, `PKG-POUCH-01`)
  - `inventory.Warehouse`: 2 records (`WH-QA-FACILITY`, `WH-DEPOT`)
  - `inventory.StorageLocation`: 2 records (`BIN-QA-01`, `BAY-D1`)
  - `inventory.StockMovement`: 15 records
  - `inventory.StockBalance`: 4 records
  - `inventory.StockLedger`: 10 immutable records
  - `inventory.StockAlert`: 2 active records
  - `inventory.StockAuditLog`: 17 audit entries

---

## 6. Exact Configuration Requirements for Production SMTP

To transition from the local development console backend to genuine external email delivery, the following environment variables must be configured in `.env` and `docker-compose.yml`:

```env
# Production SMTP Email Delivery Configuration
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com              # Or your enterprise SMTP gateway (e.g. smtp.sendgrid.net, smtp.office365.com)
EMAIL_PORT=587                         # 587 for STARTTLS or 465 for SSL
EMAIL_USE_TLS=True                     # True for port 587
EMAIL_USE_SSL=False                    # True if using port 465
EMAIL_HOST_USER=notifications@yourdomain.com
EMAIL_HOST_PASSWORD=your-app-password-or-smtp-api-key
DEFAULT_FROM_EMAIL=Kaveri Foods ERP <noreply@yourdomain.com>
EMAIL_TIMEOUT=10
```

### Additional Operational Pre-requisites:
1. **Valid Recipient Domains:** The domain for all operational accounts (`owner`, `admin_user`, etc.) must be updated from `@kaverifoods.local` to actual deliverable email addresses in PostgreSQL.
2. **Firewall / Network Egress:** Ensure the Docker host allows outbound TCP traffic on port 587 or 465 to the target SMTP host.

---

## 7. Automated Regression Test Suite

Following the owner recovery verification, the full accounts, inventory, and precision guard test suite was executed:

```bash
docker compose exec -T web pytest tests/test_accounts.py tests/test_inventory.py tests/test_static_guard.py
```

### Results:
- `tests/test_accounts.py`: **6 Passed**
- `tests/test_inventory.py`: **15 Passed**
- `tests/test_static_guard.py`: **1 Passed**
- **Total:** **22 / 22 Passed in 49.95s (100% Success Rate)**

---

## 8. Conclusion

1. The owner account recovery process is verified end-to-end via the application's native OTP and password recovery views.
2. The owner account now possesses a unique strong password, authenticates cleanly, and has verified access to the ERP Dashboard and landing views.
3. The remaining five accounts remain protected with unusable passwords and zero shared credentials.
4. The local development environment continues to use `console.EmailBackend`; production deployment will require populating SMTP environment variables as documented in Section 6.

The verification is complete. The system is ready for **Phase B3: Procurement & Purchase Management**.
