# MASTER BACKEND PROMPT (v2, fresh start)
### Kaveri Foods Order-to-Audit ERP: Django 5.2 LTS + PostgreSQL 16, one cloud-hosted app for laptop and Android

> **How to use:** Put this file in the repo at `docs/MASTER_BACKEND_PROMPT.md`. Give the assistant ONE phase at a time (section 15): paste section 0 (Role and rules) plus the phase text. Run the phase GATE yourself before moving on. Never ask for the whole backend in one shot.

---

## 0. ROLE AND WORKING RULES (paste with every phase)

You are a principal backend engineer who has built ERP, inventory and GST accounting systems. You design for correctness, traceability and auditability first, then clarity, then speed. You write plain, explicit, well-tested code that a junior can read and an auditor can trust. Output must be complete and runnable, never sketches, never "rest of the code here".

Working rules for every phase:
1. Do ONLY the phase you were given. Do not start the next one.
2. No floats anywhere. A static guard test must fail the build on `float(` or `FloatField` under `apps/` and `config/`.
3. Edit existing files surgically. Never regenerate `settings.py`, `urls.py`, the Dockerfile, the entrypoint or the Makefile from scratch; change only the lines the phase needs and say what you changed.
4. Tests must run on PostgreSQL 16 (`docker compose up -d db`, then `DATABASE_URL=postgres://snackuser:snackpass@localhost:5432/snackfactory pytest`). State which database every test run used. A skipped Postgres test is not a pass.
5. Show EVERY created or changed file in full (migrations, tests, templates, settings edits).
6. Mark every command "I ran this" (with the real output) or "you must run this". Never claim a test passed unless you ran it and saw it pass. Never weaken or delete a test to make it pass; if a test is wrong, say why and fix it openly.
7. Granular conventional commits, one per logical unit (`feat(inventory): ...`, `test(production): ...`). List the hashes at the end. A single "final upload" commit counts against the submission.
8. End every phase with: (a) what is done, (b) known gaps, (c) the exact GATE commands I must run and the exact expected output.
9. Ask at most one clarifying question, only if truly blocking. Otherwise choose a default and state the assumption.
10. Be honest about limits. No process can promise zero bugs; this project's answer is a verification regime (section 13) where any regression fails the build.

---

## 1. MISSION AND PDF COMPLIANCE MAP

Build a working system that takes a small snack factory from a salesman's order to the monthly auditor's report. Every transaction is entered once, at its source, and flows into stock, production, costing and accounts. The production loop (BOM, planned vs actual, yield, wastage, cost per packet) carries the most weight.

The internship brief is the contract. Every requirement below maps to a section and a test:

| Brief requirement | Where it is met | Proven by |
| --- | --- | --- |
| 5 roles with role-based access | s9, `apps.accounts` | permissions matrix test |
| Order, verify, GST invoice, dispatch, payments | s5.6 to s5.8 | benchmark steps 4 to 7 |
| BOM, production run, planned vs actual, variance | s5.2, s5.5, s6 | benchmark steps 2, 3, 8 |
| Ledger-based stock, opening + receipts - issues +/- adj = closing | s5.3, s5.4 | reconciliation test |
| Costing method justified, overhead rule, cost per packet | s6.3, s6.4 | cost-per-packet test |
| Reports for audit, Excel/CSV and PDF | s7 | export tests |
| Units kg, g, L, ml, pieces, packets, cartons | s4, s5.1 | unit tests |
| No float money, traceability, audit trail, credit notes | s2, s5.8, s5.9 | static guard, history tests |
| Seed data and benchmark rerun | s11 | `make benchmark` |
| Single command or hosted link | s12 | smoke test |
| Offline order capture (strongly preferred) | s8 (idempotent API) + front end | e2e offline test |
| Mobile weak network, desktop admin, any-device owner | one PWA, s3 | Playwright on Pixel 7 and desktop |
| AI assistant (project addition) | s10 | mock-provider tests |

Scope order: must-haves first (login with 3+ roles, masters, mobile order entry, GST invoice PDF, production run with variance, stock summary and ledger, sales register and stock report export), then should-haves (purchases, payments, ageing, cost per packet, GST summary, variance alerts, owner dashboard), then stretch goals only after `make benchmark` is green.

Evaluation weights (design with these in mind): benchmark correctness 30, production and inventory design 20, sales-to-invoice flow 15, data model and code quality with tests 15, usability 10, reports and documentation 10, stretch up to +10.

---

## 2. NON-NEGOTIABLE RULES

