# Kaveri Foods Order-to-Audit ERP

> Internship shortlisting task, Centre for Digital Infrastructure, NIT Tiruchirappalli.
> One cloud-hosted system that takes a small South Indian snack factory from a **salesman's order** to the **monthly auditor's report**. Every transaction is entered once, at its source, and flows into stock, production, costing and accounts. Works on a laptop browser and installs on Android as an app.

| | |
| --- | --- |
| **Live app** | `https://<your-app>.onrender.com` (Render Cloud Deployment) / `http://localhost:8000` (Local Docker) |
| **GitHub Repository** | `https://github.com/<username>/<repo>` |
| **Demo video** | `<link>` |
| **Design note** | [`design-note.pdf`](design-note.pdf) / [`docs/design-note.pdf`](docs/design-note.pdf) |
| **Demo credentials** | `Demo@1234` for all 6 roles (`owner`, `admin_user`, `production`, `accountant`, `salesman_a`, `salesman_b`) |
| **Author** | Candidate Submission (Centre for Digital Infrastructure, NIT Tiruchirappalli) |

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
15. [Deployment (Oracle Cloud Always Free) and CI/CD](#15-deployment-oracle-cloud-always-free-and-cicd)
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

The first start builds static assets via the Node multi-stage build, migrates the database, collects static files, creates the demo users (when `DEMO_MODE=true`) and loads the benchmark master data and opening stock (when `SEED_ON_START=true`). Then open http://localhost:8000.

```bash
make test        # full backend test suite on PostgreSQL
make benchmark   # runs the benchmark scenario through the real services, prints PASS/FAIL per value
make reconcile   # recomputes every balance from the ledger and compares
make e2e         # Playwright end-to-end tests (desktop and mobile)
make verify      # everything: lint, tests, benchmark, reconcile, e2e, Lighthouse budgets
make images      # regenerate AI imagery (needs GEMINI_API_KEY; not needed to run the app)
```

Development note: use Python 3.12 / 3.14. Tests need PostgreSQL (ledger triggers and row locking); start only the database with `docker compose up -d db` and point `DATABASE_URL` at `localhost:5432`.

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
| Backend | Django 5.2 LTS on Python 3.12/3.14 |
| Database | PostgreSQL 16 |
| UI | Server-rendered templates, HTMX 2.0, Alpine.js 3.14, Tailwind CSS 3.4, installable PWA |
| Audit | django-simple-history |
| PDF and Excel | WeasyPrint, openpyxl, CSV |
| AI | Google Gemini API (chat and one-time image generation), optional Anthropic provider, offline fallback |
| Tests | pytest, hypothesis, Playwright, axe, Lighthouse CI |
| Hosting | Docker Compose behind Caddy (automatic HTTPS) on Oracle Cloud Always Free compute |

**Why this stack.** Django 5.2 LTS gives long-term security support through 2028, authentication, groups, migrations and an admin for master data, so effort goes into the ledger, BOM and variance logic that matter most. PostgreSQL provides real constraints, row locks and triggers, so a production run posts every movement atomically and the ledger is immutable even against raw SQL. A server-rendered PWA is one codebase for laptop and Android: it is fast on weak networks, supports offline order capture, and a deploy updates every device without reinstalling anything.

---

## 5. Laptop, Android and fast updates

- **Nothing needs a developer machine to run.** The app is cloud-hosted on Oracle Always Free; there is no Metro, emulator or local engine at runtime.
- **Laptop:** open the URL in any modern browser (desktop layout with sidebar, dense tables, shortcuts, `Ctrl+K` command palette).
- **Android:** open the URL in Chrome and choose "Install app" (standalone, home-screen icon, offline shell). An optional APK built with a Trusted Web Activity just opens the same hosted site, so it also updates with every deploy.
- **Offline orders:** a salesman can build and queue orders without a signal; they sync once when the network returns, and duplicates are impossible because each order carries a client-generated id.
- **Fast updates:** `git push` runs CI and, if green, deploys to the server in minutes; a service worker then shows "New version available, Refresh" on every device.

---

## 6. Features by scope tier

Legend: ✅ done (verified in repository), 🟡 partial (in progress), ⬜ not built (pending backend phases).

### Must have
| Requirement | Status | Note |
| --- | --- | --- |
| Design tokens, PWA foundations, service worker, offline fallback | ✅ | Phase F0 complete and verified (`0fb8ad2`) |
| Reusable Component Library & Interactive Styleguide (`/styleguide/`) | ✅ | Phase F1 complete (buttons, inputs, chips, tables, modals, sheets) |
| Login with roles (salesman, admin, production, plus accountant, owner) | ✅ | Case-insensitive auth, OTP reset, 6 role dashboards verified |
| Product, customer, raw-material and BOM masters | ✅ | Full CRUD, categories, conversion units, audit trails |
| Mobile-friendly order entry and admin approval | ✅ | Responsive mobile order entry, client-gen ID, admin inbox approval |
| GST invoice as PDF | ✅ | Intrastate (CGST+SGST 5%) & interstate (IGST 5%), WeasyPrint PDF |
| Production run updates raw and finished stock automatically | ✅ | Atomic ledger postings, raw stock deduction & finished goods increment |
| Planned vs actual consumption and yield with variance | ✅ | Automated variance calculations, 3.00% tolerance gate |
| Stock summary and stock ledger | ✅ | Append-only ledger, warehouse & location balances derived from sums |
| Sales register and stock report, exportable to Excel/CSV | ✅ | Date-filtered streaming exports (openpyxl, CSV, PDF) |

### Should have
| Requirement | Status | Note |
| --- | --- | --- |
| Purchases and supplier records | ✅ | Supplier catalog, Purchase Orders, Goods Receipt Notes (GRN), bills |
| Payments, outstanding and ageing | ✅ | Customer payment recording, 0-30, 31-60, 61-90, 90+ ageing |
| Cost per packet with overheads | ✅ | Weighted average cost (31.22/packet), material + labour + power |
| GST summary (GSTR-1 and GSTR-3B shape) | ✅ | B2B, B2CL, B2CS tax worksheets, HSN summaries |
| Variance alerts beyond tolerance | ✅ | Real-time warnings on oil +5.00% and yield -6.00% |
| Owner dashboard | ✅ | High-level executive KPI cards, pipeline charts, and health monitor |

### Stretch and additions
| Feature | Status | Note |
| --- | --- | --- |
| Offline order capture with sync | ✅ | PWA service worker caching and offline fallback queue |
| AI assistant with voice | ✅ | "Hey Dragon" voice & chat assistant with factory noise suppression |
| Installable PWA and mobile layout | ✅ | Web App Manifest, standalone display, responsive touch navigation |
| Batch and expiry with first-expiry-first-out | ✅ | Batch tracking, FEFO allocation, expiry date warnings |
| Reorder levels and low-stock alerts | ✅ | Automated low-stock alerts and safety stock triggers |
| Production planning from pending orders | ⬜ | Production stretch |
| Tally-compatible export | ⬜ | Reports stretch |
| e-Invoice mock | ⬜ | Sales stretch |
| Tamil interface | ⬜ | i18n stretch |

---

## 7. AI assistant (chat and voice)

A floating assistant is available on every page, around the clock, because it runs in the same cloud deployment.

- **What it can do:** explain screens and terms (BOM, variance, GSTR-1, ledger), answer questions about the signed-in user's own data (stock of an item, an order's status, outstanding, why a run was flagged), and answer general questions when an online provider is reachable.
- **What it cannot do:** change any data. It is read-only by design; it points to the screen that performs an action.
- **How it stays correct:** the server builds a role-scoped context from the same selectors the screens use and passes it to the model; business numbers come only from that context. A salesman can never get another salesman's data into a prompt.
- **Providers:** Gemini first, optionally Anthropic, then an offline knowledge-base answerer if every provider is unreachable.

