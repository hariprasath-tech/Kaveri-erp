# Kaveri Foods ERP — Login Authentication Final Security Verification Report

**Date:** November 23, 2026  
**Auditor:** Antigravity Engineering & Security Guard  
**Scope:** `apps/accounts/backends.py`, `apps/accounts/forms.py`, `apps/accounts/views.py`, `apps/accounts/models.py`, `config/settings.py`  
**Status:** **AUDIT PASSED / MANUAL LOGIN PENDING EXPLICIT OPERATOR RECOVERY**

---

## 1. Executive Summary & Root Cause Confirmation

An in-depth security and functional verification of the Kaveri Foods ERP authentication system was performed following the login fix.

### Confirmed Root Cause
1. **Unusable Passwords (`has_usable_password() == False`)**:  
   Accounts `salesman_a`, `salesman_b`, `admin_user`, `production`, and `accountant` had unusable passwords assigned during Phase B2 automated security sweeps (`user.set_unusable_password()`) to revoke shared/default credentials. The frontend template displayed a stale label (`Default Password: Demo@1234`), which did not match any stored hash in PostgreSQL.
2. **Owner Account Password Unknown**:  
   Account `owner` has `has_usable_password() == True`, but the stored hash represents an unrecorded 20-character secret generated dynamically in memory during an earlier automated recovery verification step (step 3940) and never saved on disk.
3. **Backend Identifier Restriction & Timing Leak**:  
   Prior to our remediation, `ModelBackend` was restricted to exact username lookup, causing all email and mixed-case login attempts to fail. Furthermore, non-existent user lookups did not evaluate a real encoded PBKDF2 hash, creating an observable timing difference between existing and non-existent accounts.

---

## 2. Authentication Backend & Timing-Attack Audit

### `apps/accounts/backends.py` Verification

#### Timing Protection Analysis
- **Finding regarding `user.set_password(None)`**:  
  In Django, `user.set_password(None)` assigns an unusable password string (`!random_salt`). When `check_password(raw_password, '!...')` is invoked on an unusable string, Django detects `fake_runtime = True` and calls `make_password(random_string)`. While this executes an algorithm pass, it generates a fresh salt and does not evaluate against a static, pre-existing digest.
- **Hardened Implementation**:  
  `EmailOrUsernameModelBackend` now maintains a precomputed, valid PBKDF2 dummy hash (`DUMMY_PASSWORD_HASH = make_password(...)`). When a requested username or email does not match any database record, or when an ambiguous duplicate email is presented, the backend invokes:
  ```python
  check_password(password, DUMMY_PASSWORD_HASH)
  ```
  This forces the hasher (`pbkdf2_sha256` with 1,000,000 iterations) to perform identical computation (~340 ms on this hardware) as a real account password check, eliminating timing-based user enumeration.

#### Identifier Resolution & Ambiguous Email Protection
- **Username Resolution**: Case-insensitive exact lookup via `username__iexact`. Because `username` is unique, this lookup is unambiguous.
- **Email Resolution**: Evaluated only if no username match is found. Queries the first two matching records:
  ```python
  email_matches = list(UserModel.objects.filter(email__iexact=clean_username)[:2])
  ```
  - If `len(email_matches) == 1`: Unambiguous match; proceeds to `user.check_password(password)`.
  - If `len(email_matches) > 1`: **Ambiguous duplicate email**. The backend immediately fails safely:
    ```python
    check_password(password, DUMMY_PASSWORD_HASH)
    return None
    ```
    Neither account can be accessed via the ambiguous email. Both operators must use their unique usernames.
- **Database Query Budget**: At most 2 lightweight indexed lookups (`username__iexact` followed by `email__iexact[:2]`), introducing zero N+1 overhead.

---

## 3. Login Form & Candidate Account Audit (`apps/accounts/forms.py`)

- **Input Sanitization**: Whitespace is trimmed from the username/email field before authentication.
- **Ambiguous Email Candidate Protection**:  
  When authentication fails (`user_cache is None`), the form checks candidate account status to provide helpful error states (inactive account or unusable password). If the entered identifier is an email matching multiple accounts (`len(email_candidates) > 1`), `candidate` is set to `None`, ensuring that neither account's status is leaked and standard generic error text is displayed.