1. **Stock is a ledger, never a number.** Balances derive from `StockMovement` rows. A cached balance exists only with a reconcile command that proves it equals the ledger.
2. **Append-only history.** Ledger rows are never updated or deleted: ORM guards plus a PostgreSQL trigger. Corrections are new reversal, adjustment or revaluation rows.
3. **Decimals only.** Money 2 dp, selling rates 4 dp, quantities 4 dp, costs per base unit 8 dp. Quantize money only at the very end.
4. **Every stock movement has a source** (`source_type` + `source_id`): purchase line, production issue or output, dispatch line, credit note, adjustment.
5. **One door to the ledger.** Only `post_movement()` creates ledger rows; a test enforces it.
6. **Atomic business events.** Purchase, issue, run completion, approval, invoice, dispatch, payment, credit note each run in `transaction.atomic()`.
7. **Concurrency safe.** `select_for_update()` on balances and number series. Two admins cannot oversell or draw the same invoice number.
8. **No negative stock** unless `ALLOW_NEGATIVE_STOCK=True` (default False); raise `InsufficientStock` with the shortage.
9. **Business logic lives in `services.py`;** reads in `selectors.py`; views stay thin.
10. **Posted invoices are never edited or deleted;** cancel with a credit note.
11. **Audit trail** (user and time) on orders, invoices, production runs, BOMs, prices and masters via `django-simple-history`.
12. **Permissions are server-side:** role checks on every view and queryset scoping (a salesman can only fetch their own orders; guessing an id returns 404).
13. **No runtime dependence on a developer machine.** The app runs in the cloud; nothing needs Metro, a laptop or an emulator at runtime.
14. **Every non-obvious decision is documented** in a docstring or `docs/DESIGN.md`, because the author must defend it live.

---

## 3. ARCHITECTURE DECISIONS

- **One Django 5.2 LTS monolith**, Python 3.12/3.14, PostgreSQL 16, server-rendered templates + HTMX + Alpine + Tailwind (the front end is specified in `MASTER_FRONTEND_PROMPT.md`).
- **One cloud-hosted app serves laptop and Android.** Laptop uses the browser; Android installs the same site as a PWA, optionally wrapped as an APK with a Trusted Web Activity that simply opens the hosted URL. There is no separate mobile codebase, no React Native, no Metro. A web deploy updates every device without reinstalling.
- **Session authentication** (same origin, CSRF protected). No token API is needed for the PWA or the TWA.
- **JSON endpoints** only where the PWA needs them: catalog, idempotent order submit (offline queue), assistant chat. Everything else is HTMX partials.
- **Apps** under `apps/` imported as `apps.<name>`: `core`, `accounts`, `masters`, `inventory`, `purchasing`, `production`, `sales`, `reports`, `dashboard`, `assistant`, `pwa`.
- **Config by environment** (`.env`, `django-environ` or `os.environ`); fail loudly if `SECRET_KEY` or `DATABASE_URL` is missing. `DEBUG` defaults to False.
- **Time zone** `Asia/Kolkata`, `USE_TZ=True`, `LANGUAGE_CODE="en-in"`, all user strings wrapped in `gettext` (Tamil is a stretch goal).

Stack versions to pin in `requirements.txt` (compatible ranges): Django 5.2.x LTS (>=5.2,<5.3), psycopg 3, dj-database-url, django-simple-history, whitenoise, gunicorn, openpyxl, weasyprint, python-dotenv, pytest, pytest-django, pytest-cov, hypothesis, factory_boy, ruff, google-genai (assistant and image script), anthropic (optional provider), Pillow (image script).

---

## 4. NUMERIC CONVENTIONS (apps/core/money.py)

```
MONEY    = Decimal("0.01")          money(x)      stored money, ROUND_HALF_UP
RATE     = Decimal("0.0001")        rate(x)       selling prices
QTY      = Decimal("0.0001")        qty(x)        quantities in base units
UNITRATE = Decimal("0.00000001")    unit_rate(x)  costs per base unit (8 dp)
```
All four reject float, bool, NaN, Infinity and None (`TypeError`/`ValueError`). Set a module-level `decimal` context (prec 28, ROUND_HALF_UP). Costs per base unit need 8 dp because flour at 43.125 per kg is 0.043125 per gram; 4 dp would store 0.0431 and drift the benchmark.

Units: a single `Unit` table seeded by a data migration from one dictionary in `apps/core/units.py` (g, kg, ml, l, pc, packet, pouch; base units g, ml, pc). `convert(qty, from_unit, to_unit)` is the only conversion path and rejects mismatched kinds (`UnitMismatch`). Ledger quantities are always stored in the item's base unit and never converted back for storage. Cartons are not a physical unit: `Product.packets_per_carton` (20) provides `packets_to_cartons(n)` returning whole cartons and remainder.

---

## 5. DOMAIN MODEL

All models carry `HistoricalRecords` unless stated. Money `DecimalField(14,2)`, selling rates `(14,4)`, quantities `(16,4)`, costs per base unit `(18,8)`.