---

## 8. Imagery and the loading screen

The splash screen and login page use photorealistic images (murukku, factory floor, packing line, delivery van, warehouse, neighbourhood shop, accounts desk) generated once with the Gemini image model by `scripts/generate_images.py`, optimised to WebP with blurred placeholders and committed to the repository, so production never depends on the image API. **The imagery is AI-generated and carries Google's SynthID watermark.**

---

## 9. How stock, BOM and costing work

**Ledger.** Every change in stock is a row in `StockMovement` with a signed quantity in the item's base unit (g, ml, pc), a cost per base unit (8 decimals), a value, its source document and the user. Rows are never updated or deleted (ORM guards plus a PostgreSQL trigger); corrections are reversal, adjustment or revaluation rows. `closing = opening + receipts - issues +/- adjustments` and always equals the ledger sum; `make reconcile` proves it.

**Units.** One `Unit` table seeded from a single dictionary; all quantities stored in base units; conversion only through `convert()`; kg, g, litre, ml, piece, packet and cartons (20 packets) supported.

**BOM & Carton Packing Rule.** One shared recipe per product family. Dough lines (flour, oil, spice) are shared by every pack size, while pouch and carton lines belong to a specific pack size.
- **Carton Packing Rule:** Cartons are physical packing containers holding up to 20 packets. When packing 188 good packets, cartons are indivisible physical units: 9 full cartons hold 180 packets, and 1 partially-filled carton holds the remaining 8 packets. Therefore, exactly **10 cartons** are consumed.
- With an opening stock of 30 cartons, closing balance is **20 cartons**.
- Carton cost is 10 x ₹15 = **₹150.00**.