- **Error Codes**:
  - Unverified/Inactive: `"Account not activated. Please verify your email before logging in."` (`code="unverified_account"`).
  - Unusable Password: `"This account has an unusable password. Please use 'Forgot Password?' below to establish your password via email OTP."` (`code="unusable_password"`).
  - Invalid Credentials / Unknown User / Duplicate Email: `"Invalid username or password. Please verify your credentials and try again."` (`code="invalid_login"`).

---

## 4. OTP Password Recovery Flow Audit (`apps/accounts/models.py` & `views.py`)

| Security Property | Implementation Mechanism | Status |
|:---|:---|:---:|
| **OTP Generation** | 6-digit numeric string generated via `secrets.choice("0123456789")` | **VERIFIED** |
| **Secure Storage** | Hashed with salt using PBKDF2 (`make_password(raw_code)`). Raw code is never stored in DB | **VERIFIED** |
| **Expiration** | 5-minute strict lifespan (`EXPIRY_MINUTES = 5`). Expired codes are rejected | **VERIFIED** |
| **Resend Cooldown** | 60-second rate limiter (`RESEND_COOLDOWN_SECONDS = 60`) calculated against latest record | **VERIFIED** |
| **Failed Attempt Limit** | Max 5 failed attempts (`MAX_FAILED_ATTEMPTS = 5`). Code locks upon 5th failure | **VERIFIED** |
| **Single-Use Enforcement** | Marked `is_used = True` upon successful verification; prior codes invalidated | **VERIFIED** |
| **Enumeration Defense** | Forgot password endpoint displays identical generic confirmation message regardless of email existence | **VERIFIED** |
| **Password Validation** | `validate_password(new_password, user=self.user)` validates against Django core rules | **VERIFIED** |
| **Session Cleanup** | All OTP verification tokens and recovery session variables popped upon password reset | **VERIFIED** |

### Email Delivery Backend Distinction
- **Development Environment (`DEBUG = True`)**:  
  Uses `django.core.mail.backends.console.EmailBackend`. OTP codes are printed directly to the standard output / Docker container console (`docker compose logs web --tail 20`).