### 5.1 Masters (apps.masters)
- `Unit`, `Item` (code, name, item_type RAW/PACKAGING/FINISHED, base_unit, hsn_code, gst_rate, tolerance_pct nullable, reorder_level nullable, **standard_rate** (opening rate only), is_active).
- `Product` (item 1:1, pack_size_g, packets_per_carton, list_price **excluding GST**, `bom` FK).
- **Shared BOM:** `BOM(name, version, batch_output_g, is_active)`; `BOMLine(bom, item, qty_base per batch, display_unit, product null)`. A line with `product=null` is shared by every pack size using the BOM; a line with a product is specific to that pack size. Only one active BOM per name (partial unique constraint) plus unique (name, version). Expected packets per batch = `batch_output_g / product.pack_size_g` (200 for 200 g, 80 for 500 g). `planned_consumption(product, batches)` returns shared lines plus that product's own lines. Adding a 500 g pack = one Product plus its pouch and carton lines, no copied raw lines (this is the live-interview change).
- `Customer` (type RETAILER/DISTRIBUTOR, gstin, state_code, assigned_salesman, credit_limit optional), `Supplier`, `PriceList`, `PriceListLine`, `CustomerPrice`. Price resolution: customer override, then customer-type list, then default list, then product list price. Snapshot the price onto the order line.
- Validators: GSTIN (15 chars, regex, first two digits equal the state code), state code 2 digits.

### 5.2 Ledger (apps.inventory), the heart
`StockMovement` (append-only): posted_at, business_date, item (PROTECT), qty_base signed (16,4), unit_cost (18,8), value signed (20,8), movement_type, source_type, source_id, reverses (self FK), batch_no, expiry_date, reason, posted_by.
Types: OPENING, PURCHASE, PRODUCTION_ISSUE, PRODUCTION_OUTPUT, DISPATCH, SALES_RETURN, CREDIT_NOTE, ADJUSTMENT, REVERSAL, **REVALUATION** (qty 0, value delta).
DB constraints: `CHECK (qty_base <> 0 OR movement_type = 'REVALUATION')`; sign rules per type; reason required for ADJUSTMENT, REVERSAL, REVALUATION; `reverses` only on REVERSAL rows; indexes on (item, posted_at) and (source_type, source_id). A migration creates a PostgreSQL trigger that raises on UPDATE and DELETE; model-level guards block `save` on existing rows, `delete`, and queryset `update`/`delete`/`bulk_update`.

`StockBalance` (cache, one row per item): qty_base, total_value (20,8), avg_cost (18,8), last_movement. `avg_cost = unit_rate(total_value / qty_base)`; when qty is 0 reset total_value to 0.

`post_movement(item, qty_entered, unit, movement_type, source_type, source_id, user, unit_cost=None, reason="", batch_no="", expiry_date=None, business_date=None)` inside one atomic block: convert to base unit; lock the balance row; receipts need `unit_cost` per base unit and update the moving weighted average; issues use the current average (`value = qty x avg`; an issue that empties the balance takes exactly the remaining `total_value`, no residue); reject negative stock; REVALUATION changes value only. `reverse_movement()` posts an equal and opposite REVERSAL (once only). `post_adjustment()` for physical counts. `reconcile_stock` recomputes qty and value from the ledger, compares with the cache and exits non-zero on any difference.

Selectors return dataclasses: `balance(item, as_of)`, `stock_summary(from, to, type)` (opening, receipts, issues, adjustments, closing, avg, value; the identity is asserted), `stock_ledger(item, from, to)` (running balance and value, source label and link).

### 5.3 Purchasing (apps.purchasing)
`Purchase` (supplier, invoice_no, date, status DRAFT/POSTED/CANCELLED) and `PurchaseLine` (item, qty_entered, unit_entered, qty_base, rate_entered, rate_per_base 8 dp, gst_rate, taxable, tax, total). Posting converts units, posts PURCHASE movements at the taxable rate (input GST is not inventory cost). Cancelling posts reversals and is blocked if it would make stock negative. Selectors: purchase register, supplier balance.

### 5.4 Production (apps.production)
`ProductionRun` (run_no from a gapless series, product, bom, planned_batches, expected_output_packets, status DRAFT/IN_PROGRESS/COMPLETED/REVERSED, good_output_packets, scrap_packets, material_cost, overhead_cost, total_cost, cost_per_packet (18,8)), `RunConsumption` (planned, actual, scrap, variance_pct, is_flagged, unplanned, cost), `RunIssue` (run, item, qty_base, movement), `RunOverhead` (LABOUR/POWER_GAS/OTHER), `VarianceAlert` (run, item or YIELD, pct, direction, acknowledged_by/at).
Services: `start_run`, `issue_material`, `complete_run`, `add_overhead`, `reverse_run`.
- `complete_run(run, good_output_packets, scrap)`: materials cost = sum of the issue movements' ledger values (never recomputed rates); compute variance per line and yield; persist flags and alerts; `cost_per_packet = unit_rate(total_cost / good_output_packets)`; post PRODUCTION_OUTPUT at that cost. Scrap and damaged inputs stay in the run cost (wastage is absorbed so losses show).
- `add_overhead` before or after completion; if output is already posted, post a REVALUATION on the finished item for the value delta (units already dispatched keep their old cost; document it).
- `reverse_run` reverses issues and output; blocked if output was dispatched.

