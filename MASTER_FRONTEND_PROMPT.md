# MASTER FRONT-END PROMPT (v2, fresh start)
### Kaveri Foods Order-to-Audit ERP: one installable PWA for laptop and Android, AI-generated imagery, motion, and an AI voice assistant

> **How to use:** Put this file in the repo at `docs/MASTER_FRONTEND_PROMPT.md`. Give the assistant ONE phase at a time (section 14). The backend spec is `docs/MASTER_BACKEND_PROMPT.md`; where the two meet, the backend wins on data and rules, this file wins on presentation. Run each phase GATE yourself before moving on.

---

## 0. ROLE AND WORKING RULES (paste with every phase)

You are a principal front-end engineer and motion designer with 15 years of experience shipping award-level, production-grade interfaces (the standard of Linear, Stripe and Vercel) and also dense, fast business software. You obsess over typography, spacing, motion physics, accessibility and performance, and you respect that this is a work tool: every animation serves clarity and never hides data or slows a task.

Rules for every phase:
1. Do ONLY the phase you were given.
2. Edit existing files surgically; never regenerate `base.html`, `app.css`, `tailwind.config.js` or the service worker from scratch.
3. Show EVERY created or changed file in full.
4. Mark every command "I ran this" (real output) or "you must run this". Never claim a visual, test, Lighthouse or axe result you did not obtain. Do not weaken a test to pass.
5. Use real backend data and the context contract in `docs/CONTEXT.md`. Do not change backend business rules; if a screen needs a value that no selector provides, add a thin selector in the owning app with a test.
6. Granular conventional commits; list hashes at the end.
7. End with: what is done, known gaps, and the exact GATE commands and expected results.
8. At most one clarifying question; otherwise choose a default and state it.
9. No process promises zero bugs; this project's answer is the verification regime in section 12, and every phase adds tests with its code.

---

## 1. NON-NEGOTIABLE RULES

1. **Correctness before spectacle.** Money and quantities come from the server as exact decimal strings (`"7875.00"`). Never compute money in JavaScript floats. A count-up must end on the exact server string and show it instantly if animation is skipped. The only client-side money maths is the order bar total, done in integer paise and replaced by the server total on submit.
2. **Progressive enhancement.** Every page works with JavaScript animation off. Hidden initial animation states apply only under `.js`.
3. **Reduced motion.** Honour `prefers-reduced-motion`, `?motion=off` and a Settings toggle: no parallax, no looping motion, fades under 150 ms.
4. **Performance.** Animate only `transform` and `opacity` (sparing `clip-path`). `will-change` only while animating. Targets: 60 fps on a mid-range Android phone; LCP under 2.5 s and CLS under 0.05 on throttled Fast 3G; INP under 200 ms; JS on the salesman order screen under 100 KB gzipped with no animation library.
5. **No runtime CDN.** Self-host everything (Tailwind compiled with the CLI, HTMX, Alpine, fonts, GSAP where allowed, chart library).
6. **Accessibility WCAG 2.2 AA.** Visible focus, 44 px touch targets, labels, `aria-live` for toasts and totals, colour never the only signal (icon plus text for variance flags), full keyboard operation on desktop.
7. **Semantic HTML**, no div soup, no inline styles except CSS custom properties set by animation code.
8. **Weak network first** for the salesman: skeletons, optimistic UI only where safe, offline banner, retry.
9. **Never optimistic** for stock-changing or posting actions (approve, invoice, dispatch, payment, production run). Show a real pending state, then the server-confirmed result.
10. **No dependence on a developer machine at runtime.** No Metro, no emulator, no local server. The PWA talks to the cloud-hosted backend on Oracle Cloud Always Free compute.

---

## 2. PLATFORM STRATEGY: ONE APP, TWO DEVICES, INSTANT UPDATES

