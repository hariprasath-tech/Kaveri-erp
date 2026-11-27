# KAVERI FOODS ERP — GLOBAL VISUAL EXPERIENCE ARCHITECTURE AUDIT

**Audit Date:** November 23, 2026  
**Auditor:** Antigravity Senior Frontend Experience Architect  
**Objective:** Architecture review and implementation plan for Global Factory Video Background, Animated KAVERI Branding, Unified Typography/Alignment Design System, Glassmorphic Hey Dragon Assistant (with official robot avatar), and Assistant ON/OFF persistence.

---

## 1. FRONTEND ARCHITECTURE & TEMPLATE INHERITANCE

The Kaveri Foods ERP utilizes Django's template engine with Tailwind CSS, Alpine.js (3.14.8), HTMX (2.0.4), and a custom vanilla JavaScript runtime (`static/js/app.js` and `static/js/realtime.js`).

```
                    ┌─────────────────────────┐
                    │   templates/base.html   │
                    │   (Head, PWA, Toasts,   │
                    │    FOUC/Motion Script,  │
                    │   Offline Status Banner)│
                    └────────────┬────────────┘
                                 │
           ┌─────────────────────┴─────────────────────┐
           ▼                                           ▼
┌──────────────────────┐                    ┌──────────────────────┐
│ templates/base_app.  │                    │templates/base_public.│
│ html                 │                    │html                  │
│ (Shell: Desktop &    │                    │(Public Nav, Hero,    │
│  Mobile Sidebar,     │                    │ Footer, Styleguide,  │
│  Topbar, Main Column,│                    │ Auth Background)     │
│  Hey Dragon Launcher)│                    │                      │
└──────────┬───────────┘                    └──────────┬───────────┘
           │                                           │
  ┌────────┴────────┐                         ┌────────┴────────┐
  ▼                 ▼                         ▼                 ▼
ERP Pages      Dashboards                 Login Page      OTP/Reset Pages
(Masters,      (Salesman,                 (Cinematic      (Forgot Pass,
 Inventory,     Admin Desk,                Ken Burns       Verify OTP,
 Procurement,   Production,                Factory img)    New Password)
 QC, Prod.)     Accountant, Owner)
```

### Key Architecture Findings:
1. **Base Application Shell (`templates/base_app.html`):**
   - Encapsulates the entire authenticated application experience.
   - Contains the off-canvas mobile drawer, desktop sticky sidebar, topbar, content landmark (`max-w-7xl mx-auto`), and sub-footer.
   - Currently includes `templates/components/assistant_launcher.html` and `templates/components/assistant_panel.html` on lines 115–116.
   - **Target for Global Video Background:** Inserting a shared, non-intrusive background video layer with an ambient translucent overlay directly inside `base_app.html` ensures all 14 ERP modules instantly receive the realistic factory background without duplicating video elements.
2. **Public Base Shell (`templates/base_public.html` & `login.html`):**
   - `templates/accounts/login.html` possesses an approved cinematic manufacturing atmosphere utilizing `factory_production.webp`, Ken Burns zoom, and dark atmospheric emerald overlays.
   - **Constraint Respected:** The login-page factory image and animations will remain completely unchanged.
3. **Static Asset Structure:**
   - Static CSS: `static/css/tokens.css`, `static/css/fonts.css`, `static/css/motion.css`, `static/css/app.css` compiled to `static/dist/app.css`.
   - JavaScript: `static/js/app.js` (theme, motion, toast, offline, pwa), `static/js/realtime.js` (WebSockets), `static/js/assistant/` (voice engine, audio processor, lexicon).
   - Icons: `static/img/icons/icon.svg`, `favicon.png`, `icon-192.png`, `icon-512.png`.

---

## 2. PWA MANIFEST & SERVICE WORKER CACHE AUDIT

- **Manifest:** `static/manifest.webmanifest` is linked in `base.html` line 30.
- **Service Worker:** `static/sw.js` served at `/sw.js` via `apps.core.views.service_worker_view`.
- **Current Cache Strategy:**
  - `CACHE_NAME`: `'kaveri-static-v1.0.0'`
  - Pre-caches core CSS, icons, HTMX, Alpine, and `/offline/`.
  - Network-first for HTML navigations with offline HTML fallback.
  - Stale-while-revalidate for `/static/` assets.
- **Offline Video Background Opportunity:**
  - The service worker must be updated to cache `factory_bg.webm` and `factory_bg.mp4` along with static image fallbacks after the first online load.
  - Range request handling: Video streaming often requests partial content (`206 Partial Content`). The service worker fetch event must support cached video responses cleanly without corrupting the media cache.
  - An application-wide network status indicator must be prominently displayed in the topbar and base banner to reflect live application connectivity.

---