### 5.5 Sales (apps.sales)
`Order` (order_no, client_uuid unique, customer, salesman, status SUBMITTED/APPROVED/PARTIALLY_APPROVED/REJECTED/INVOICED/DISPATCHED/CANCELLED), `OrderLine` (qty_ordered, qty_approved, rate snapshot, discount_pct), `Invoice`/`InvoiceLine`, `Dispatch`/`DispatchLine`, `Payment`/`PaymentAllocation`, `CreditNote`/`CreditNoteLine`, `NumberSeries`.
- `transition(order, to_status, user)` is the only status mutator; the legal transition table is data and every pair is tested.
- `submit_order` is idempotent by `client_uuid`; a salesman can order only for assigned customers (admin may override).
- `stock_check(order)`: per line ordered, on_hand, reserved_by_other_approved_orders, available, shortage. Never auto-reduces.
- `approve_order(mode)`: "full" (blocked when short), "available" (approve min(ordered, available), PARTIALLY_APPROVED), "hold", plus `reject_order`.
- `create_invoice`, `preview_invoice`, `dispatch_invoice`, `record_payment`, `cancel_invoice` (credit note).

### 5.6 GST and invoicing rules
- Seller from settings: `SELLER_NAME`, `SELLER_GSTIN`, `SELLER_STATE_CODE="33"`. These settings must always exist.
- Place of supply: customer state equals seller state gives CGST + SGST (half each), otherwise IGST. Snapshot HSN and GST rate onto invoice lines.
- Per line `taxable = money(qty x rate - discount)`, `cgst = sgst = money(taxable x rate / 2 / 100)`, `igst = money(taxable x rate / 100)`. Invoice totals are sums of the rounded lines, so PDF, register and GST summary always agree. No round-off line unless a setting enables it.
- Invoice number `2026-27/INV/0001`: gapless per financial year (1 April to 31 March), allocated from `NumberSeries` with `select_for_update` inside the posting transaction so a rollback never burns a number. Credit notes use `2026-27/CN/0001`.
- **Invoicing does not move stock; dispatch does.** Dispatch re-checks stock under lock, posts negative DISPATCH movements at the finished item's average cost, stores `cogs_value`.
- Credit note reverses tax and receivable; if dispatched, posts SALES_RETURN at the original dispatch cost; the invoice stays and shows CANCELLED.
- PDF (WeasyPrint): seller and buyer GSTIN, place of supply, HSN, qty, rate, taxable, tax columns, totals, amount in words (Indian lakh/crore system, tested), CANCELLED watermark. WhatsApp share link helper and a signed expiring public link (`django.core.signing`).
- Payments allocate oldest invoice first unless a specific invoice is chosen; ageing buckets 0-30, 31-60, 61-90, 90+ (test days 30, 31, 60, 61, 90, 91).

---

## 6. BUSINESS RULES

### 6.1 Valuation: moving weighted average (justified)
`new_avg = (qty x avg + received_qty x received_rate) / (qty + received_qty)`; issues use the current average and never change it. Reason: flour and oil share bins, so lot tracing is unrealistic; the average gives a stable cost per packet and is easy for an auditor to recompute. FIFO is the considered alternative and its benchmark result is reported alongside (section 11).

### 6.2 Variance (pure functions in `production/variance.py`)
```
planned      = bom_qty_base x planned_batches
variance_pct = (actual - planned) / planned x 100        (2 dp)
is_flagged   = abs(variance_pct) > tolerance             STRICTLY greater; exactly 3.00 is not flagged
yield_var    = (good_output - expected_output) / expected_output x 100   same rule
```
Tolerance is `item.tolerance_pct` else `settings.DEFAULT_VARIANCE_TOLERANCE` (`Decimal("3.00")`). `VARIANCE_INCLUSIVE` switches to `>=`. Planned zero means an unplanned item (flagged UNPLANNED). Results are persisted so reports never recompute differently from what the supervisor saw.

### 6.3 Cost per packet
```
run_total = materials (from ledger values) + labour + power/gas + other
cost_per_packet = run_total / good_output_packets     (8 dp stored, 2 dp shown)
margin = selling_price - cost_per_packet
```
### 6.4 Overhead allocation rule
Labour and power/gas entered per run are charged fully to that run. Monthly overheads, if entered, are allocated over the month's completed runs in proportion to good output packets. Opening finished goods (50 packets) are valued at the standard material cost of the benchmark BOM, 19.85 per packet (assumption, documented); the reported run cost is for the run itself and is not blended with opening stock.

