# Kaveri Foods Order-to-Audit ERP — System Design Note

**Author:** Software Developer Intern Candidate  
**Client / Benchmark Scenario:** Kaveri Foods (Murukku & Savory Manufacturer, Tamil Nadu)  
**Evaluation:** Centre for Digital Infrastructure, NIT Tiruchirappalli — Winter 2026  
**Document Version:** 2.4.0 (Production Release)  

---

## 1. Executive Summary & Problem Context

Small and mid-sized food processing plants in India face a persistent operational chasm: daily floor operations (sales orders, ingredient purchases, mixing runs, packing, delivery challans) occur in disconnected spreadsheets or paper chits, while statutory tax compliance and year-end audits occur months later in separate accounting packages. This decoupling creates:
1. **Inventory Discrepancy:** Physical stock does not match book stock due to unrecorded frying losses, seasoning wastage, and damaged pouches.
2. **Batch Untraceability:** Inability to pinpoint which raw material lot (e.g., flour batch or oil barrel) went into a specific carton of finished Butter Murukku.
3. **Delayed Statutory Audit:** GST returns (GSTR-1, GSTR-3B) and cost audits require tedious manual reconciliation, risking tax penalties and stock write-offs.

The **Kaveri Foods Order-to-Audit ERP** bridges this gap through a unified, single-source-of-truth architecture. Every event—from a salesman booking an order on an Android phone to a supervisor logging a boiling run—is captured at the source and immediately propagates through an **append-only stock ledger**, automated recipe costing, and gapless GST tax accounting.

---

## 2. Technical Stack & Architectural Rationale

```
+-----------------------------------------------------------------------------------+
|                        CLIENT INTERFACE LAYER                                     |
|  Tailwind CSS (Zero-Runtime UI)  *  Alpine.js (Reactive Islands)  *  HTMX (Hypermedia) |
|  Progressive Web App (PWA)       *  Web Speech API & Audio Worklet                |
+-----------------------------------------------------------------------------------+
                                       |  HTTP/2, WebSockets (Daphne ASGI)
+-----------------------------------------------------------------------------------+
|                        APPLICATION PROCESS LAYER                                  |
|  Django 5.2 LTS (Python 3.12)    *  Channels 4.2 (Redis Channel Layer)            |
|  14 Modular Domain Apps          *  Hey Dragon Voice/Chat Assistant Engine        |
+-----------------------------------------------------------------------------------+
                                       |  Connection Pooling & Cache
+-----------------------------------------------------------------------------------+
|                        DATA & CACHING LAYER                                       |
|  PostgreSQL 16 (Relational DB)   *  Redis 7 (In-Memory Cache & Broadcast Queues)  |
|  Append-Only Ledger Architecture *  B-Tree Indexes, ACID Serialized Transactions  |
+-----------------------------------------------------------------------------------+
```

### Stack Selection Trade-Offs:
1. **Django 5.2 LTS + Daphne ASGI:** Provides enterprise-grade ORM robustness, strict session security, and native asynchronous support for real-time WebSocket notifications without requiring complex Node microservices.
2. **PostgreSQL 16:** Chosen for transactional integrity, strict foreign key constraints, composite unique indexing, and native `NUMERIC(14, 4)` precision required for multi-tier spice formulation and rupee-paisa financial balancing.
3. **Tailwind CSS + Alpine.js + HTMX:** Eliminates heavy Single Page Application (SPA) build overhead and JavaScript framework bloat. Yields ultra-fast first-contentful-paint (<300ms) on low-end factory mobile devices while retaining reactive interactivity.
4. **Redis 7:** Delivers millisecond-level channel layer broadcasting for multi-operator stock updates and background caching.

---

## 3. Core Architectural Primitives

### 3.1 The Append-Only Stock Ledger
The fundamental design axiom of the system is: **Stock balances are never directly updated; they are derived from an immutable stream of ledger entries.**

```
[Purchase Receipt (GRN)] --------(+)---> [                  ]
[Production Issue] --------------(-)---> [                  ]
[Production Output] -------------(+)---> [   STOCK LEDGER   ] ===> Current Balance = Sum(Entries)
[Dispatch / Tax Invoice] --------(-)---> [  (Append-Only)   ]
[Stock Adjustment / Audit] -----(+/-) -> [                  ]
```

- **Traceability:** Every ledger record stores `timestamp`, `product_id`, `warehouse_id`, `batch_id`, `quantity_change`, `running_balance`, `transaction_type`, `reference_document_id`, and `operator_id`.
- **Integrity Guarantee:** Physical deletion of ledger rows is restricted at both the ORM and database constraint levels. Corrective adjustments require issuing an offsetting adjustment entry with an authorized audit reason.