## 3. IDENTIFICATION OF ALL 14 ERP MODULES

The ERP architecture divides operations into 14 distinct functional domains exposed in `templates/components/sidebar.html`:

| # | Module Name | Route Prefix | Current Implementation Status | Layout Characteristics |
| :---: | :--- | :--- | :--- | :--- |
| **1** | **Executive Dashboard** | `/accounts/landing/` | Live | Multi-card grid, role portals, quick actions |
| **2** | **Master Data** | `/masters/` | Live (Batch 2) | Data tables, mobile product cards, filter bars |
| **3** | **Excel & CSV Imports** | `/imports/` | Live (Batch 1) | Drag-and-drop file uploaders, mapping tables |
| **4** | **Inventory Management** | `/inventory/` | Live (Batch 2) | Stock balance cards, FIFO batch registers, ledger |
| **5** | **Procurement & Purchasing**| `/procurement/` | Live (Batch 3) | Multi-line PO forms, GRN registers, 3-way match |
| **6** | **Quality Control & Lab** | `/qc/` | Live (Batch 3) | Lab test parameters, moisture tolerances, certificates|
| **7** | **Production & Manufacturing**| `/production/` | Live (Batch 3) | BOM formulations, cost-masked recipes, yield logs |
| **8** | **Sales & Customer Orders** | `/accounts/salesman/` | Role Landing Active | Order booking forms, territory credit tracking |
| **9** | **Dispatch & Logistics** | `/accounts/admin-desk/`| Role Landing Active | Gate passes, vehicle loading, shipment manifests |
| **10**| **Finance & Accounting** | `/accounts/accountant/`| Role Landing Active | Financial audit summaries, tax provisions |
| **11**| **GST & Tax Compliance** | `/accounts/accountant/`| Role Landing Active | HSN tax ledgers, intra-state CGST/SGST splits |
| **12**| **General Ledger & Cash** | `/accounts/accountant/`| Role Landing Active | Journal vouchers, cash/bank accounts |
| **13**| **Order-to-Audit Traceability**| `/accounts/owner/` | Role Landing Active | End-to-end audit chain from batch to invoice |
| **14**| **Settings & Diagnostics** | `/styleguide/`, `/settings/`, `/healthz/` | Live | Component library, system health, assistant settings |

---

## 4. BRANDING & ASSET DISCOVERY AUDIT

### 1. KAVERI Branding:
- Currently defined as plain text `<span class="font-display font-bold ...">Kaveri Foods</span>` in `sidebar.html` (line 18), `topbar.html` (line 27), `base_public.html` (line 11), and `login.html` (line 15).
- Requires an elegant, non-distracting **continuous metallic/golden shine effect** using lightweight CSS keyframe gradient shifting (`background-clip: text`), maintaining high contrast in both light and dark themes.

### 2. Official Hey Dragon Robot Character Asset:
- Thorough search of local filesystem identified the exact user-supplied reference robot image at:
  `C:\Users\aksha\OneDrive\Pictures\Screenshots\Screenshot 2026-11-23 090441.png`
- **Asset Description:** A high-end 3D rendering of a futuristic white robot assistant with a rounded head, dark glossy face screen, glowing cyan smiling eyes and mouth, floating smoothly.
- **Action Plan:** Extract, crop, clean background transparency (RGBA), and create optimized WebP/PNG assets in `static/img/dragon/` for idle, listening, thinking, speaking, and error states.

### 3. Factory Video Background Asset:
- Authentic food manufacturing footage identified and downloaded from verified open archive:
  - Video shows automated confectionery and savory extrusion, conveyor transport, and pouch packaging into cartons.
  - Video duration: Continuous natural motion.
  - Using static FFmpeg (`.venv/Lib/site-packages/imageio_ffmpeg/binaries/...`), we will create a tailored, seamless 12–15 second loop encoded in:
    - `static/video/factory_bg.webm` (VP9, ~1.8 MB, high compression, 60fps)
    - `static/video/factory_bg.mp4` (H.264 fallback, ~2.2 MB)
    - `static/video/factory_bg_poster.webp` (instant poster fallback)

---

## 5. DESIGN TOKENS, TYPOGRAPHY & ALIGNMENT DEFECT REGISTER

### Current Problems Identified Across Modules:
1. **Font Sizing & Readability:**
   - Table headers (`0.75rem / 12px`) and table data cells (`0.875rem / 14px`) sometimes lack proper contrast or cause character-by-character text wrapping when container widths shrink.
   - Form input fields on mobile trigger Safari/Chrome auto-zoom when text size is below `16px`.
2. **Component Alignment & Spacing Inconsistencies:**
   - Some card headers use `p-3.5` while others use `p-6`.
   - Button heights vary between `36px` and `44px`, violating mobile touch target standards ($\ge 44\text{px}$).
   - Hey Dragon launcher in mobile viewports was positioned such that it overlapped bottom buttons or tables (documented in user screenshot `Screenshot 2026-11-23 045845.png`).

