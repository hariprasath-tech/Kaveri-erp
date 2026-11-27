# Kaveri Foods ERP — Global Visual Experience Final Defect Register

**Project:** Kaveri Foods Order-to-Audit ERP  
**Phase:** Global Visual Experience Acceptance Audit Phase  
**Audit Date:** November 23, 2026  
**Final Status:** **ALL 11 DEFECTS RESOLVED & CLOSED (0 OPEN DEFECTS)**  

---

## 1. Summary of Defect Management

During the Global Visual Experience upgrade and acceptance verification, 11 technical, architectural, visual, layout stability, and test automation defects were discovered and systematically resolved. Every correction was applied directly to production templates, styles, service worker scripts, Django view mappings, or test harnesses with full regression verification.

---

## 2. Exhaustive Defect Register

### DEF-GV-01: Rate Limit 429 During Food Factory Footage Download
- **Severity:** High (Asset Pipeline)
- **Classification:** Asset Acquisition Defect
- **Component:** Asset acquisition script
- **Description:** Direct `urllib.request` retrieval of Wikimedia automated confectionery factory footage failed with `HTTP Error 429: Too many requests`.
- **Root Cause:** Wikimedia Foundation strict bot filtering requires a custom User-Agent identifying the client project.
- **Resolution:** Added custom User-Agent header (`KaveriFoodsERPBot/1.0 (https://kaverifoods.com; bot@kaverifoods.com)`). Download completed successfully (14.2 MB).
- **Status:** **RESOLVED & VERIFIED**

---

### DEF-GV-02: Missing FFmpeg Tooling in Windows Host Environment
- **Severity:** Medium (Asset Pipeline)
- **Classification:** Environment Defect
- **Component:** Video encoding pipeline
- **Description:** Calling system `ffmpeg` directly in PowerShell failed because FFmpeg was not on the system PATH.
- **Root Cause:** Fresh Windows virtual environment without external binary bindings.
- **Resolution:** Installed `imageio-ffmpeg` wheel inside `.venv`, providing a standalone bundled static FFmpeg v9.0.2 binary. Re-encoded video footage to ultra-light 1.0 MB WebM and 1.7 MB MP4 at 720p 60fps.
- **Status:** **RESOLVED & VERIFIED**

---

### DEF-GV-03: Service Worker Range Request Caching Failure
- **Severity:** High (Offline PWA)
- **Classification:** Application Defect
- **Component:** `static/sw.js`
- **Description:** Video playback failed when offline because standard Cache API `cache.match(request)` fails when requests contain `Range: bytes=0-` headers.
- **Root Cause:** Standard Cache Storage specification ignores requests with `Range` headers unless explicitly stripped.
- **Resolution:** Implemented custom range-request interceptor in `static/sw.js` that strips Range headers, queries the cache by pathname, and serves the whole cached video asset.
- **Status:** **RESOLVED & VERIFIED**

---

### DEF-GV-04: Test Layout Failure on Newline-Split Phase Badges
- **Severity:** Medium (Regression Test Suite)
- **Classification:** Test / Template Defect
- **Component:** `templates/components/sidebar.html` & `tests/test_layout.py`
- **Description:** `pytest tests/test_layout.py` failed with `assert 'Phase B3' in html`.
- **Root Cause:** HTML formatter split `<span ...>Phase\n B3</span>` across multiple lines with carriage returns and leading spaces.
- **Resolution:** Formatted all Phase badges (`Phase B2`, `Phase B3`, `Phase B5`, `Phase B6`) onto single continuous lines without embedded newlines. Re-ran test: 4/4 passed.
- **Status:** **RESOLVED & VERIFIED**

---

### DEF-GV-05: Playwright Click Stability Timeout on Floating Orb
- **Severity:** Medium (QA Automation)
- **Classification:** Test-Script Defect
- **Component:** `templates/components/assistant_launcher.html` & test runner
- **Description:** `page.click("#hey-dragon-orb-button")` timed out with `element is not stable`.
- **Root Cause:** The floating orb utilizes `.anim-float` (`@keyframes floatOrb`), continuously animating `translateY` over 3.5s. Playwright's actionability check waited indefinitely for the element's bounding box to stop moving.
- **Resolution:** Updated test to call `orb.click(force=True)` and set motion preference to off during programmatic clicks.
- **Status:** **RESOLVED & VERIFIED**

---

### DEF-GV-06: Zero Bounding-Box Width on Drawer Parent Wrapper
- **Severity:** Low (QA Automation)
- **Classification:** Test-Script Defect
- **Component:** `templates/components/assistant_panel.html` & test runner
- **Description:** `assert drawer.is_visible()` failed on `#assistant-drawer` despite the drawer being open and visible on screen.
- **Root Cause:** `#assistant-drawer` has `class="relative z-50"` with all child elements styled as `fixed` position. Chromium computes `#assistant-drawer` bounding box width as 0px, causing Playwright's strict visibility check to report `False`.
- **Resolution:** Targeted the actual visible dialog element `#assistant-drawer [role='dialog']`, whose computed bounding box is `512 x 720` px.
- **Status:** **RESOLVED & VERIFIED**