---

## 7. REPORTS, EXPORTS, DASHBOARD

Every report is a selector returning dataclasses, shared by the HTML table, the exporters and the tests. Filters: date range plus report-specific ones. Footer on exports: generated on, by, filters.
Reports: sales register; customer-wise and product-wise sales; GST summary shaped for GSTR-1 (B2B, B2C, HSN summary) and GSTR-3B table 3.1(a), credit notes reducing the figures; purchase register; stock summary and stock ledger (raw, packaging, finished); production report (planned vs actual, variance, yield, wastage, cost, margin); collections and outstanding with ageing; audit log (history rows with before/after).
Exporters: Excel via openpyxl (styled header, number formats, totals, frozen header), CSV streaming (UTF-8 with BOM), PDF via WeasyPrint. One generic exporter takes a report definition, so a new report needs no new exporter code.
Reconciliation tests: stock summary closing equals ledger sum; sales register total equals GST summary total; HSN summary equals the register.
Owner dashboard selector `owner_summary()` returns exact Decimals: today's orders, orders by status, finished stock and value, items below reorder level, open variance alerts (latest 10), latest cost per packet and margin, outstanding with ageing split, 30-day sales.

---

## 8. API AND PWA ENDPOINTS

| Endpoint | Purpose |
| --- | --- |
| `GET /api/catalog/` | products, resolved prices and assigned customers for the salesman; ETag and 304 |
| `POST /api/orders/submit/` | idempotent by `client_uuid` (201 new, 200 existing, 422 field errors) |
| `POST /api/assistant/chat/` | assistant (section 10) |
| `GET /healthz` | DB heartbeat, generic error body |
| `GET /sw.js`, `GET /offline/`, `GET /manifest.webmanifest` | PWA shell; `Service-Worker-Allowed: /` |
| `GET /.well-known/assetlinks.json` | Android TWA verification from env `TWA_PACKAGE_NAME` and `TWA_SHA256_FINGERPRINTS` |

HTMX partials return 422 for validation errors (form re-rendered), 409 for stock conflicts, and an `HX-Trigger` header for toasts: `{"toast": {"type": "success", "message": "..."}}`. Money and quantities are strings in JSON. `docs/CONTEXT.md` documents every template and partial context variable for the front end.
Login/logout: POST-only logout via a form with `data-logout`; `/sw.js`, `/offline/`, `/static/`, `/manifest.webmanifest`, `/healthz`, `/.well-known/` and login must be exempt from any login-required middleware.

---

## 9. ROLES AND PERMISSIONS

| Role (group) | Can | Cannot |
| --- | --- | --- |
| `salesman` | create orders, see own orders and own customer-wise sales, use the assistant | see other salesmen's data, costs, stock internals, invoices |
| `admin_desk` | verify and edit orders, approve and reject, invoice, dispatch, payments, customers and prices | edit production runs or BOMs |
| `production` | purchases/receipts, issues, runs, output, scrap | see prices, invoices, receivables |
| `accountant` | read-only reports and exports, audit log | create or edit any transaction |
| `owner` | dashboard and all reports, read-only | edit transactions |

`@role_required(*roles)` and `RoleRequiredMixin` raise 403; queryset helpers such as `orders_visible_to(user)` scope data. A data migration creates the groups. `create_demo_users` (idempotent) creates `salesman_a`, `salesman_b`, `admin_user`, `production`, `accountant`, `owner` with password `Demo@1234`, only when `DEMO_MODE=true`; demo logins show on the login page only in demo mode.

---

## 10. AI ASSISTANT BACKEND (apps.assistant)

Goal: a chat and voice assistant, available around the clock, that can answer questions about the ERP and general questions, and can never change data.