### Standardized Design Tokens Plan (`static/css/tokens.css`):
- **Page Titles:** `font-display font-bold text-2xl sm:text-3xl tracking-tight text-ink`
- **Section Headings:** `font-display font-bold text-lg sm:text-xl text-ink`
- **Card Headings:** `font-sans font-semibold text-base text-ink`
- **Body Text:** `font-sans text-sm sm:text-base text-ink leading-relaxed`
- **Table Text:** `font-sans text-sm text-ink`, numeric values strictly `font-mono whitespace-nowrap`
- **Form Labels:** `font-sans font-medium text-xs sm:text-sm text-ink uppercase tracking-wider`
- **Inputs & Controls:** Minimum height `44px` on mobile, `40px` on desktop, `text-base sm:text-sm`, consistent border and ring focus states (`ring-emerald-600/40`).

---

## 6. HEY DRAGON GLASSMORPHISM ARCHITECTURE

### Floating Bubble:
- Position: `fixed bottom-6 right-6 z-40`.
- Outer Container: iPhone-inspired circular glassmorphism orb (`backdrop-blur-xl bg-white/20 dark:bg-black/30 border border-white/40 dark:border-white/10 shadow-warm-lg`).
- Inner Content: Centered robot avatar image (`w-12 h-12`) with ambient radial backlighting glow.
- State Visual Indicators:
  - **Idle:** Subtle floating oscillation animation (`translateY(-4px)` to `translateY(4px)` over 3s) with soft cyan eye glow.
  - **Hover:** Gentle scale-up (`scale-105`) with intensified glass reflection.
  - **Listening:** Pulsing emerald acoustic ring (`animate-ping`) when microphone is actively listening.
  - **Thinking:** Rotating blue-green cyan orb ring.
  - **Speaking:** Audio wave visualizer pulse.
  - **Error:** Subtle amber glow.
  - **Disabled:** Completely hidden via Settings toggle.

### Chat Panel:
- Slide-over glassmorphic drawer (`w-full sm:w-[420px] bg-surface/90 dark:bg-surface/85 backdrop-blur-2xl border-l border-line shadow-2xl`).
- Displays robot avatar in the header and assistant response speech bubbles.
- Preserves all existing speech recognition, voice synthesis, and query capabilities.

---

## 7. ASSISTANT ON/OFF SETTINGS ARCHITECTURE

1. **Storage & Persistence:**
   - Stored in `localStorage.getItem('kaveri-dragon-assistant')` (`'on'` by default).
   - Synced via custom event `'assistant-setting-changed'`.
2. **Dedicated Settings UI:**
   - Accessible via `/settings/` and the user profile dropdown.
   - Toggle switch: **Hey Dragon AI Assistant: ON / OFF**.
3. **Execution Safety:**
   - When set to `'off'`:
     - The floating bubble is removed from DOM/view (`x-show="assistantEnabled"`).
     - CSS animations are halted.
     - Microphone stream is immediately released/aborted; wake-word engine is stopped.
     - Chat history remains intact in session memory.

---

## 8. IMPLEMENTATION RISKS & MITIGATION PLAN

| Risk | Impact | Likelihood | Mitigation Strategy |
| :--- | :--- | :---: | :--- |
| **Video Playback Performance on Low-End Devices** | High CPU/GPU usage, battery drain | Medium | Use lightweight WebM (< 2MB), pause on background tab (`document.hidden`), disable video when `prefers-reduced-motion: reduce` or `data-motion="off"`, fallback to static WebP poster. |
| **PWA Service Worker Offline Video Caching** | Cached video fails on range requests or exceeds cache quota | Low | Add partial-content (206) cache streaming handler in `sw.js`. Pre-cache both WebM and static poster image during initial visit. |
| **Layout Legibility over Video Background** | Text contrast degraded by video movement | High | Implement deep translucent surface overlay (`bg-bg/94 dark:bg-bg/92 backdrop-blur-md`) so content cards maintain high WCAG 2.2 AA contrast while subtle factory machinery remains visible. |
| **Hey Dragon Mobile Element Overlap** | Floating button covers bottom tables or action bars | Medium | Enforce safe viewport margins (`bottom-6 right-6`), add `pb-24 lg:pb-8` to main scroll container, and ensure touch targets don't intercept scrolling. |
| **KAVERI Shine Distraction** | Moving shine distracts enterprise operators | Medium | Use subtle linear gradient with long duration (6s), smooth shimmer sweep, and honor reduced-motion flags. |

---
*Audit complete. Ready to proceed to Phase 2: Global Factory Video Background & Offline Support.*
