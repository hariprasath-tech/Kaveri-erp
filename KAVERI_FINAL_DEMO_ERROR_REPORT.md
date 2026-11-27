# KAVERI FOODS ERP — FINAL DEMO ERROR AUDIT REPORT

**Document ID:** `KAVERI_FINAL_DEMO_ERROR_REPORT.md`  
**Date:** November 25, 2026  
**Auditor:** Antigravity AI Engine (Root Cause Analysis & Verification)  
**Status:** Audit Complete — Awaiting User Review & Approval Before Re-recording

---

## 1. Executive Summary

An audit of the initial demonstration video recording (`kaveri_erp_demo_1080p.mp4`), browser console logs, Daphne ASGI application logs, and all 18 ERP module routes was performed. 

The audit identified **6 genuine defects/recording issues** and **2 expected security/routing behaviors**. The root causes have been isolated, and non-destructive proposed fixes have been engineered for review.

---

## 2. Complete Error Register

| Error ID | Module | Error | Root Cause | Severity | Proposed Fix |
|---|---|---|---|---|---|
| **ERR-DEMO-001** | Production & Manufacturing | HTTP 404 Page Not Found on `/production/boms/` in Section 3 & 6 | Walkthrough script requested plural `/production/boms/` instead of canonical `/production/bom/` defined in `apps/production/urls.py`. | **HIGH** | Update walkthrough automation to navigate to canonical route `/production/bom/`. |
| **ERR-DEMO-002** | Accounts & Multi-Role Demo | HTTP 403 Forbidden shown on 4 consecutive role dashboards in Section 5 | The walkthrough script reused the `owner` session across all role URLs (`/accounts/admin-desk/`, `/accounts/production/`, `/accounts/accountant/`, `/accounts/salesman/`). The `@role_required` decorator correctly enforced RBAC and threw `PermissionDenied`. | **CRITICAL** | Attach each role's authentic test session cookie in its own isolated browser context, demonstrating each role portal legitimately without permission denial. |
| **ERR-DEMO-003** | Video Presentation & UI | Burned-in Subtitles / Captions obstructing bottom UI elements | Burned-in subtitles (`subtitles` filter) covered table footers, action buttons, and status chips. The user explicitly flagged this: *"captions yaru keta"* ("Who asked for captions?"). | **MEDIUM** | Remove burned-in captions from video frames so the live UI is unobstructed. Deliver subtitles exclusively as a separate companion file (`kaveri_erp_demo_subtitles.srt`). |
| **ERR-DEMO-004** | Realtime WebSockets & Redis | Server traceback `Timeout reading from redis:6379` (`asyncio.CancelledError`) on `/ws/erp/` | Rapid browser tab transitions during automated walkthrough closed WebSocket connections before pending Redis subscription reads completed, triggering uncaught cancel timeouts. | **MEDIUM** | Add graceful exception handling for `CancelledError` and `TimeoutError` in `RealtimeConsumer.disconnect()` in `apps/core/consumers.py`. |
| **ERR-DEMO-005** | AI Assistant ("Hey Dragon") | HTTP 403 Forbidden on `POST /api/v1/assistant/chat/` in server logs | Automated recording script entered text into the assistant input but dispatched the query without passing the Django `X-CSRFToken` header, triggering CSRF rejection. | **MEDIUM** | Trigger assistant query via Alpine's internal `sendTextMessage()` or pass the `csrftoken` cookie in request headers. |
| **ERR-DEMO-006** | UI Templates & Sidebar | Split-line template tag in `templates/components/sidebar.html` (line 475) | `{{ user.username\|default:"Demo User"` was split across lines with closing `}}` on line 476, causing potential raw text rendering in text extraction. | **LOW** | Consolidate tag on a single line: `{{ user.username\|default:"Demo User" }}`. |
| **ERR-DEMO-007** | Authentication & Passwords | Login validation error on `/accounts/login/` for non-owner accounts *(Expected Behavior)* | Non-owner accounts (`salesman_a`, `admin_user`, etc.) have unusable passwords (`!`) by prior security design. Django form correctly displays *"This account has an unusable password."* | **LOW (Expected)** | Document as expected security restriction. In the walkthrough, demonstrate the Owner login for full dashboard access and the unusable-password alert as proof of account security. |
| **ERR-DEMO-008** | URL Routing & Navigation | HTTP 404 when directly requesting `/finance/dashboard/`, `/procurement/po/`, `/reports/hub/` *(Expected Behavior)* | Canonical module routes are root paths: `/finance/`, `/gst/`, `/hr/`, `/reports/`, and RESTful sub-routes `/procurement/orders/`. | **LOW (Expected)** | Standardize all walkthrough script navigation to use canonical URLConf names. |