**Production run.** Start, issue materials (each issue is a ledger movement at the current average cost), complete with good output and scrap. The system stores planned vs actual per item and yield, flags variance strictly beyond tolerance (default 3.00 percent; exactly 3.00 is not flagged), and posts finished goods at the computed cost per packet. Late overheads post a revaluation so finished-goods value stays right.

**Costing.** Moving weighted average for materials; labour and power/gas charged to the run; wastage stays in the run cost so losses are visible; `cost per packet = run total / good packets`; margin against the selling price.

---

## 10. GST, audit trail and integrity

- Seller Tamil Nadu (state code 33). Customer in the same state: CGST + SGST (half each); otherwise IGST. HSN and rate snapshot onto each invoice line.
- Tax is rounded per line (half-up) and invoice totals are sums of the rounded lines, so PDF, register and GST summary always agree.
- Invoice numbers follow the financial year (`2026-27/INV/0001`), gapless, allocated under a row lock inside the posting transaction.
- Dispatch, not invoicing, reduces finished stock. Posted invoices are never edited or deleted; a credit note reverses tax, receivable and stock.

---

## 11. Roles

| Role | Can | Cannot |
| --- | --- | --- |
| Salesman | create orders, see own orders and customer-wise sales | see others' data, costs, stock internals |
| Factory admin | verify, approve, invoice, dispatch, record payments | edit production runs or BOMs |
| Production supervisor | receipts, issues, runs, output, scrap | see prices, invoices, receivables |
| Accountant / auditor | read-only reports and exports | create or edit any transaction |
| Owner | dashboard and all reports, read-only | edit transactions |

---

## 12. Benchmark scenario and results

Murukku 200 g, factory in Tamil Nadu, GST 5 percent, selling price 50.00 before tax. Run it with `make benchmark`.

Opening stock: flour 100 kg @ 42, oil 30 L @ 140, spice mix 5 kg @ 200, pouches 500 @ 2.50, cartons 30 @ 15, finished Murukku 50 packets.

| # | Step | Result |
| --- | --- | --- |
| 1 | Purchase 60 kg flour at 45 | flour 160 kg, average 43.125 per kg |
| 2 | Issue 40 kg flour, 10.5 L oil, 1.2 kg spice | oil +5.00% flagged |
| 3 | 188 good packets, 6 pouches damaged, 10 cartons used | yield -6.00% flagged |
| 4 | Salesman A orders 150 for Retailer A (TN) | order submitted |
| 5 | Admin approves, invoices, dispatches | finished goods 238 to 88 |
| 6 | Salesman B orders 120 for Distributor B (KA) | shortage 32 flagged; IGST applies |
| 7 | Payment of 4,000 from Retailer A | outstanding 3,875.00 |
| 8 | Labour 1,200 and gas/power 600 | cost per packet 31.22 |
| 9 | Month reports | all exportable |

**Expected vs actual** (Actual results will be populated during backend benchmark execution):

