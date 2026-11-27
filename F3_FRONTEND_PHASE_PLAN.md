# Kaveri Foods Order-to-Audit ERP — F3 Frontend Implementation Phase Plan

**Specification Date:** November 22, 2026  
**Version:** 3.1 (Frontend Construction Roadmap)  
**Implementation Strategy:** Frontend First $\to$ Visual QA $\to$ Backend Expansion  
**Constraint:** Zero database model changes, Zero migrations, Zero password modifications, 100% preservation of verified B2 Inventory and F2 Master Data.  

---

## 1. Phased Implementation Roadmap

The frontend build is partitioned into **6 manageable execution batches**, prioritized by supply chain workflow and operational criticality:

```mermaid
graph LR
    B1["Batch 1:<br>Foundation & Navigation"] --> B2["Batch 2:<br>Procurement & Quality"]
    B2 --> B3["Batch 3:<br>Production & BOM"]
    B3 --> B4["Batch 4:<br>Sales & Dispatch"]
    B4 --> B5["Batch 5:<br>Finance, GST & Reports"]
    B5 --> B6["Batch 6:<br>HR, Users & Settings"]
```

---

## 2. Detailed Batch Breakdown

### Batch 1: Frontend Foundation & Navigation Overhaul
- **Objective:** Upgrade global navigation, sidebar drawer, and breadcrumb systems to unlock all 14 module destinations.
- **Tasks:**
  1. Update `templates/components/sidebar.html`: Expand nested menus for Operations, Commerce, Finance, Administration, replacing locked placeholders with active links.
  2. Implement `apps/core/fixtures.py`: Standalone mock fixture provider for all unbuilt modules.
  3. Create Dedicated Dashboard Views:
     - Executive Owner Dashboard (`dashboard/executive.html`).
     - Salesman Terminal Dashboard (`dashboard/salesman.html`).
     - Plant Operations Dashboard (`dashboard/plant.html`).
     - Auditor Dashboard (`dashboard/audit.html`).
  4. Connect `/accounts/landing/` to route authenticated users directly to their rich dedicated dashboard rather than the static `role_placeholder.html`.
- **Deliverables:** 4 dashboard templates, updated sidebar component, `apps/core/fixtures.py`.
- **Verification:** Browser navigation test across all 6 roles.

---

### Batch 2: Procurement & Quality Control (Inward Supply Chain)
- **Objective:** Build complete purchasing and quality testing workflows (upstream for Phase B3).
- **Tasks:**
  1. Create `templates/procurement/`:
     - Purchase Orders List (`po_list.html`) with status pills and search.
     - Purchase Order Form (`po_form.html`) with Alpine.js line item repeater.
     - Purchase Order Detail / Slip (`po_detail.html`).
     - Goods Receipt Notes Register (`grn_list.html`).
     - GRN Inward Receipt Form (`grn_form.html`).
     - Vendor Bill 3-Way Match View (`bill_form.html`).
  2. Create `templates/qc/`:
     - Inward Quality Inspection Form (`inward_form.html`).
     - Quality Test Register (`inward_list.html`).
     - Quarantine & Rejection Log (`quarantine_list.html`).
- **Deliverables:** 9 templates, mock routing in `apps/core/views_preview.py`.
- **Verification:** Form validation, responsive table scroll, line item dynamic subtotal recalculation.

---

### Batch 3: Production & Manufacturing Operations
- **Objective:** Build recipes, work orders, floor requisitions, and finished goods release.
- **Tasks:**
  1. Create `templates/production/`:
     - Bill of Materials Directory (`bom_list.html`).
     - Recipe Builder Form (`bom_form.html`) with scrap percentage allowances.
     - Production Batch Runs (`run_list.html`).
     - Batch Completion & Yield Posting Modal (`output_form.html`).
     - Material Floor Requisition Form (`requisition_list.html`).
  2. Create `templates/qc/finished_list.html`:
     - Finished goods release certificate viewer.
- **Deliverables:** 6 templates.
- **Verification:** Yield variance calculations, mobile operator input responsiveness.

---

### Batch 4: Sales, Commercial Booking & Dispatch Logistics
- **Objective:** Build customer order taking, packing slips, delivery challans, and GST tax invoices.
- **Tasks:**
  1. Create `templates/sales/`:
     - Sales Orders List (`order_list.html`).
     - Order Booking Form (`order_form.html`) with credit limit checks.
     - Mobile Visual SKU Catalog (`catalog.html`) with rapid stepper quantities.
     - Sales Performance & Commission Sheet (`commissions.html`).
  2. Create `templates/dispatch/`:
     - Delivery Challan Register (`challan_list.html`).
     - Challan Creation Form (`challan_form.html`) with lot allocation.
     - GST Tax Invoice Generator & View (`invoice_detail.html`).
     - Transporter Directory (`transporter_list.html`).
- **Deliverables:** 8 templates.
- **Verification:** Tax invoice print stylesheet, mobile touch booking sheet.

---