- **Production Environment (`DEBUG = False`)**:  
  Uses `django.core.mail.backends.smtp.EmailBackend`. Requires `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, and valid TLS/SSL credentials.
- **Production Email Delivery Status**: **NOT CONFIGURED FOR PRODUCTION**. Production SMTP credentials have not been provided or verified against an actual mail relay. Development console delivery is fully functional.

---

## 5. Automated Test Execution Evidence

All test suites were executed directly against the application code and verified.

### 1. Login & Security Verification Suite
```powershell
pytest tests/test_login_auth_verification.py -v
```
**Result: 20/20 PASSED in 30.64s**
```
tests/test_login_auth_verification.py::test_valid_login_with_username PASSED [  5%]
tests/test_login_auth_verification.py::test_valid_login_with_email PASSED [ 10%]
tests/test_login_auth_verification.py::test_valid_login_case_insensitive PASSED [ 15%]
tests/test_login_auth_verification.py::test_valid_login_whitespace_trimming PASSED [ 20%]
tests/test_login_auth_verification.py::test_duplicate_email_fails_safely PASSED [ 25%]
tests/test_login_auth_verification.py::test_unknown_email_rejection PASSED [ 30%]
tests/test_login_auth_verification.py::test_timing_attack_protection_backend PASSED [ 35%]
tests/test_login_auth_verification.py::test_invalid_password_rejection PASSED [ 40%]
tests/test_login_auth_verification.py::test_unknown_username_rejection PASSED [ 45%]
tests/test_login_auth_verification.py::test_inactive_account_rejection PASSED [ 50%]
tests/test_login_auth_verification.py::test_session_persistence_after_login PASSED [ 55%]
tests/test_login_auth_verification.py::test_role_based_dashboard_redirects[owner-/accounts/owner/] PASSED [ 60%]
tests/test_login_auth_verification.py::test_role_based_dashboard_redirects[accountant-/accounts/accountant/] PASSED [ 65%]
tests/test_login_auth_verification.py::test_role_based_dashboard_redirects[admin_desk-/accounts/admin-desk/] PASSED [ 70%]
tests/test_login_auth_verification.py::test_role_based_dashboard_redirects[production-/accounts/production/] PASSED [ 75%]
tests/test_login_auth_verification.py::test_role_based_dashboard_redirects[salesman-/accounts/salesman/] PASSED [ 80%]
tests/test_login_auth_verification.py::test_post_only_logout PASSED [ 85%]
tests/test_login_auth_verification.py::test_csrf_protection_on_login PASSED [ 90%]
tests/test_login_auth_verification.py::test_unauthenticated_page_access_redirects_to_login PASSED [ 95%]
tests/test_login_auth_verification.py::test_unusable_password_account_guidance PASSED [100%]
```

### 2. Accounts, OTP, & Role Dashboards Regression
```powershell
pytest tests/test_accounts.py tests/test_otp_auth.py tests/test_login_redesign.py tests/test_role_dashboards.py
```
**Result: 37/37 PASSED in 32.50s**

### 3. Hey Dragon Phase 1 Regression
```powershell
pytest tests/test_assistant_phase1.py tests/test_assistant_voice.py
```
**Result: 33/33 PASSED in 31.07s**

### 4. Django System Architecture Check
```powershell
python manage.py check
```
**Result: 0 issues identified (0 silenced)**

---

## 6. Account Status Audit & Manual Login Verification

### Current Database State (`snackfactory` PostgreSQL DB)
| Username | Registered Email | Active Status | Usable Password | Password Status |
|:---|:---|:---:|:---:|:---|
| `salesman_a` | `salesman_a@kaverifoods.local` | True | False | Unusable password marker |
| `salesman_b` | `salesman_b@kaverifoods.local` | True | False | Unusable password marker |
| `admin_user` | `admin_user@kaverifoods.local` | True | False | Unusable password marker |
| `production` | `production@kaverifoods.local` | True | False | Unusable password marker |
| `accountant` | `accountant@kaverifoods.local` | True | False | Unusable password marker |
| `owner` | `owner@kaverifoods.local` | True | True | In-memory generated secret from Step 3940 (unknown) |

### Strict Protocol Action: STOP & AWAIT OPERATOR RECOVERY
Per protocol:
- **Zero passwords were reset automatically.**
- **No passwords were overwritten or clobbered in the database.**
- **No new accounts or superusers were created.**

Because no authorized existing account has a known plaintext password, **manual login verification cannot be marked complete until an operator executes the safe recovery procedure below**.

---

## 7. Safe Recovery Procedure for Authorized Operator

To establish a known password for any of the accounts without altering code or database integrity:

1. **Initiate Reset**:  
   Navigate in your browser to `http://localhost:8000/accounts/forgot-password/`.
2. **Enter Email**:  
   Submit the registered email of the desired account (e.g., `owner@kaverifoods.local` or `admin_user@kaverifoods.local`).
3. **Retrieve OTP**:  
   Inspect the Docker console output:
   ```powershell
   docker compose logs web --tail 25
   ```
   Look for the 6-digit numeric verification code in the email message block.
4. **Submit Verification Code**:  
   Enter the code at `http://localhost:8000/accounts/forgot-password/verify-otp/`.
5. **Set Password**:  
   On `http://localhost:8000/accounts/forgot-password/reset/`, enter your chosen enterprise password (must meet Django validation: minimum 8 characters, alphanumeric/special characters).
6. **Verify Login & Logout**:  
   Return to `http://localhost:8000/accounts/login/` and log in using either the username or email. Then verify logout.

---

## 8. Remaining Production Blockers

1. **Production SMTP Relay Configuration**:  
   Real outbound email delivery is blocked until production SMTP server credentials (`EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_HOST`, and `DEFAULT_FROM_EMAIL`) are configured in `.env` and verified against a live mail server.
2. **Operator Password Provisioning**:  
   Live human operator logins require completing the self-service OTP recovery above to replace the unusable password markers with operator-managed credentials.