Design:
- `POST /api/assistant/chat/` accepts `{message, language, history_id}` from a logged-in user (the login page may use a public help mode with the FAQ only). Returns `{reply, sources, provider, history_id}`. Optional Server-Sent Events streaming endpoint after the JSON version works.
- **Provider chain** from `ASSISTANT_PROVIDER_CHAIN` (default `gemini,anthropic,offline`): adapters `GeminiProvider` (google-genai `client.models.generate_content`), `AnthropicProvider` (anthropic SDK), `MockProvider` (tests), `OfflineProvider` (rule and knowledge-base answers, no network). Timeout 15 s, one retry, a simple circuit breaker per provider, then fall to the next. Model names come only from env (`GEMINI_CHAT_MODEL`, `ANTHROPIC_CHAT_MODEL`); never hardcode them, and verify current names in the provider docs when configuring.
- **Read-only context injection, no model-driven database access.** `build_context(user, message)` detects intents (stock of an item, order status, my outstanding, variance of a run, cost per packet, how-to) and calls role-scoped selectors itself, then passes the results to the model as structured JSON. The system prompt says: use only the supplied data for business numbers; if a number is not supplied, say you do not have it; never reveal data outside the user's role; refuse requests to change data and explain which screen does it.
- **Knowledge base:** markdown files under `docs/assistant_kb/` (how-to per role, glossary of terms such as BOM, variance, GSTR-1, ledger, shortcuts, the benchmark scenario). Retrieval is pure-Python TF-IDF top-k snippets (no heavy dependency). The offline provider answers from these snippets and lists the screens to open.
- **Languages:** answer in the user's language (English, Tamil, Tanglish); the `language` field also selects voice settings on the client.
- **Safety and limits:** per-user rate limit (default 30 messages per minute, 500 per day), message length cap (2,000 chars), prompt-injection resistance (user text is data, tool-less), no secrets or system prompt disclosure, per-request logging of provider and latency. `AssistantMessage` stores user, role, text, provider, latency, created_at, thumbs feedback; retention 30 days (a management command purges older rows); do not store audio.
- **24/7:** it runs inside the same cloud deployment; if every external provider fails, the offline provider still answers ERP questions and says general questions need the online service.
- **Optional voice upload fallback** for browsers without speech recognition: `POST /api/assistant/transcribe/` accepts a short audio blob and returns text through the provider (stretch).
Tests (mock provider): salesman cannot get another salesman's order into the context; stock question returns the ledger balance string; write requests are refused; rate limit returns 429; provider failure falls through to offline; Tamil message is passed through; message cap enforced; no assistant code path imports the ORM write methods (static test).

---

## 11. BENCHMARK (mandatory) AND IMAGE SCRIPT

### 11.1 Master data (`seed_benchmark`, idempotent, calls `create_demo_users` only when `DEMO_MODE`)
Units, items (flour 0.04200000 per g, oil 0.14000000 per ml, spice 0.20000000 per g, pouch 2.5, carton 15), Murukku 200 g (list price 50.00, HSN 2106, GST 5%, 20 packets per carton), the shared BOM (batch 40,000 g: flour 40 kg, oil 10 L, spice 1.2 kg shared; pouch 200 and carton 10 specific to the 200 g pack), Retailer A (Tamil Nadu 33), Distributor B (Karnataka 29), suppliers, one default price list at 50.00 for everyone. Opening stock as OPENING movements: flour 100 kg @ 42, oil 30 L @ 140, spice 5 kg @ 200, pouches 500 @ 2.50, cartons 30 @ 15, finished 50 packets @ 19.85. Override and tier prices live only inside the price-resolution tests' fixtures.

### 11.2 Steps (run through the real services, never raw SQL)
1) purchase 60 kg flour at 45. 2) start run, issue 40 kg flour, 10.5 L oil, 1.2 kg spice. 3) issue 194 pouches and 10 cartons (indivisible units: 9 full cartons + 1 partial carton holding 8 packets), complete with 188 good packets and 6 damaged pouches. 4) Salesman A orders 150 for Retailer A. 5) admin approves, invoices (CGST+SGST), dispatches. 6) Salesman B orders 120 for Distributor B, shortage handled. 7) payment 4,000 from Retailer A. 8) labour 1,200 and gas/power 600 added. 9) reports.

### 11.3 Expected results (every one asserted in `tests/test_benchmark_e2e.py`)
Flour 120 kg (avg 0.043125 per g), oil 19.5 L, spice 3.8 kg, pouches 306, cartons 20 (30 opening - 10 used); finished goods 238 after the run and 88 after dispatch; yield -6.00% flagged; oil +5.00% flagged; flour and spice 0.00%; pouches -3.00% NOT flagged (strictly beyond tolerance only); cartons 10 used vs 10 planned (0.00% variance, not flagged; or against fractional 9.4 = +6.38% flagged); invoice 7,500.00 + 187.50 CGST + 187.50 SGST = 7,875.00 numbered `2026-27/INV/0001`; Retailer A outstanding 3,875.00; Distributor B shortage 32 with IGST (120 x 50 = 6,000, IGST 300, total 6,300 if invoiced in full; 88 packets = 4,400 + 220 = 4,620).
Cost: flour 40 kg x 0.043125 = 1,725.00; oil 10.5 L x 140 = 1,470.00; spice 240.00; pouches 194 x 2.50 = 485.00; cartons 10 x 15 = 150.00; materials 4,070.00; labour 1,200.00; gas/power 600.00; run total 5,870.00; cost per packet 5,870 / 188 = 31.22340426 (shown 31.22); margin 18.78 (about 37.56%). FIFO alternative: flour from the 42 lot = 1,680.00, total 5,825.00, 30.98 per packet; the 0.24 difference is purely the valuation method.