### Batch 5: Finance, Accounting, GST Compliance & Reporting
- **Objective:** Build financial visibility, tax returns, and executive reports.
- **Tasks:**
  1. Create `templates/finance/`:
     - Chart of Accounts Tree (`coa.html`).
     - General Ledger Day Book (`daybook.html`).
     - Accounts Receivable Ageing Matrix (`receivables.html`).
     - Accounts Payable Schedule (`payables.html`).
     - Payment & Receipt Voucher Form (`payment_form.html`).
  2. Create `templates/gst/`:
     - GSTR-1 Outward Summary Sheet (`gstr1.html`).
     - GSTR-3B Worksheet (`gstr3b.html`).
     - E-Way Bill Tracker (`eway_list.html`).
  3. Create `templates/reports/`:
     - Centralized Reports Hub (`hub.html`).
     - Sales by SKU Report (`sales_by_sku.html`).
     - Inventory Ageing Report (`stock_ageing.html`).
- **Deliverables:** 11 templates.
- **Verification:** Ageing bucket formatting, print preview, table column sorting.

---

### Batch 6: HR, Labor, User Administration & Settings
- **Objective:** Build workforce management, operator account control, and system utilities.
- **Tasks:**
  1. Create `templates/hr/`:
     - Employee Directory (`employee_list.html`).
     - Shift Attendance Register (`attendance.html`).
     - Worker Wage Sheet (`payroll_list.html`).
  2. Create `templates/users/`:
     - User Accounts Register (`user_list.html`).
     - User Creation & Role Assignment Form (`user_form.html`).
     - Active Sessions Monitor (`sessions.html`).
  3. Create `templates/settings/`:
     - Company Profile Settings (`general.html`).
     - Printer & Barcode Preferences (`printers.html`).
     - System Telemetry & Health Dashboard (`health.html`).
- **Deliverables:** 9 templates.
- **Verification:** Role badge assignments, active session revocation UI.

---

## 3. Recommended First Implementation Batch (Batch 1)

**Scope of First Batch:**
1. **Sidebar Navigation Upgrade (`templates/components/sidebar.html`):** Activate all 14 module navigation targets with appropriate icon, category grouping, and role tags.
2. **Mock Fixture Engine (`apps/core/fixtures.py`):** Standalone data provider serving typed dictionaries for unbuilt modules.
3. **Four Role-Specific Dashboards:**
   - Executive Owner Dashboard (`dashboard/executive.html`).
   - Salesman Terminal (`dashboard/salesman.html`).
   - Plant Floor Operations (`dashboard/plant.html`).
   - Financial Auditor Station (`dashboard/audit.html`).
4. **Router Integration (`apps/accounts/views.py`):** Direct `/accounts/landing/` to render the authentic role dashboard instead of `role_placeholder.html`.

**Execution Rule:** Zero database changes; zero model migrations; 100% preservation of all existing Inventory and Master Data functionality.

---

## 4. Master Batch Progress Tracker

| Batch | Module Scope | Production Routes | Pytest Status | Playwright Browser Audit | Batch Status | Acceptance Report |
|---|---|---|---|---|---|---|
| **Batch 1** | Foundation & Role Dashboards | 4 Hubs | 165/165 Passed | 45/45 Passed | **COMPLETE** | [F3_2_BATCH1_FINAL_QA_REPORT.md](file:///C:/Users/aksha/OneDrive/Documents/nit/F3_2_BATCH1_FINAL_QA_REPORT.md) |
| **Batch 2** | Masters & Inventory Extensions | 21 Routes | 185/185 Passed | 48/48 Passed | **COMPLETE** | [F3_2_BATCH2_IMPLEMENTATION_REPORT.md](file:///C:/Users/aksha/OneDrive/Documents/nit/F3_2_BATCH2_IMPLEMENTATION_REPORT.md) |
| **Batch 3** | Procurement, Production & QC | 26 Routes | 207/207 Passed | 50/50 Passed | **COMPLETE** | [F3_2_BATCH3_IMPLEMENTATION_REPORT.md](file:///C:/Users/aksha/OneDrive/Documents/nit/F3_2_BATCH3_IMPLEMENTATION_REPORT.md) |
| **Batch 4** | Sales Orders & Dispatch Logistics | 15 Routes | 222/222 Passed | 148/148 Passed | **COMPLETE** | [F3_2_BATCH4_IMPLEMENTATION_REPORT.md](file:///C:/Users/aksha/OneDrive/Documents/nit/F3_2_BATCH4_IMPLEMENTATION_REPORT.md) |
| **Batch 5** | Finance, GST Compliance & Reports | 19 Routes | 239/239 Passed | 189/189 Passed | **COMPLETE** | [F3_2_BATCH5_IMPLEMENTATION_REPORT.md](file:///C:/Users/aksha/.gemini/antigravity/brain/4d5302b6-48c5-45ed-bf9e-1bbaf753d721/F3_2_BATCH5_IMPLEMENTATION_REPORT.md) |
| **Batch 6** | HR, Workforce, Users & RBAC | 10 Routes | 251/251 Passed | 183/183 Passed | **COMPLETE** | [F3_2_BATCH6_IMPLEMENTATION_REPORT.md](file:///C:/Users/aksha/.gemini/antigravity/brain/4d5302b6-48c5-45ed-bf9e-1bbaf753d721/F3_2_BATCH6_IMPLEMENTATION_REPORT.md) |