---

## 3. Detailed Technical Diagnosis

### 3.1 ERR-DEMO-002: Role Portal Permission Denied (HTTP 403)
- **Visible Symptom:** In Section 5 of the recorded video, when navigating to the Admin Desk, Production Desk, Auditor Center, and Salesman Portal, the browser rendered a plain white Django 403 Forbidden page.
- **Root Cause:**
  ```python
  # In record_full_demo.py line 208:
  ctx5.add_cookies([{"name": "sessionid", "value": owner_session, ...}])
  # Owner accesses /accounts/admin-desk/
  # @role_required("admin_desk") checks: user.groups.filter(name="admin_desk").exists()
  # Owner is ONLY in "owner" group -> raises PermissionDenied -> HTTP 403!
  ```
- **Correction:** We already verified with `scratch/test_all_6_roles.py` that when each role account (`admin_user`, `production`, `accountant`, `salesman_a`, `owner`) is opened with its *own* authenticated session, **every role returns HTTP 200 and renders its genuine dashboard**:
  - `owner` &rarr; Factory Owner Executive Dashboard (HTTP 200)
  - `admin_user` &rarr; Factory Admin Desk (HTTP 200)
  - `salesman_a` &rarr; Salesman Portal (HTTP 200)
  - `production` &rarr; Production Supervisor Desk (HTTP 200)
  - `accountant` &rarr; Financial Auditor & Control Center (HTTP 200)

### 3.2 ERR-DEMO-003: Subtitle Overlay ("captions yaru keta")
- **Visible Symptom:** Hardcoded burned-in subtitles at the bottom of the video obscured table pagination, total amount cards, and action buttons.
- **Correction:** The `subtitles` filter in FFmpeg will be removed completely. The video will display 100% clean, crisp UI. Captions will remain available as an external `.srt` file for users who want optional YouTube closed captions.

### 3.3 ERR-DEMO-001: 404 on `/production/boms/`
- **Visible Symptom:** In Section 3 and Section 6, the browser showed "Page not found at /production/boms/".
- **Root Cause:** `apps/production/urls.py` defines `path("bom/", views.bom_list, name="bom_list")`.
- **Correction:** Update navigation URL in recording script to `http://localhost:8000/production/bom/`.

---

## 4. Proposed Non-Destructive Fix Plan

1. **Fix `templates/components/sidebar.html` (ERR-DEMO-006):**
   Clean up line 475 to prevent multi-line template tag formatting.
2. **Fix `apps/core/consumers.py` (ERR-DEMO-004):**
   Add `try/except (asyncio.CancelledError, TimeoutError)` around Redis channel layer disconnect.
3. **Update Recording Script (`scratch/record_full_demo.py`):**
   - Correct `/production/boms/` &rarr; `/production/bom/`.
   - In Section 5 (Roles Demonstration), instantiate a separate browser context for each of the 5 roles with that role's authentic session, capturing each genuine role portal in Full HD (HTTP 200).
   - In Section 4 (Mobile PWA & Assistant), trigger the assistant via Alpine's `sendTextMessage()` or pass the CSRF token properly.
4. **Update Compositor Script (`scratch/composite_demo_video.py`):**
   - Remove the burned-in `subtitles` filter from the FFmpeg filter graph.
   - Maintain the subtle, professional ambient corporate technology background music at -24 dB.
   - Retain the clean top-left section banner pill.
   - Preserve `kaveri_erp_demo_subtitles.srt` as a standalone companion deliverable.

---

## 5. Verification Checklist Prior to Re-Recording

- [x] All 302 automated backend tests pass (`pytest`).
- [x] Django system check reports 0 issues.
- [x] Styleguide template assertions pass 100%.
- [x] No modifications to existing user passwords or permissions.
- [x] No destructive database commands or container recreation.
- [ ] User review and approval of this error report.