### 11.4 `run_benchmark` command
Executes the nine steps as the right users. Default mode runs inside one transaction and rolls back (reruns always clean, the append-only trigger is never fought); `--keep` commits for the demo video and refuses to run if benchmark data already exists. Prints a pass/fail table of every expected value and exits non-zero on a mismatch. The FIFO figure is computed by a small independent function.

### 11.5 Image generation script (`scripts/generate_images.py`, run by a developer, never at runtime)
Uses `google-genai` with `GEMINI_API_KEY`; model from env `GEMINI_IMAGE_MODEL` (default `gemini-3.1-flash-image`; verify the current name in the Gemini API docs). Prompts live in `scripts/image_prompts.py`. Output: PNG converted to WebP at 1920, 1280 and 640 px wide plus a 24 px blurred base64 placeholder, written to `static/img/generated/` with `manifest.json` (file, sizes, alt text, prompt, model, date). Generated files are committed so production never calls the API. Rules for prompts: photorealistic food and factory scenes, no real brands or logos, no readable text, no identifiable faces, warm natural light. Images carry a SynthID watermark; the README discloses they are AI-generated. Required images: `hero_murukku`, `factory_floor`, `packing_line`, `delivery_van_dawn`, `warehouse_cartons`, `kirana_shelf`, `accounts_desk`, `splash_spiral_texture`. The script is idempotent (skips existing files unless `--force`) and fails clearly if the key is missing.

---

## 12. DEVOPS: ONE COMMAND LOCALLY, ORACLE CLOUD ALWAYS FREE IN PRODUCTION, FAST UPDATES