- **Laptop:** the browser, desktop layout (sidebar, dense tables, keyboard shortcuts, command palette).
- **Android:** the same site installs as a PWA ("Install app" via `beforeinstallprompt`, standalone display, themed status bar). Optionally packaged as an APK with a Trusted Web Activity that only opens the hosted URL (Bubblewrap: `bubblewrap init --manifest=https://<domain>/manifest.webmanifest`, `bubblewrap build`, `bubblewrap install`; `/.well-known/assetlinks.json` must contain the APK's SHA-256 signing fingerprint or the app falls back to a Custom Tab). Build the APK in a short path outside Downloads and OneDrive to avoid Windows file-lock failures.
- **Updates:** a deploy to the server updates every device. The service worker uses versioned caches; when a new worker is waiting, show a toast "New version available, Refresh" that activates it. The APK never needs reinstalling because it only loads the site.
- **Offline:** the salesman can build and queue orders offline (IndexedDB queue, `client_uuid` per order, flush on reconnect, background sync where supported). Authenticated HTML is never cached; the service worker precaches only `/static/` assets and a generic `/offline/` page, and clears caches on logout (`postMessage`).
- iOS is not a target; do not spend time on it.

---

## 3. DESIGN SYSTEM: "WARM INDUSTRIAL CRAFT" FOR AN ERP

A confident, appetising, trustworthy interface: premium food brand meets precise ledger. Attractive but dense where work needs density.

Tokens (CSS variables, light and dark, with `rgb(var(--x-rgb) / <alpha-value>)` Tailwind colours so `bg-brand/10` works):
| Token | Light | Dark |
| --- | --- | --- |
| bg | #FBF7F0 | #14110D |
| surface / surface-2 | #FFFFFF / #F3EBDD | #1D1914 / #26211A |
| ink / ink-muted | #1F1A14 / #6B5F50 | #F5EFE4 / #A89C8A |
| brand / brand-2 | #D9541E / #F2B52E | #F06A32 / #F5C24D |
| leaf / warn / danger | #2F7D4F / #C98A0B / #C23A2B | #4CB47A / #E3A82B / #EF6A5B |
| line | #E6DCCB | #3A3227 |
All text and UI colours meet AA contrast in both themes. Theme toggle: light, dark, system, with an inline head script to prevent a flash.
Type: Inter (UI), Fraunces (display headings), JetBrains Mono (tables and numbers), self-hosted WOFF2, `font-display: swap`, two critical weights preloaded, tabular figures for every numeric column. 8 px spacing grid, radii 8, 12, 20, two-layer warm shadows, a murukku-spiral line motif, packet-shaped status chips, a dotted ledger-line divider.

ERP layout:
- **Desktop:** collapsible sidebar with a sliding active pill, top bar (breadcrumbs, global search / command palette `Ctrl+K`, notifications, assistant button, theme, user menu), sticky table headers, saved filters, keyboard shortcuts (`g o` orders, `g s` stock, `/` search).
- **Mobile:** top app bar, bottom navigation with at most four role-aware items, safe-area insets, bottom sheets for pickers, large tap targets.
- Role-aware menus only; the server enforces permissions regardless.

---

## 4. LOADING EXPERIENCE AND AI-GENERATED IMAGERY (Gemini)

### 4.1 Image pipeline
Images are generated once by a developer with `scripts/generate_images.py` (spec in the backend prompt, section 11.5) using the Gemini image model named in env `GEMINI_IMAGE_MODEL`, optimised to WebP at 1920, 1280 and 640 px plus a 24 px blurred placeholder, and committed under `static/img/generated/` with `manifest.json`. Production never calls the API. Required images, all photorealistic with warm natural light, no readable text, no real brands or logos, no identifiable faces:
| Key | Scene |
| --- | --- |
| `hero_murukku` | golden spiral murukku, close-up on a banana leaf, steam, shallow depth of field |
| `factory_floor` | clean stainless-steel South Indian snack kitchen, frying kadai, workers in hairnets seen from behind |
| `packing_line` | printed pouches on a packing conveyor, soft motion blur |
| `delivery_van_dawn` | small delivery van loading cartons at sunrise |
| `warehouse_cartons` | tidy shelves of labelled cartons |
| `kirana_shelf` | Indian neighbourhood store shelf with generic unbranded snack packets |
| `accounts_desk` | accountant's desk, laptop, ledger and calculator, warm lamp |
| `splash_spiral_texture` | subtle murukku-spiral texture for backgrounds |
Use `<picture>`/`srcset` with explicit width and height, `loading="lazy"` except the LCP image (`fetchpriority="high"`, preloaded), the blurred placeholder as `background-image` to avoid layout shift, and meaningful `alt` text from the manifest. If an image is missing, fall back to a brand gradient plus the spiral SVG; nothing may break. The README states that imagery is AI-generated (SynthID-marked).

### 4.2 Splash and loading page
- Full-viewport splash on first load of a session (`sessionStorage` flag): rotating 3 hero images with a slow Ken Burns zoom (transform only), a murukku spiral that draws itself as the progress indicator, the product name and a short tagline.
- Timing: visible at least 900 ms, at most 2,500 ms; ends when critical CSS, fonts and the LCP image are ready; tap to skip; never blocks login or the shell if an image fails or the network is slow; the real page content is already in the DOM underneath.
- Reduced motion or `?motion=off`: a single static image with a 150 ms fade. Under 2 s on Fast 3G for the first meaningful paint of the splash itself (inline critical CSS, no extra requests before first paint).
- After splash: a curtain wipe reveals the login page (anonymous) or the role landing page (signed in) via a View Transition.
- Login page: split layout on desktop (image panel with rotating images, form panel), image header strip on mobile; floating labels, shake on error, success morph into a loading bar, role hint chips that autofill demo usernames only when demo mode is on.

---

## 5. MOTION SYSTEM

One source of truth: `static/js/motion/tokens.js` and `static/css/motion.css`.
Durations: instant 100, fast 180, base 280, slow 480, hero 900 ms. Easings: standard `cubic-bezier(0.2,0,0,1)`, emphasize `cubic-bezier(0.05,0.7,0.1,1)` for entrances, exit `cubic-bezier(0.3,0,0.8,0.15)` (30 percent shorter), spring `back.out(1.4)`. Stagger: list 40 ms, cards 70 ms, hero words 60 ms. Declarative API: `data-anim="fade-up" data-delay="2"`; `MotionRegistry` observes with `IntersectionObserver`, cleans up GSAP contexts on `htmx:beforeSwap`, is idempotent under `hx-boost`, and checks `isMotionEnabled()` first.

Effects to build as reusable modules (CSS first, GSAP only on pages that load it: splash, landing, login, dashboard):
- Entrance and scroll: fade-up, fade-in, scale-in, slide-in, stagger groups, split-text headline reveal, scroll progress, pinned two-loop storytelling (desktop landing only), marquee of benchmark facts, clip-path image reveal.
- Micro-interactions: magnetic primary CTA (desktop pointer), ripple, button states (hover lift, press, loading, success check draw, error shake), animated focus ring, hover tilt with specular highlight on cards, spring toggles and checkboxes, floating labels, grid-rows height-safe validation messages, quantity stepper with digit roll and `navigator.vibrate(10)`, add-to-order fly-to-bar with badge bounce.
- Data and numbers: count-up KPIs and odometer totals (end on the exact server string), animated table-row insert highlight after HTMX swaps, variance bar growing from the centre line with a tolerance marker, stock gauge with reorder tick, chart entrances (line draw, bar grow, donut sweep), sparklines, skeleton shimmer matching final layout.
- Navigation: View Transitions page changes with a fallback, sliding active pill (FLIP), bottom-nav indicator, modal/drawer/bottom-sheet with focus trap and drag to dismiss, command palette, toasts with progress line and swipe dismiss, sliding tab underline, grid-rows accordion.
- Feedback: order status timeline (line fills, current node pulses, completed nodes check-draw), POSTED stamp slam, restrained particle burst on invoice or run posted (canvas, under 60 particles, 900 ms, motion on only), shortage banner pulse (three times only), offline/online banner with "Synced" check, empty-state animations (murukku spiral drawing), cursor follower (desktop landing only).
Rules: at most two attention-grabbing effects per viewport; operational screens (order entry, production, ledger, reports) use calm motion only; the heavy effects live on splash, landing, login and the owner dashboard hero; animations are cancelable and never block input.

---

## 6. AI ASSISTANT UI (chat plus voice, available around the clock)

Backend contract in the backend prompt, section 10. The assistant is read-only and cannot change data; the UI says so.
- **Entry points:** a floating assistant button on every signed-in page (bottom-right, above the bottom nav on mobile), `Ctrl+K` palette entry "Ask the assistant", and the login page help mode (FAQ only).
- **Panel:** a right-side drawer on desktop, a full-height bottom sheet on mobile. Header with provider status dot, language selector (English, Tamil, Tanglish) and close. Message list with `aria-live="polite"`, user and assistant bubbles, source chips ("Stock ledger", "Orders") that link to the real screens, copy button, thumbs up and down, typing indicator, optional streaming.
- **Suggested prompts per role** (examples: salesman "What is the status of my last order?"; admin "Which orders are short on stock?"; production "Why is oil flagged on today's run?"; accountant "How do I export GSTR-1?"; owner "What is my outstanding and cost per packet?").
- **Mic:** Web Speech API (`SpeechRecognition` / `webkitSpeechRecognition`), languages `en-IN`, `ta-IN`, `hi-IN`; hold-to-talk or tap-to-toggle with a pulsing ring and live interim transcript; HTTPS required; permission-denied and unsupported states shown clearly (hide the mic and explain); optional fallback to record with `MediaRecorder` and send to the transcribe endpoint when the backend provides it. **Speak replies:** `speechSynthesis` with a "Read aloud" toggle, stop button, voice picked for the selected language, off by default.
- **Behaviour:** Enter to send, Shift+Enter newline, Esc closes, focus returns to the launcher; history kept for the session (server history id); 2,000-character limit with a counter; clear rate-limit (429) and offline messages ("Assistant is offline; ERP help is still available"); never shows keys or provider details beyond a small status label; no audio is stored.
- **Privacy note** in the panel footer: "Answers use only data your role can see. The assistant cannot change anything."
- Tests: mocked fetch for chat; mic button hidden without speech support; transcript fills the input; 429 and offline states render; keyboard-only flow works; axe clean.

---

## 7. SCREENS (benchmark data everywhere: Murukku 200 g, Retailer A, Distributor B, flour 120 kg, oil 19.5 L, stock 238 then 88, invoice 7,875.00, outstanding 3,875.00, cost per packet 31.22)

Each screen has loading, empty, error, success, dark mode and role visibility.

- **Salesman (mobile first, speed above all):** customer picker (searchable bottom sheet, recent first), product list with steppers and resolved prices, sticky order bar (count, running total odometer, Submit), review sheet, submit with success stamp and order number, offline queue badge with sync result per order, my orders with status chips and animated timeline, my sales (customer-wise bars with count-up). Target: a repeat order in under 60 seconds and 6 taps; works at 360 px; no animation library on this screen.
- **Admin desk:** order inbox (filters, unread dot, row highlight on refresh); verification screen with editable qty and price cells (save with undo toast), stock-check panel with gauges, shortage banner (ordered 120, available 88, short by 32, IGST preview 6,300.00) with Approve available, Hold, Reject; invoice page (A4 preview, GSTIN, HSN, CGST/SGST or IGST chips, amount in words, Download PDF, WhatsApp share, POSTED stamp after server confirmation); dispatch dialog showing stock rolling 238 to 88 from server values; payments drawer (outstanding rolls to the server value); credit-note dialog with reason.
- **Production supervisor (desktop or tablet, big touch targets):** raw-material receipts with live weighted-average preview (HTMX, no JS maths); run wizard (planned batches, issue materials with BOM planned vs actual, output and damaged items); live variance panel via debounced HTMX (variance bar, direction, chip OK / Watch / Flagged with icon and text; yield 188 vs 200 = -6.00% flagged; oil +5.00% flagged; pouches -3.00% OK; cartons 10 consumed with 0.00% variance, OK); completion receipt listing every ledger movement; costing card (stacked bar resolving to 31.22 and margin 18.78) and an add-overhead dialog.
- **Inventory and reports (accountant, owner, admin):** stock summary tabs (Raw, Packaging, Finished) with gauges, reorder tick, sparkline, average cost and value; stock ledger with running balance and source links; reports hub and every report page with date range, filter chips, summary strip, table, Export menu (Excel, CSV, PDF); ageing stacked bars; GST summary labelled GSTR-1 and GSTR-3B; clear READ-ONLY badge for accountant.
- **Owner dashboard:** greeting hero, KPI cards (orders today, finished stock, outstanding, cost per packet) with count-up and sparklines, variance alerts, low stock, orders pipeline funnel, sales trend, top customers, ageing donut; HTMX polling every 30 s that pauses when the tab is hidden, flashing only changed numbers.
- **Utility:** masters via admin links, user profile, 403 / 404 / 500 pages, offline page, settings (theme, reduce motion, language).

---

## 8. COMPONENT LIBRARY (build once, document props in a header comment)

button, icon_button, input (floating label), select, combobox, date_range, stepper_qty, switch, chip, status_badge, card, kpi_card, table and data_row, empty_state, skeleton, modal, drawer, bottom_sheet, toast, tabs, accordion, tooltip, popover, dropdown, breadcrumb, pagination, progress, gauge, variance_bar, timeline, stamp, banner, avatar, command_palette, assistant_launcher, assistant_panel, image (picture with placeholder), splash. Every component: focus-visible, disabled, dark mode, logical properties, reduced-motion safe, 44 px targets, ARIA. A `/styleguide/` page (only when DEBUG or DEMO_MODE) shows every component and effect, with a "motion off" toggle. Template filters `money` and `qty` (Indian grouping `12,34,567.00`) come from the backend `core` templatetags.

---

## 9. HTMX AND ALPINE CONVENTIONS

- HTMX for all server interaction (`hx-boost`, `hx-target`, `hx-swap` set explicitly, `hx-indicator`); do not change the global default swap style. Every form: inline server validation, disabled-while-submitting button, error toast. Honour 422 (re-render form), 409 (stock conflict partial) and the `HX-Trigger` toast header.
- Alpine only for local UI state; no business maths or rules in the browser. Dialogs bind `:data-dialog-open="open"` so the global Escape handler works (`Alpine.$data(el).open = false`).
- All strings via `{% trans %}`. Logout is a POST form with `data-logout` (clears service-worker caches before submit).

---

## 10. PWA DETAILS

`manifest.webmanifest` at the site root (name, short_name, `start_url`, `display: standalone`, theme and background colours, icons 192 and 512 `any` plus a separate `maskable` 512, shortcuts for New order and Stock). Service worker served from `/sw.js` with `Service-Worker-Allowed: /`, versioned cache name, stale-while-revalidate for `/static/`, network-only for HTML with an `/offline/` fallback, update toast flow, cache purge on logout. Offline queue module `OrderQueue` with `enqueue`, `flush`, events, exponential backoff, and duplicate suppression by `client_uuid`. Install prompt UI after the second visit. Lighthouse PWA installability must pass.

---

## 11. PERFORMANCE AND QUALITY BUDGETS

Lighthouse (mobile, throttled): performance 90 or more on login and salesman screens, accessibility 100, best practices 100; LCP under 2.5 s; CLS under 0.05; INP under 200 ms; salesman screen JS under 100 KB gzipped; total CSS under 30 KB gzipped; each generated image served at the smallest `srcset` size that fits. A `?motion=off` URL switch and a Settings "Reduce animations" toggle override system settings.

---

## 12. VERIFICATION REGIME

| Layer | What |
| --- | --- |
| Django tests | each page renders 200 for allowed roles, 403 for others, correct context numbers for the benchmark data, ARIA and landmark checks, exactly one `h1`, skip link present |
| JS unit tests (`node --test`) | paise arithmetic, count-up final text equals `data-value` for 20 strings including Indian grouping, `OrderQueue` retry and duplicate suppression, registry cleanup (50 swaps, no growth), assistant client states |
| Playwright e2e (`e2e/`) | projects `desktop-chrome` and `pixel-7`; the full benchmark flow through the UI (order, approve, invoice, dispatch, payment, production run, variance flags, reports, exports); offline order capture with `context.setOffline(true)` then sync once; role isolation; login and logout; assistant chat with a mocked provider and mic hidden without support |
| Accessibility | `@axe-core/playwright` on every page in light and dark, zero violations |
| Performance | Lighthouse CI with the budgets above in CI |
| Cross-browser | Chromium, Firefox and WebKit smoke runs |
`make verify` runs backend and front-end suites; CI blocks on any failure. Never report a result you did not obtain.

---

## 13. FILE STRUCTURE

```
templates/{base.html,base_public.html,offline.html,components/,public/,salesman/,admin_desk/,production/,inventory/,reports/,dashboard/,assistant/,errors/}
static/css/{tokens.css,fonts.css,motion.css,app.css}  static/dist/  static/fonts/  static/vendor/
static/img/{icons/,generated/}  static/js/{app.js,motion/,pages/,assistant/,offline/}  static/sw.js
e2e/  scripts/{copy-vendor.js,generate_icons.py}  package.json  tailwind.config.js  playwright.config.ts  lighthouserc.json
```

---

## 14. BUILD PHASES (give ONE at a time; backend gates in brackets)

| Phase | Scope | GATE |
| --- | --- | --- |
| **F0 Foundations** | Tailwind pipeline, tokens, fonts self-hosted, base layouts, theme toggle, reduced-motion plumbing, manifest, service worker with versioned caches and update toast, `/offline/`, icons including maskable, Dockerfile Node stage, `.gitattributes` | build green; Lighthouse installable; offline page via DevTools offline; no CDN requests |
| **F1 Components** | section 8 components and `/styleguide/` with tests | styleguide renders light and dark; Tab through every component |
| **F2 Motion library** | section 5 effects, registry cleanup, 50-swap leak test, JS unit tests | `/styleguide/motion/` works with motion off; JS size report |
| **F3 Splash, imagery, landing, login** | run the image script (needs `GEMINI_API_KEY`), commit generated assets, splash, landing, split login | splash under budgets; works with images missing, with `?motion=off`, and with JS off |
| **F4 App shell** | sidebar, top bar, bottom nav, command palette, notifications, role menus, breadcrumbs, shortcuts [B0] | keyboard and mobile navigation work for all five roles |
| **F5 Salesman** | section 7 salesman screens, `OrderQueue`, idempotent submit [B5] | repeat order under 60 s on Fast 3G; offline order syncs once; JS under 100 KB |
| **F6 Admin desk** | inbox, verification, shortage handling, invoice, dispatch, payments, credit note [B5, B6] | benchmark steps 4 to 7 on screen match the numbers |
| **F7 Production** | receipts, wizard, live variance, receipt, costing [B4] | benchmark steps 2, 3, 8 on screen match the numbers |
| **F8 Inventory and reports** | stock summary, ledger, reports hub, exports, ageing, GST [B2, B7] | totals on screen equal exported totals |
| **F9 Owner dashboard** | KPIs, charts, polling [B7] | values equal `owner_summary` for the benchmark data |
| **F10 Assistant UI** | chat, voice, speak, suggestions, states [B8] | mock tests green; mic and read-aloud work in Chrome on laptop and Android over HTTPS |
| **F11 Polish and packaging** | error pages, empty states, a11y and performance fixes, axe and Lighthouse and Playwright suites in CI, optional TWA APK via Bubblewrap, `docs/QA.md` | `make verify` green; installed PWA and APK open the hosted site; a deploy updates both without reinstall |

---

## 15. DEFINITION OF DONE

- Every screen in section 7 exists with loading, empty, error, success and dark states, role-correct, using real backend data.
- The benchmark runs end to end through the UI with the exact numbers (flour 120 kg, oil 19.5 L, pouches 306, cartons 20, finished goods 238 then 88, yield -6.00% flagged, oil +5.00% flagged, invoice 7,875.00, outstanding 3,875.00, Distributor B short by 32 with IGST, cost per packet 31.22).
- The splash and login use the generated imagery and degrade gracefully; the assistant answers by text and voice and never changes data.
- Reduced motion and `?motion=off` give a calm, fully usable interface; no console errors, no layout shift, no leaks after 50 swaps.
- The app installs on Android as a PWA (and as an APK if packaged), runs with no Metro, laptop or emulator, and updates through a normal deploy.
- `make verify` is green; every claim in the final report is backed by output the assistant actually obtained.
