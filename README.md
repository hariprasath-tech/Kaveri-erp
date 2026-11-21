# Kaveri Foods Order-to-Audit ERP

> Internship shortlisting task, Centre for Digital Infrastructure, NIT Tiruchirappalli.
> One cloud-hosted system that takes a small South Indian snack factory from a **salesman's order** to the **monthly auditor's report**. Every transaction is entered once, at its source, and flows into stock, production, costing and accounts. Works on a laptop browser and installs on Android as an app.

| | |
| --- | --- |
| **Live app** | `<https://your-domain>` |
| **Demo video (max 8 min)** | `<unlisted YouTube or Drive link>` |
| **Design note** | [`docs/DESIGN.md`](docs/DESIGN.md) |
| **Author** | `<your name>` (individual submission) |

---

## Table of contents

1. [What it does](#1-what-it-does)
2. [Quick start (one command)](#2-quick-start-one-command)
3. [Test logins](#3-test-logins)
4. [Stack and why](#4-stack-and-why)
5. [Laptop, Android and fast updates](#5-laptop-android-and-fast-updates)
6. [Features by scope tier](#6-features-by-scope-tier)
7. [AI assistant (chat and voice)](#7-ai-assistant-chat-and-voice)
8. [Imagery and the loading screen](#8-imagery-and-the-loading-screen)
9. [How stock, BOM and costing work](#9-how-stock-bom-and-costing-work)
10. [GST, audit trail and integrity](#10-gst-audit-trail-and-integrity)
11. [Roles](#11-roles)
12. [Benchmark scenario and results](#12-benchmark-scenario-and-results)
13. [Reports](#13-reports)
14. [Testing and verification](#14-testing-and-verification)
15. [Deployment (AWS) and CI/CD](#15-deployment-aws-and-cicd)
16. [Assumptions](#16-assumptions)
17. [Known gaps](#17-known-gaps)
18. [Repository layout](#18-repository-layout)

---

## 1. What it does

```
SALES LOOP:      Salesman order -> Admin verifies -> GST invoice -> Dispatch --(finished stock down)--+
                                                                                                      v
PRODUCTION LOOP: Purchase -> Raw stock --(issued per BOM)--> Production run --(finished stock up)--> Finished goods
                                                                                                      |
All of it -> Monthly reports (sales and GST, stock ledger, variance, cost per packet, outstanding)
```

The single design idea: **one append-only stock ledger**. Purchases, production issues and outputs, dispatches, returns and adjustments all write to it, and balances are always derived from it, never overwritten. That gives traceability, auditability and a reconciliation check for free. The production loop (recipe-based consumption, planned vs actual, yield, wastage, cost per packet) is the core of the design.

No accounting software is needed for daily work.

---

## 2. Quick start (one command)

Requirements: Docker and Docker Compose.

```bash
git clone <repo-url>
cd <repo>
cp .env.example .env
docker compose up --build
```

The first start migrates the database, collects static files, creates the demo users (when `DEMO_MODE=true`) and loads the benchmark master data and opening stock (when `SEED_ON_START=true`). Then open http://localhost:8000.

```bash
make test        # full backend test suite on PostgreSQL
make benchmark   # runs the benchmark scenario through the real services, prints PASS/FAIL per value
make reconcile   # recomputes every balance from the ledger and compares
make e2e         # Playwright end-to-end tests (desktop and mobile)
make verify      # everything: lint, tests, benchmark, reconcile, e2e, Lighthouse budgets
make images      # regenerate AI imagery (needs GEMINI_API_KEY; not needed to run the app)
```

Development note: use Python 3.12. Tests need PostgreSQL (ledger triggers and row locking); start only the database with `docker compose up -d db` and point `DATABASE_URL` at `localhost:5432`.

---

## 3. Test logins

Demo mode is on in the seeded demo. Password for all: `Demo@1234` (dummy data only).

| Role | Username | Landing page |
| --- | --- | --- |
| Salesman A | `salesman_a` | Mobile order entry |
| Salesman B | `salesman_b` | Mobile order entry |
| Factory admin | `admin_user` | Order inbox |
| Production supervisor | `production` | Production runs |
| Accountant / auditor | `accountant` | Reports (read-only) |
| Owner | `owner` | Dashboard |

---

## 4. Stack and why

| Layer | Choice |
| --- | --- |
| Backend | Django 5.1 on Python 3.12 |
| Database | PostgreSQL 16 |
| UI | Server-rendered templates, HTMX, Alpine.js, Tailwind CSS, installable PWA |
| Audit | django-simple-history |
| PDF and Excel | WeasyPrint, openpyxl, CSV |
| AI | Google Gemini API (chat and one-time image generation), optional Anthropic provider, offline fallback |
| Tests | pytest, hypothesis, Playwright, axe, Lighthouse CI |
| Hosting | Docker Compose behind Caddy (automatic HTTPS) on AWS |

**Why this stack.** Django gives authentication, groups, migrations and an admin for master data, so effort goes into the ledger, BOM and variance logic that matter most. PostgreSQL provides real constraints, row locks and triggers, so a production run posts every movement atomically and the ledger is immutable even against raw SQL. A server-rendered PWA is one codebase for laptop and Android: it is fast on weak networks, supports offline order capture, and a deploy updates every device without reinstalling anything.

---

## 5. Laptop, Android and fast updates

- **Nothing needs a developer machine to run.** The app is hosted on AWS; there is no Metro, emulator or local engine at runtime.
- **Laptop:** open the URL in any modern browser (desktop layout with sidebar, dense tables, shortcuts, `Ctrl+K` command palette).
- **Android:** open the URL in Chrome and choose "Install app" (standalone, home-screen icon, offline shell). An optional APK built with a Trusted Web Activity just opens the same hosted site, so it also updates with every deploy.
- **Offline orders:** a salesman can build and queue orders without a signal; they sync once when the network returns, and duplicates are impossible because each order carries a client-generated id.
- **Fast updates:** `git push` runs CI and, if green, deploys to the server in minutes; a service worker then shows "New version available, Refresh" on every device.

Android APK steps (optional): `npx @bubblewrap/cli init --manifest=https://<domain>/manifest.webmanifest`, `bubblewrap build`, `bubblewrap install`; put the APK's SHA-256 fingerprint in the server env `TWA_SHA256_FINGERPRINTS` so `/.well-known/assetlinks.json` verifies it.

---

## 6. Features by scope tier

Legend: ✅ done, 🟡 partial, ⬜ not built. **Update this table honestly before submitting.**

### Must have
| Requirement | Status |
| --- | --- |
| Login with roles (salesman, admin, production, plus accountant, owner) | ⬜ |
| Product, customer, raw-material and BOM masters | ⬜ |
| Mobile-friendly order entry and admin approval | ⬜ |
| GST invoice as PDF | ⬜ |
| Production run updates raw and finished stock automatically | ⬜ |
| Planned vs actual consumption and yield with variance | ⬜ |
| Stock summary and stock ledger | ⬜ |
| Sales register and stock report, exportable to Excel/CSV | ⬜ |

### Should have
| Requirement | Status |
| --- | --- |
| Purchases and supplier records | ⬜ |
| Payments, outstanding and ageing | ⬜ |
| Cost per packet with overheads | ⬜ |
| GST summary (GSTR-1 and GSTR-3B shape) | ⬜ |
| Variance alerts beyond tolerance | ⬜ |
| Owner dashboard | ⬜ |

### Stretch and additions
| Feature | Status |
| --- | --- |
| Offline order capture with sync | ⬜ |
| AI assistant with voice | ⬜ |
| Installable PWA and optional Android APK | ⬜ |
| Batch and expiry with first-expiry-first-out | ⬜ |
| Reorder levels and low-stock alerts | ⬜ |
| Production planning from pending orders | ⬜ |
| Tally-compatible export | ⬜ |
| e-Invoice mock | ⬜ |
| Tamil interface | ⬜ |

---

## 7. AI assistant (chat and voice)

A floating assistant is available on every page, around the clock, because it runs in the same cloud deployment.

- **What it can do:** explain screens and terms (BOM, variance, GSTR-1, ledger), answer questions about the signed-in user's own data (stock of an item, an order's status, outstanding, why a run was flagged), and answer general questions when an online provider is reachable.
- **What it cannot do:** change any data. It is read-only by design; it points to the screen that performs an action.
- **How it stays correct:** the server builds a role-scoped context from the same selectors the screens use and passes it to the model; business numbers come only from that context. A salesman can never get another salesman's data into a prompt.
- **Providers:** Gemini first, optionally Anthropic, then an offline knowledge-base answerer if every provider is unreachable, so ERP help still works without internet access to the AI services. Model names are set in environment variables.
- **Voice:** speech input uses the browser's speech recognition (Chrome on laptop and Android, over HTTPS; English, Tamil and Hindi locales) and replies can be read aloud with speech synthesis. Browsers without support simply hide the microphone.
- **Limits and privacy:** per-user rate limits, a message length cap, no audio stored, text history purged after 30 days.

---

## 8. Imagery and the loading screen

The splash screen and login page use photorealistic images (murukku, factory floor, packing line, delivery van, warehouse, neighbourhood shop, accounts desk) generated once with the Gemini image model by `scripts/generate_images.py`, optimised to WebP with blurred placeholders and committed to the repository, so production never depends on the image API. **The imagery is AI-generated and carries Google's SynthID watermark.** The splash is skippable, never blocks the app, and falls back to a brand gradient if an image is missing; reduced-motion users get a static image.

---

## 9. How stock, BOM and costing work

**Ledger.** Every change in stock is a row in `StockMovement` with a signed quantity in the item's base unit (g, ml, pc), a cost per base unit (8 decimals), a value, its source document and the user. Rows are never updated or deleted (ORM guards plus a PostgreSQL trigger); corrections are reversal, adjustment or revaluation rows. `closing = opening + receipts - issues +/- adjustments` and always equals the ledger sum; `make reconcile` proves it.

**Units.** One `Unit` table seeded from a single dictionary; all quantities stored in base units; conversion only through `convert()`; kg, g, litre, ml, piece, packet and cartons (20 packets) supported.

**BOM.** One shared recipe per product family: the dough lines (flour, oil, spice) are shared by every pack size, while pouch and carton lines belong to a specific pack size. Adding a 500 g pack is one product plus two packaging lines; raw consumption is identical and a change to the recipe updates both.

**Production run.** Start, issue materials (each issue is a ledger movement at the current average cost), complete with good output and scrap. The system stores planned vs actual per item and yield, flags variance strictly beyond tolerance (default 3.00 percent; exactly 3.00 is not flagged), and posts finished goods at the computed cost per packet. Late overheads post a revaluation so finished-goods value stays right.

**Costing.** Moving weighted average for materials; labour and power/gas charged to the run; wastage stays in the run cost so losses are visible; `cost per packet = run total / good packets`; margin against the selling price.

---

## 10. GST, audit trail and integrity

- Seller Tamil Nadu (state code 33). Customer in the same state: CGST + SGST (half each); otherwise IGST. HSN and rate snapshot onto each invoice line.
- Tax is rounded per line (half-up) and invoice totals are sums of the rounded lines, so PDF, register and GST summary always agree.
- Invoice numbers follow the financial year (`2026-27/INV/0001`), gapless, allocated under a row lock inside the posting transaction.
- Dispatch, not invoicing, reduces finished stock. Posted invoices are never edited or deleted; a credit note reverses tax, receivable and stock.
- Edits to invoices, orders, production runs, BOMs and masters are logged with user and time. Money uses `Decimal` only (a test fails the build on `float(`). Every business event is one database transaction.

---

## 11. Roles

| Role | Can | Cannot |
| --- | --- | --- |
| Salesman | create orders, see own orders and customer-wise sales | see others' data, costs, stock internals |
| Factory admin | verify, approve, invoice, dispatch, record payments | edit production runs or BOMs |
| Production supervisor | receipts, issues, runs, output, scrap | see prices, invoices, receivables |
| Accountant / auditor | read-only reports and exports | create or edit any transaction |
| Owner | dashboard and all reports, read-only | edit transactions |

Permissions are enforced on the server (views and querysets), not only by hiding menus.

---

## 12. Benchmark scenario and results

Murukku 200 g, factory in Tamil Nadu, GST 5 percent, selling price 50.00 before tax. Run it with `make benchmark`.

Opening stock: flour 100 kg @ 42, oil 30 L @ 140, spice mix 5 kg @ 200, pouches 500 @ 2.50, cartons 30 @ 15, finished Murukku 50 packets.

| # | Step | Result |
| --- | --- | --- |
| 1 | Purchase 60 kg flour at 45 | flour 160 kg, average 43.125 per kg |
| 2 | Issue 40 kg flour, 10.5 L oil, 1.2 kg spice | oil +5.00% flagged |
| 3 | 188 good packets, 6 pouches damaged, 9 cartons used | yield -6.00% flagged |
| 4 | Salesman A orders 150 for Retailer A (TN) | order submitted |
| 5 | Admin approves, invoices, dispatches | finished goods 238 to 88 |
| 6 | Salesman B orders 120 for Distributor B (KA) | shortage 32 flagged; IGST applies |
| 7 | Payment of 4,000 from Retailer A | outstanding 3,875.00 |
| 8 | Labour 1,200 and gas/power 600 | cost per packet 31.14 |
| 9 | Month reports | all exportable |

**Expected vs actual** (fill the Actual column from your own run before submitting):

| Check | Expected | Actual |
| --- | --- | --- |
| Flour closing | 120 kg | |
| Oil closing | 19.5 L | |
| Spice mix closing | 3.8 kg | |
| Pouches closing | 306 | |
| Cartons closing | 21 | |
| Finished goods after run | 238 | |
| Finished goods after dispatch | 88 | |
| Yield variance | -6.00%, flagged | |
| Oil variance | +5.00%, flagged | |
| Retailer A invoice | 7,500.00 + 187.50 + 187.50 = 7,875.00 | |
| Retailer A outstanding | 3,875.00 | |
| Distributor B | shortage 32, IGST (6,300.00 if invoiced in full) | |
| Cost per packet | 31.14 (weighted average) | |

**Cost per packet** (weighted average): flour 40 kg x 43.125 = 1,725.00; oil 10.5 L x 140 = 1,470.00; spice 240.00; pouches 194 x 2.50 = 485.00; cartons 9 x 15 = 135.00; materials 4,055.00; labour 1,200.00; gas/power 600.00; run total 5,855.00; **5,855 / 188 = 31.1436, shown 31.14**; margin 18.86 (about 37.7 percent). Under FIFO the 40 kg of flour would all come from the 42 lot: total 5,810.00, **30.90** per packet. The 0.24 difference is only the valuation method.

**Explained observations (not bugs):**
- Cartons show -10.00% and are flagged: 188 packets need 9.4 cartons, 9 were used.
- Pouches show exactly -3.00% (194 used vs 200 planned) and are not flagged because only variance strictly beyond the 3.00 percent tolerance is flagged.
- Pouch consumption is 194, not 188: the 6 damaged pouches are real consumption that never became sellable product, which explains the closing balance of 306.
- Distributor B: after Retailer A's dispatch 88 packets remain, so 120 is short by 32. In full: taxable 6,000.00, IGST 300.00, total 6,300.00; for the available 88: 4,400.00 + 220.00 = 4,620.00.

---

## 13. Reports

All filterable by date range and exportable to Excel, CSV and PDF: sales register; customer-wise and product-wise sales; GST summary (GSTR-1 and GSTR-3B shape); purchase register; stock summary and stock ledger (raw, packaging, finished); production report (planned vs actual, yield, wastage, variance, cost per packet); collections and outstanding with ageing (0-30, 31-60, 61-90, 90+); audit log.

---

## 14. Testing and verification

No project can promise zero bugs; this one makes regressions fail the build.

| Layer | What is checked |
| --- | --- |
| Static | ruff clean; a test fails on `float(` or `FloatField`; only `post_movement` may create ledger rows |
| Unit | money rounding, unit conversion (hypothesis round-trips), fiscal-year boundaries, amount in words, variance boundaries |
| Ledger | append-only (ORM and raw SQL blocked), balance equals sum, weighted average, reversal, revaluation, reconcile detects tampering, concurrent issue of the last stock |
| Services | purchase, production atomicity, order state machine, stock check and reservations, idempotent submit, GST per line, gapless numbering, payments and ageing, credit notes |
| Permissions | every role against every URL and endpoint; cross-salesman access is 404 |
| Assistant | role-scoped context, write refusal, rate limit, provider failover, offline answers |
| Benchmark | every number in section 12 asserted in `tests/test_benchmark_e2e.py` |
| End-to-end | Playwright on desktop and Pixel 7: the benchmark through the UI, offline order sync, role isolation |
| Accessibility and performance | axe with zero violations; Lighthouse budgets (mobile performance 90+, accessibility 100) |

Run `make verify` for all of it. CI runs the same on every push.

---

## 15. Deployment (AWS) and CI/CD

- Production is Docker Compose on an AWS Lightsail or EC2 instance: gunicorn, PostgreSQL on a named volume (no public port), Caddy for automatic HTTPS. Only ports 80 and 443 are open.
- Required environment: `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `USE_HTTPS=True`, `DATABASE_URL`, `SELLER_NAME`, `SELLER_GSTIN`, `SELLER_STATE_CODE`, `DEMO_MODE`, `SEED_ON_START`, `ASSISTANT_PROVIDER_CHAIN`, `GEMINI_API_KEY`, `GEMINI_CHAT_MODEL`, optional `ANTHROPIC_API_KEY`, `ANTHROPIC_CHAT_MODEL`, `TWA_PACKAGE_NAME`, `TWA_SHA256_FINGERPRINTS`.
- CI (`.github/workflows/ci.yml`) runs lint, tests, benchmark, reconcile, e2e and Lighthouse on every push. CD (`deploy.yml`) deploys a green main to the server, runs migrations, checks `/healthz`, and rolls back on failure.
- Backup: `docker compose exec db pg_dump -U snackuser -d snackfactory -F c -f /tmp/backup.dump` then `docker compose cp db:/tmp/backup.dump ./backup.dump`. Never run `docker compose down -v` on production.
- `scripts/smoke.sh <url>` checks health and logs in as each role.

---

## 16. Assumptions

1. Opening finished goods (50 packets) are valued at the standard material cost of the benchmark BOM, 19.85 per packet.
2. Costs per base unit use 8 decimals so the 43.125 per kg flour average is exact; money is quantized only at the end.
3. Overheads for the benchmark are charged fully to the single run; late overheads post a revaluation, and units already dispatched keep their earlier cost.
4. Variance is flagged only when strictly beyond tolerance (default 3.00 percent per item, configurable).
5. Damaged pouches are scrap, costed into the run and not returned to stock.
6. Dispatch, not invoicing, reduces finished stock; a stock shortage never auto-reduces an order, the admin decides.
7. HSN `2106` is a placeholder for the exercise; seller GSTIN is dummy data.
8. Financial year runs 1 April to 31 March; currency INR, 2 decimals, half-up rounding.
9. All data is dummy or invented; no real customer or company data is used.
10. AI imagery is generated once and committed; the assistant answers only from role-scoped data for business numbers.

---

## 17. Known gaps

Update honestly to match what was built. Examples to review: partial dispatch and returns beyond credit notes; batch and expiry with FEFO; work-in-progress stage; e-Invoice and e-Way Bill; Tally export; supplier payments; voice on browsers without speech recognition; iOS install support.

---

## 18. Repository layout

```
apps/{core,accounts,masters,inventory,purchasing,production,sales,reports,dashboard,assistant,pwa}/
config/  templates/  static/  tests/  e2e/  scripts/  docs/
.github/workflows/{ci.yml,deploy.yml}  docker-compose.yml  docker-compose.prod.yml  Caddyfile
Dockerfile  docker-entrypoint.sh  Makefile  requirements.txt  package.json  .env.example
```

You keep the rights to your code. By submitting, you allow the evaluation panel to run and review it.