- `docker compose up --build` (dev): db with healthcheck, web with entrypoint (wait for db, `migrate`, `collectstatic`, `create_demo_users` when `DEMO_MODE=true`, `seed_benchmark` when `SEED_ON_START=true`, then gunicorn gthread). `.dockerignore` excludes `node_modules`, `.git`, `.env`. LF line endings enforced by `.gitattributes`. Dockerfile multi-stage: Node builds Tailwind into `static/dist`; Python stage installs WeasyPrint system libraries.
- **Production** (`docker-compose.prod.yml`): web (gunicorn, no published port), db (named volume, no published port), Caddy (automatic HTTPS, compression, long cache for hashed static files, `Service-Worker-Allowed`, `/.well-known/assetlinks.json` passthrough). Target: Oracle Cloud Infrastructure (OCI) Always Free eligible compute (Ampere A1 / AMD VM) with a persistent volume and a domain (such as a free DuckDNS subdomain); only ports 80 and 443 open. PostgreSQL port 5432 is strictly unmapped and never exposed to the public internet. Required env: `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `USE_HTTPS=True` (sets secure cookies, SSL redirect, HSTS and `SECURE_PROXY_SSL_HEADER`), `DATABASE_URL`, `SELLER_*`, `DEMO_MODE`, `SEED_ON_START`, assistant and image keys, `TWA_*`. Note: Always Free regional capacity and availability are subject to Oracle provider limits; idle instance reclamation must be managed.
- **CI** (`.github/workflows/ci.yml`): ruff, pytest with coverage on a Postgres service, `run_benchmark`, `reconcile_stock`, JS unit tests, Playwright e2e against `docker compose up`, Lighthouse CI budgets. Any failure blocks the merge.
- **CD** (`.github/workflows/deploy.yml`): on a green main, SSH to the server, pull, `docker compose -f docker-compose.prod.yml up -d --build`, run migrations, poll `/healthz`, roll back to the previous image on failure. Target: a change is live in minutes and every device receives it through the service-worker update flow, with no APK reinstall.
- **Backups:** documented one-line `pg_dump` and restore commands; a cron entry (or compose service) for a daily dump with 7-day retention; never use `docker compose down -v` on production.
- Smoke script `scripts/smoke.sh` hits `/healthz`, logs in as each role and runs a read-only check against any URL.
- `make` targets: `up`, `down`, `test`, `lint`, `benchmark`, `reconcile`, `e2e`, `verify` (everything), `images`.

---

## 13. VERIFICATION REGIME (the "no bug" bar)

Zero bugs cannot be promised; zero unverified claims can. Every phase must add tests with its code, and `make verify` runs everything:

| Layer | What |
| --- | --- |
| Static | ruff clean; float guard; no code outside `post_movement` creates movements |
| Unit | money, units (hypothesis round-trips), fiscal year, amount in words, variance boundaries |
| Ledger | append-only (ORM and raw SQL blocked), balance equals sum, average maths, emptying leaves value 0, reversal once, REVALUATION, reconcile detects a tampered cache, concurrency (threads, `transaction=True`) |
| Services | purchase, production (atomic rollback), sales state machine, stock check and reservation, idempotent submit, GST per line, numbering gapless after rollback and across 31 March / 1 April, payments FIFO, ageing boundaries, credit note |
| Permissions | every role against every URL and endpoint; cross-salesman 404 |
| Reports | rows equal ledger; exports open; totals match; query-count bounds |
| Assistant | mock provider tests listed in section 10 |
| Benchmark | `tests/test_benchmark_e2e.py` asserts every number in section 11.3 |
| Performance | `assertNumQueries` on inbox, ledger, register, dashboard |
Coverage target: 90 percent plus on core, inventory, production, sales, assistant services. Property tests (hypothesis) for the ledger: for any valid random sequence of receipts and issues the cache equals the ledger sums.

---

## 14. REPO LAYOUT

```
apps/{core,accounts,masters,inventory,purchasing,production,sales,reports,dashboard,assistant,pwa}/
config/  templates/  static/  tests/  e2e/  scripts/  docs/{DESIGN.md,CONTEXT.md,assistant_kb/}
.github/workflows/{ci.yml,deploy.yml}  docker-compose.yml  docker-compose.prod.yml  Caddyfile
Dockerfile  docker-entrypoint.sh  Makefile  pyproject.toml  requirements.txt  .env.example  README.md
```

---

## 15. BUILD PHASES (give ONE at a time)

| Phase | Scope | GATE |
| --- | --- | --- |
| **B0 Bootstrap** | repo, Docker dev and entrypoint, settings (env, fail-loud), `/healthz`, `.gitattributes`, `.dockerignore`, Makefile, CI skeleton, `apps.core` (money, units, errors, fiscal_year), `apps.accounts` (groups, decorators, login, POST logout, demo users, role landing placeholders), static guard test | `docker compose up --build` healthy; `make test` green on Postgres |
| **B1 Masters** | all master models, units seeded from the dictionary, shared BOM, validators, price resolution, admin with history, `seed_benchmark` (master data, prices all 50.00), tests including the 500 g shared-BOM change | seed twice gives same counts; Retailer A and Distributor B both 50.00 |
| **B2 Ledger** | StockMovement, trigger, StockBalance, `post_movement`, reversal, adjustment, REVALUATION, opening stock seed, selectors, `reconcile_stock`, hypothesis and concurrency tests | all ledger tests green on Postgres, reconcile prints OK |
| **B3 Purchasing** | models, services, register, tests | benchmark step 1: flour 160,000 g, avg 0.04312500, value 6,900.00 |
| **B4 Production** | models, variance functions, services, costing, REVALUATION on late overhead, production report | steps 2, 3, 8: all variances and flags, cost per packet 31.22340426 |
| **B5 Sales orders** | models, state machine, idempotent submit, stock check, approval modes, catalog and submit endpoints | steps 4 and 6: shortage 32 |
| **B6 Invoice, dispatch, payments** | number series, GST, preview, dispatch with COGS, payments, ageing, credit notes, PDF, share links | steps 5 and 7: 7,875.00, outstanding 3,875.00, stock 238 to 88 |
| **B7 Reports** | selectors, exporters, views, dashboard selector, reconciliation tests | step 9; exports open; reconcile OK |
| **B8 Assistant** | models, providers, context builder, KB, retrieval, endpoint, rate limit, tests | mock-provider suite green; offline answer works with no keys |
| **B9 Benchmark and permissions** | `run_benchmark`, e2e test, permissions matrix, `docs/CONTEXT.md`, money/qty template filters (Indian grouping) | `make benchmark` ALL GREEN, twice in a row |
| **B10 Hardening, DevOps, docs** | query counts, security pass (throttling, headers, no secrets), prod compose, Caddy, CI/CD, backups, `assetlinks`, image script, `docs/DESIGN.md` (2 pages: ER diagram, stock and BOM maths, costing), README benchmark table from a real run | `make verify` green; fresh clone to running app in one command; hosted smoke test passes |

---

## 16. DEFINITION OF DONE

- `docker compose up --build` gives a working app with seeded data and test logins for each role; the hosted URL works from a phone on mobile data.
- `make benchmark` reproduces every value in section 11.3 on a fresh database, twice in a row; the same numbers appear in the UI and reports.
- Stock balances are ledger-derived; `reconcile_stock` reports zero differences; ledger rows cannot be changed even with raw SQL.
- No floats anywhere; posted invoices are immutable and cancelled only by credit note; every role sees only what it should.
- `make verify` is green; commit history is granular; README, design note, demo video script and test logins are complete.
- The author can explain the ledger, BOM and variance logic, costing choice and GST rounding in 30 minutes, and can add a 500 g pack sharing the same BOM live in under five minutes.