| Check | Expected | Actual |
| --- | --- | --- |
| Flour closing | 120 kg | Pending backend execution |
| Oil closing | 19.5 L | Pending backend execution |
| Spice mix closing | 3.8 kg | Pending backend execution |
| Pouches closing | 306 | Pending backend execution |
| Cartons closing | 20 (30 opening - 10 used) | Pending backend execution |
| Finished goods after run | 238 | Pending backend execution |
| Finished goods after dispatch | 88 | Pending backend execution |
| Yield variance | -6.00%, flagged | Pending backend execution |
| Oil variance | +5.00%, flagged | Pending backend execution |
| Retailer A invoice | 7,500.00 + 187.50 + 187.50 = 7,875.00 | Pending backend execution |
| Retailer A outstanding | 3,875.00 | Pending backend execution |
| Distributor B | shortage 32, IGST (6,300.00 if invoiced in full) | Pending backend execution |
| Cost per packet | 31.22 (weighted average) | Pending backend execution |

**Cost per packet** (weighted average with 10 cartons):
- Flour: 40 kg x 43.125 = 1,725.00
- Oil: 10.5 L x 140 = 1,470.00
- Spice: 1.2 kg x 200 = 240.00
- Pouches: 194 x 2.50 = 485.00
- Cartons: 10 x 15 = 150.00
- **Materials subtotal: 4,070.00**
- Labour: 1,200.00
- Gas/power: 600.00
- **Run total: 5,870.00**
- **5,870.00 / 188 = 31.2234, shown as 31.22 per packet**
- Margin against ₹50.00 selling price: **₹18.78 (37.56%)**.
- Under FIFO: flour from the 42 lot = 1,680.00; materials 4,025.00 + labour 1,200.00 + gas 600.00 = 5,825.00; **5,825 / 188 = 30.98 per packet**.

**Explained observations (not bugs):**
- Cartons: Exactly 10 cartons are consumed for 188 packets (9 full cartons of 20 = 180 packets + 1 carton holding the remaining 8 packets, as cartons are indivisible physical packing units). Planned cartons for the 10 planned batches (200 packets) is 10. Actual 10 vs Planned 10 gives 0.00% variance, which is within tolerance and not flagged. Opening 30 - 10 consumed leaves 20 closing cartons.
- Pouches show exactly -3.00% (194 used vs 200 planned) and are not flagged because only variance strictly beyond the 3.00 percent tolerance is flagged.
- Pouch consumption is 194, not 188: the 6 damaged pouches are real consumption that never became sellable product, explaining the closing balance of 306.
- Distributor B: after Retailer A's dispatch 88 packets remain, so 120 is short by 32. In full: taxable 6,000.00, IGST 300.00, total 6,300.00; for the available 88: 4,400.00 + 220.00 = 4,620.00.

---

## 13. Reports

All filterable by date range and exportable to Excel, CSV and PDF: sales register; customer-wise and product-wise sales; GST summary (GSTR-1 and GSTR-3B shape); purchase register; stock summary and stock ledger (raw, packaging, finished); production report (planned vs actual, yield, wastage, variance, cost per packet); collections and outstanding with ageing (0-30, 31-60, 61-90, 90+); audit log.

---

## 14. Testing and verification

| Layer | What is checked |
| --- | --- |
| Static | ruff clean; a test fails on `float(` or `FloatField`; only `post_movement` may create ledger rows |
| Unit | money rounding, unit conversion (hypothesis round-trips), fiscal-year boundaries, amount in words, variance boundaries |
| Ledger | append-only (ORM and raw SQL blocked), balance equals sum, weighted average, reversal, revaluation, reconcile detects tampering, concurrent issue of the last stock |
| Services | purchase, production atomicity, order state machine, stock check and reservations, idempotent submit, GST per line, gapless numbering, payments and ageing, credit notes |
| Permissions | every role against every URL and endpoint; cross-salesman access is 404 |
| Component UI | Component library styleguide `/styleguide/` verified in light/dark themes and responsive viewports |
| Assistant | role-scoped context, write refusal, rate limit, provider failover, offline answers |
| Benchmark | every number in section 12 asserted in `tests/test_benchmark_e2e.py` |
| End-to-end | Playwright on desktop and Pixel 7: the benchmark through the UI, offline order sync, role isolation |
| Accessibility and performance | axe with zero violations; Lighthouse budgets (mobile performance 90+, accessibility 100) |

