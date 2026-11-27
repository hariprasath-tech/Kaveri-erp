# Kaveri Foods ERP — Global Visual Experience Offline PWA Test Report

**Test Suite:** Progressive Web App Offline & Network Resilience Audit  
**Script:** `scripts/verify_acceptance_audit.py` (SECTION 7)  
**Service Worker Version:** `kaveri-static-v1.1.2`  
**Execution Date:** November 23, 2026  
**Final Process Exit Code:** `0`  
**Status:** **100% PASSED (ACCEPTED)**  

---

## 1. Executive Summary

The Kaveri Foods ERP Progressive Web App (PWA) resilience audit verifies that static styles, fonts, core scripts, video backgrounds, fallback posters, official brand assets, and the offline fallback shell are fully cached and served reliably during network loss.

When connectivity drops:
1. The dynamic topbar network indicator transitions immediately to amber **Offline**.
2. Video media range requests are intercepted and served directly from cache without throwing `ERR_INTERNET_DISCONNECTED`.
3. Navigation and fetch requests for the `/offline/` shell return HTTP `200 OK` directly from the local Cache Storage.
4. When connectivity is restored, the status pill automatically switches back to emerald **Online**.

---

## 2. Test Execution & Results Matrix

| Test Case | Scenario / Condition | Expected Behavior | Actual Behavior | Result |
| :--- | :--- | :--- | :--- | :--- |
| **PWA-01** | Service Worker Registration & Scope | SW registered with scope `/` and active controller | SW active controller detected on fresh browser profile | **PASS** |
| **PWA-02** | Video WebM Precache Verification | `factory_bg.webm` present in cache `kaveri-static-v1.1.2` | Found in Cache Storage keys (1,005 KB) | **PASS** |
| **PWA-03** | Poster & Avatar Precache Verification | `factory_bg_poster.webp` and `robot_avatar.png` in cache | Both assets present in Cache Storage keys | **PASS** |
| **PWA-04** | Core CSS & JS Precache Verification | Compiled `app.css` and `app.js` present in cache | Both assets present in Cache Storage keys | **PASS** |
| **PWA-05** | Offline Fallback Shell Precached | `/offline/` present in cache `kaveri-static-v1.1.2` | Discovered in Cache Storage (18 total precached URLs) | **PASS** |
| **PWA-06** | Dynamic Topbar Status Offline Check | Disconnect network (`set_offline(True)`) | `#network-status-pill` text displays `'Offline'` with amber badge | **PASS** |
| **PWA-07** | Offline Media Range Request Serving | Fetch video chunk with `Range: bytes=0-1024` while offline | Intercepted by SW; returned HTTP status `200` from cache | **PASS** |
| **PWA-08** | Offline Fallback Page Served from Cache | Fetch `/offline/` while network is disconnected | Cache-First SW route returned HTTP status `200` | **PASS** |
| **PWA-09** | Network Reconnection Restores Online UI | Reconnect network (`set_offline(False)`) | `#network-status-pill` dynamically restores `'Online'` with emerald badge | **PASS** |

---

## 3. Detailed Technical Verification

### 3.1 Media Range Request Handling (`static/sw.js`)
Standard Service Worker implementations fail when handling HTML5 video elements offline because browsers attach a `Range: bytes=0-` header to media requests. The standard `Cache.match(request)` fails to match these requests.
In `static/sw.js`, the custom handler intercepts all range requests:
```javascript
if (url.pathname.startsWith('/static/video/') || url.pathname.endsWith('.webm') || url.pathname.endsWith('.mp4')) {
  event.respondWith(
    caches.open(CACHE_NAME).then(async (cache) => {
      const cleanRequest = new Request(url.pathname, { method: 'GET' });
      const cachedResponse = await cache.match(cleanRequest) || await cache.match(request);
      if (cachedResponse) {
        return cachedResponse;
      }
      return fetch(request).catch(async () => {
        const poster = await cache.match('/static/video/factory_bg_poster.webp');
        return poster || new Response('', { status: 404 });
      });
    })
  );
  return;
}
```
**Outcome:** Automated Playwright execution confirmed HTTP `200` response for range requests while offline.

### 3.2 Precached `/offline/` Fallback Route (`config/urls.py` & `apps/core/views.py`)
- Created `offline_view` in `apps/core/views.py` rendering `templates/offline.html`.
- Mapped `path("offline/", offline_view, name="offline")` in `config/urls.py`.
- Added dedicated Cache-First handler in `static/sw.js`:
```javascript
if (url.pathname === OFFLINE_URL) {
  event.respondWith(
    caches.open(CACHE_NAME).then(async (cache) => {
      const cached = await cache.match(OFFLINE_URL);
      if (cached) return cached;
      return fetch(request);
    })
  );
  return;
}
```

### 3.3 Preference Persistence Architecture
- **Storage Tier:** Browser-local (`localStorage.getItem('kaveri-dragon-assistant')`).
- **Rationale:** Factory floor environments frequently share user accounts across multiple physical hardware terminals (touch kiosks, ruggedized warehouse scanners, executive workstations). Persisting the AI assistant display preference locally per browser/device allows workstation-specific ergonomics without overwriting user accounts or causing cross-device configuration churn.