### 3.2 Recipe Bill of Materials (BOM) & Variance Engine
For a food manufacturing benchmark (e.g., 200g Butter Murukku):
1. **Standard Formulation (BOM):** Defines the exact ratio of Rice Flour, Besan, Pure Butter, Edible Vegetable Oil, Sesame Seeds, Salt, and Printed Standup Pouches required per 100 kg finished output.
2. **Planned vs. Actual Consumption:** When a production batch run is completed, the system calculates theoretical standard usage against actual floor consumption.
3. **Yield & Wastage Tracking:** Variances exceeding acceptable food tolerance limits (e.g., >2.5% frying oil absorption loss) trigger automated supervisor review alerts.
4. **Packet Cost Calculation:** True cost per packet is derived in real time:
   $$\text{Unit Cost} = \frac{\sum (\text{Actual Ingredient Costs}) + \text{Packaging} + \text{Direct Labor Allocation}}{\text{Total Usable Packets Produced}}$$

---

## 4. End-to-End Functional Loops

```
===================================================================================
1. PROCUREMENT LOOP:
   PO Creation -> Vendor Delivery -> Inward QC Inspection -> GRN Inward -> Vendor Bill
   (Stock Ledger: Raw Material (+) | Accounts Payable (+))

2. MANUFACTURING LOOP:
   Production Plan -> Material Requisition -> Kitchen Run -> Yield Output & QC Lock
   (Stock Ledger: Raw Material (-) | Finished Goods (+))

3. SALES & ORDER-TO-CASH LOOP:
   Salesman Mobile Order -> Credit & Price Tier Check -> Staging -> Tax Invoice & E-Way
   (Stock Ledger: Finished Goods (-) | Accounts Receivable (+))

4. AUDIT & STATUTORY LOOP:
   Ledger Balances + Tax Invoices -> GSTR-1 / GSTR-3B Return Tables -> P&L & Balance Sheet
===================================================================================
```

### 4.1 Order-to-Cash & Gapless Invoicing
- **Multi-Tier Pricing:** Dynamically resolves selling price per customer hierarchy (`Customer Custom Override` > `Wholesale Tier` > `Retail Standard Price`).
- **Sequential Invoicing:** Gapless fiscal invoice numbers (e.g., `KF/2026-27/0001`) enforced via atomic database sequence counters, eliminating statutory compliance gaps under Indian GST law.
- **Delivery Challan & E-Way Bill Integration:** Automated threshold evaluation (> ₹50,000 consignment value) triggers mandatory E-Way bill metadata generation.

---

## 5. Security & Role-Based Access Control (RBAC)

The system enforces strict role isolation across 6 organizational personas:

| Role Name | Scope & Authority | Primary Landing Route |
| :--- | :--- | :--- |
| **Factory Owner** | Complete visibility: Executive P&L, audit logs, cost variance, system configuration. | `/accounts/owner/` |
| **Admin Desk** | Order verification, billing clearance, customer credit limit overrides, transporter assignment. | `/accounts/admin-desk/` |
| **Plant Supervisor** | Production runs, BOM execution, material requisition, contractor muster. | `/accounts/production/` |
| **Chartered Accountant** | Daybook entries, COA management, bank reconciliation, GSTR-1 & GSTR-3B filings. | `/accounts/accountant/` |
| **Sales Executive A** | Route orders, retail catalog browsing, commission tracking, customer registration. | `/accounts/salesman/` |
| **Sales Executive B** | Territory order booking, live order tracking, customer outstanding dues view. | `/accounts/salesman/` |

- **Password Protection:** PBKDF2 with SHA-256 (1,000,000 iterations).
- **Session Hardening:** HTTP-only cookies, strict CSRF validation on all state mutations, timing-attack-resistant authentication backends.

---

## 6. Real-Time AI Assistant ("Hey Dragon")

"Hey Dragon" is an integrated natural-language voice and text assistant tailored specifically for plant floor operators:
- **Speech Processing:** Uses HTML5 Web Speech API with fallback to real-time audio chunk processing via WebSockets (`/ws/erp/`).
- **Domain Lexicon Engine:** Phonetic mapping for plant dialect and food manufacturing terms (e.g., "Butter Murukku", "Pouch", "Besan", "Batch Run", "Stock level").
- **Read-Only Assistant Gate:** Natural language queries access real-time stock balances, batch statuses, and pending orders through sanitized query adapters without permitting unauthenticated database mutations.

---

## 7. Reliability, Deployment & Verification

- **Docker Compose Topology:** One command launch (`docker compose up -d`) encapsulating Web (`daphne`), Database (`postgres:16-alpine`), and Cache (`redis:7-alpine`).
- **Idempotent Bootstrapping:** Startup entrypoint automatically runs database migrations and verifies demo operator accounts (`Demo@1234`).
- **Automated Test Coverage:**
  - **Pytest Suite:** 302 automated backend tests passing with 0 failures.
  - **Playwright Crawler:** 66 / 66 canonical web routes verified with HTTP 200.
  - **CRUD Assertions:** 14 / 14 live database schema and constraint checks verified.