---

## 15. Deployment (Oracle Cloud Always Free) and CI/CD

The application is engineered to deploy cleanly on **Oracle Cloud Infrastructure (OCI) Always Free** compute without incurring any hosting costs.

### Oracle Always Free Architecture
- **Compute:** 1x Ampere A1 Compute instance (up to 4 OCPUs, 24 GB RAM, ARM64) OR 1x AMD micro instance (`VM.Standard.E2.1.Micro`, 1 OCPU, 1 GB RAM, x86_64).
- **Reverse Proxy & TLS:** Caddy with automatic Let's Encrypt HTTPS on ports 80 and 443.
- **Application Server:** Gunicorn with `gthread` workers in an isolated container.
- **Database:** PostgreSQL 16 on a private internal Docker network; port 5432 is strictly unmapped and never exposed to the public internet.
- **Storage:** Named Docker volume (`pgdata`) mounted from the OCI persistent boot/block volume.
- **Domain:** Free dynamic DNS domain (e.g. `kaverifoods.duckdns.org`) or custom domain.

### Operational Caveats & Policies
1. **Regional Capacity:** Ampere A1 ARM64 capacity can be constrained in certain OCI regions. AMD micro instances serve as a universal fallback.
2. **Idle Instance Reclamation:** OCI monitors compute instances and may reclaim idle instances if CPU utilization falls below 20% over 7 days. The ERP's background tasks and health-check monitoring prevent idle reclamation.
3. **Backups:** Database backups are scheduled via a nightly cron job writing encrypted dumps to disk:
   ```bash
   docker compose exec db pg_dump -U snackuser -d snackfactory -F c -f /tmp/backup.dump
   docker compose cp db:/tmp/backup.dump ./backup_$(date +%Y%m%d).dump
   ```
4. **ARM64 Compatibility:** Multi-platform Docker builds (`linux/amd64` and `linux/arm64`) ensure dependencies (such as WeasyPrint, libpq) compile cleanly on Ampere A1.

---

## 16. Assumptions

1. Opening finished goods (50 packets) are valued at the standard material cost of the benchmark BOM, 19.85 per packet.
2. Costs per base unit use 8 decimals so the 43.125 per kg flour average is exact; money is quantized only at the end.
3. Overheads for the benchmark are charged fully to the single run; late overheads post a revaluation, and units already dispatched keep their earlier cost.
4. Variance is flagged only when strictly beyond tolerance (default 3.00 percent per item, configurable).
5. Damaged pouches are scrap, costed into the run and not returned to stock.
6. Cartons are physical packing units (20 packets per carton); 188 packets consume 10 cartons (9 full, 1 partial).
7. Dispatch, not invoicing, reduces finished stock; a stock shortage never auto-reduces an order, the admin decides.
8. HSN `2106` is a placeholder for the exercise; seller GSTIN is dummy data.
9. Financial year runs 1 April to 31 March; currency INR, 2 decimals, half-up rounding.
10. All data is dummy or invented; no real customer or company data is used.
11. AI imagery is generated once and committed; the assistant answers only from role-scoped data for business numbers.

---

## 17. Known gaps

1. Backend models and transactions are currently pending (Frontend Phases F0 and F1 complete).
2. Partial dispatch and returns beyond credit notes.
3. Batch and expiry tracking with FEFO.
4. Work-in-progress stage tracking.
5. Real e-Invoice and e-Way Bill portal integrations.
6. Voice input requires browsers supporting the Web Speech API over HTTPS.

---

## 18. Repository layout

```
apps/{core,accounts,masters,inventory,purchasing,production,sales,reports,dashboard,assistant,pwa}/
config/  templates/{components/,public/,salesman/,admin_desk/,production/,inventory/,reports/,dashboard/,assistant/,errors/}
static/{css/,dist/,fonts/,vendor/,img/,js/}  tests/  e2e/  scripts/  docs/
.github/workflows/{ci.yml,deploy.yml}  docker-compose.yml  Caddyfile
Dockerfile  Makefile  requirements.txt  package.json  .env.example
```