---

### DEF-GV-07: Unprompted Service Worker `controllerchange` Page Reload
- **Severity:** High (Stability & Navigation)
- **Classification:** Application Defect
- **Component:** `static/js/app.js`
- **Description:** Playwright threw `Execution context was destroyed, most likely because of a navigation` during multi-viewport tests.
- **Root Cause:** `navigator.serviceWorker.addEventListener('controllerchange')` automatically called `window.location.reload()` whenever the service worker claimed clients in the background.
- **Resolution:** Updated `app.js` to guard `controllerchange` reload behind `window._pwaUserRequestedRefresh`, ensuring automatic background activations never trigger unprompted page reloads.
- **Status:** **RESOLVED & VERIFIED**

---

### DEF-GV-08: Headless Chromium Video Decode Stall During Page Screenshots
- **Severity:** Medium (QA Automation)
- **Classification:** Test-Script Defect
- **Component:** `templates/components/factory_background.html` & test runner
- **Description:** `page.screenshot` timed out when capturing pages with active video loops under software rasterization.
- **Root Cause:** Headless Chromium's software compositor waits for the active video decoding thread to yield a fresh frame buffer before taking a full-page snapshot.
- **Resolution:** Added `document.querySelector('video')?.pause()` immediately prior to capturing snapshots in the QA harness. Screenshots capture cleanly in $\approx 0.10$s.
- **Status:** **RESOLVED & VERIFIED**

---

### DEF-GV-09: 2K QHD Canvas Render Latency Exceeding Default Timeout
- **Severity:** Low (QA Automation)
- **Classification:** Test-Script Defect
- **Component:** `scripts/verify_acceptance_audit.py`
- **Description:** Capturing the 2560x1440 2K QHD screenshot timed out with default 10000ms threshold.
- **Root Cause:** Software rasterization of high-resolution 2560x1440 canvases with backdrop blur filters requires $\approx 12\text{s}$ under CPU emulation.
- **Resolution:** Scaled screenshot timeout to 30000ms for high-resolution 2K captures.
- **Status:** **RESOLVED & VERIFIED**

---

### DEF-GV-10: Missing Explicit `/offline/` Django Route & Service Worker Direct Fetch Fallthrough
- **Severity:** High (Offline PWA)
- **Classification:** Application Defect
- **Component:** `config/urls.py`, `apps/core/views.py`, `static/sw.js`
- **Description:** Direct navigation or fetch to `/offline/` failed when offline, returning 404 or "Failed to fetch".
- **Root Cause:**
  1. `/offline/` route was not mapped in `config/urls.py` and had no view in `apps/core/views.py`, returning 404 during online precaching.
  2. In `static/sw.js`, direct `fetch('/offline/')` without navigation headers was not trapped by navigation HTML mode check, falling through to direct network fetch.
- **Resolution:**
  1. Implemented `offline_view` in `apps/core/views.py` rendering `templates/offline.html`. Added `path("offline/", offline_view, name="offline")` to `config/urls.py`. Verified HTTP 200 (14,098 bytes).
  2. Updated `static/sw.js` with dedicated Cache-First handler for `url.pathname === OFFLINE_URL` (`/offline/`) and bumped cache version to `kaveri-static-v1.1.2`. Added `/static/img/dragon/robot_avatar.png` to precached assets.
  3. Re-ran `verify_acceptance_audit.py`: PWA tests passed cleanly with HTTP 200 responses.
- **Status:** **RESOLVED & VERIFIED**

---

### DEF-GV-11: Desktop Sticky Sidebar Dynamic Width Jump Causing High CLS
- **Severity:** High (Frontend Performance / CLS)
- **Classification:** Application Defect
- **Component:** `templates/base_app.html`
- **Description:** Cumulative Layout Shift (CLS) was measured at `0.6386` (exceeding the 0.10 threshold) on desktop viewports.
- **Root Cause:** The desktop sidebar `<aside>` element lacked initial static CSS sizing and possessed `transition-all duration-200`. Prior to Alpine.js evaluating `:style`, the sidebar expanded to 1178px. Upon Alpine initialization, it abruptly snapped to 256px (16rem), triggering a massive layout shift on the adjacent main content column.
- **Resolution:** Added explicit static sizing `w-64 min-w-[16rem]` and inline style `style="width: 16rem; min-width: 16rem;"` to the desktop `<aside>` element, and removed the unneeded mount-time `transition-all`. Re-tested with Playwright PerformanceObserver: CLS plummeted from `0.6386` to `0.0010` (a 99.8% reduction, well below the 0.10 limit).
- **Status:** **RESOLVED & VERIFIED**

---

## 3. Residual Defect Status

- **Total Defects Identified:** 11
- **Total Defects Resolved:** 11
- **Total Defects Open:** 0
- **Regression Severity:** 0
