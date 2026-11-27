# Kaveri Foods Order-to-Audit ERP — F3 Module Page Specifications

**Specification Date:** November 22, 2026  
**Version:** 3.1 (Complete 14-Module Frontend Blueprint)  
**Architecture:** Django 5.2 Server-Rendered Templates + Alpine.js + HTMX 2.0  
**Design Standard:** Industrial Dark Theme, Zero Floats (Decimal string representation), Indian Rupee Grouping  

---

## Module 1: Dashboard (`/dashboard/`)

### 1.1 Executive Owner Dashboard (`/dashboard/executive/`)
- **Navigation Location:** Primary Sidebar $\to$ `Dashboard` (Active for `owner`).
- **Page Layout:** 4-tier layout:
  - Top: Executive greeting, Plant online status, Refresh trigger.
  - KPI Strip (4 cards): Total Live Valuation (₹), Monthly Revenue (₹), Active SKUs, Critical Alerts Count.
  - Middle: Dual chart cards (Sales trend bar chart + Inventory category allocation ring).
  - Bottom: Dual tables (Recent Movements + Production Line Output).
- **Actions & Workflows:** Live refresh trigger (`hx-get="/api/v1/dashboard/metrics/" hx-target="#dashboard-surface"`), Filter by plant location.
- **Role Visibility:** `owner` (Full financial data visible).
- **Mobile Layout:** Stacked vertical KPI grid, charts resized to single-column SVG, tables enclosed in horizontal scroll.
- **Required API Data:** `GET /api/v1/dashboard/metrics/?role=owner`.

### 1.2 Salesman Terminal Dashboard (`/dashboard/salesman/`)
- **Navigation Location:** Primary Sidebar $\to$ `Dashboard` (Active for `salesman`).
- **Layout:** Daily target progress meter, Today's booked orders, Quick customer booking shortcuts, Pending delivery status.
- **Role Visibility:** `salesman` (Sensitive cost rates and factory valuation hidden).
- **Mobile Layout:** Large mobile touch buttons for rapid order entry on mobile phones.

---

## Module 2: Master Data Management (`/masters/`) — *Existing / Verified*

### 2.1 Product Master Directory (`/masters/products/`)
- **Navigation Location:** Sidebar $\to$ `Operations` $\to$ `Masters` $\to$ `Products`.
- **Table Columns:** SKU Code, Product Name, Category, Base UOM, Standard Cost (masked for salesman), Standard Price, Min Stock, Status, Actions.
- **Form Fields (Create/Edit):** Code, Name, Category (select), Base UOM (select), Standard Cost (Decimal 2 places), Standard Price (Decimal 2 places), Reorder Level, Min Stock Level, Max Stock Level, Description, Is Active (checkbox).
- **Actions:** Create SKU, View Detail Drawer, Edit Product, Toggle Active/Inactive.
- **Role Visibility:** `owner` & `admin_desk` (all fields); `salesman` (costs hidden).

### 2.2 Customer & Retailer Directory (`/masters/customers/`)
- **Table Columns:** Code, Customer Name, Type (Retailer/Wholesaler/Distributor), City, Phone, Credit Limit (₹), Payment Terms, Balance, Status.
- **Form Fields:** Code, Name, Type, GSTIN, PAN, Phone, Email, Billing Address, Shipping Address, Credit Limit, Credit Days, Salesman Assigned.
- **Role Visibility:** `owner`, `admin_desk`, `salesman`.

### 2.3 Supplier Master Directory (`/masters/suppliers/`)
- **Table Columns:** Code, Supplier Name, Material Categories, Contact Person, Phone, GSTIN, MSME Status, Status.
- **Form Fields:** Code, Name, Category, GSTIN, PAN, Contact Person, Phone, Email, Address, Bank Account Number (masked), Bank IFSC, Payment Terms.
- **Role Visibility:** `owner`, `admin_desk`, `production` (`salesman` blocked).

---

## Module 3: Procurement & Vendor Management (`/procurement/`) — *New*

### 3.1 Purchase Orders List (`/procurement/orders/`)
- **Navigation Location:** Sidebar $\to$ `Operations` $\to$ `Procurement` $\to$ `Purchase Orders`.
- **Table Columns:** PO Number, Supplier Name, Order Date, Expected Delivery, Total Amount (₹), Status (`DRAFT`, `APPROVED`, `PARTIAL_RECEIVED`, `COMPLETED`, `CANCELLED`), Actions.
- **Actions:** "Create Purchase Order" (primary CTA), View PO Slip, Approve PO, Download PDF, Cancel.
- **Role Visibility:** `owner`, `admin_desk`, `production`.

### 3.2 Purchase Order Form (`/procurement/orders/new/`)
- **Header Fields:** Supplier (combobox), Order Date (datepicker), Delivery Due Date, Destination Warehouse (select), Payment Terms, Notes.
- **Line Items Table (Alpine.js Repeater):**
  - Columns: Raw Material SKU (select), Quantity (Decimal 4 places), Unit Cost (Decimal 4 places), GST % (5%/12%/18%), Line Total.
  - "Add Item" button, Delete row button.
  - Footer: Subtotal, Total CGST, Total SGST, Grand Total (₹).
- **Workflows:** "Save as Draft", "Submit for Approval".

### 3.3 Goods Receipt Notes (GRN) (`/procurement/receipts/`)
- **Table Columns:** GRN Number, Linked PO, Supplier, Delivery Date, Delivery Challan #, Total Items, Inspection Status (`PENDING_QC`, `PASSED`, `REJECTED`), Actions.
- **GRN Entry Form:** PO selection auto-populates expected quantities; operator enters actual received quantity, rejected quantity, and supplier batch number.

---

## Module 4: Inventory Management (`/inventory/`) — *Existing / Verified*

### 4.1 Stock Balances Overview (`/inventory/overview/`)
- **Navigation Location:** Sidebar $\to$ `Operations` $\to$ `Inventory` $\to$ `Stock Overview`.
- **Table Columns:** SKU Code, Product Name, Category, Warehouse, On-Hand Qty, Allocated Qty, Available Qty, Valuation Rate (₹, masked for salesman), Total Valuation (₹, masked for salesman), Actions.
- **Actions:** Search by SKU/Warehouse, Filter by low stock, Export Excel/CSV (CWE-1236 sanitized).

### 4.2 Append-Only Stock Ledger (`/inventory/ledger/`)
- **Table Columns:** Timestamp, Tx Ref, Movement Type (`RECEIPT`, `ISSUE`, `TRANSFER`, `ADJUSTMENT`), Product, Warehouse, Inward (+), Outward (-), Running Balance, Rate (₹), Reference Doc.
- **Immutability Guarantee:** No edit or delete buttons exist; records are strictly read-only.

### 4.3 Material Movement Execution Form (`/inventory/movements/new/<type>/`)
- **Form Fields:** Movement Type (fixed), Source Warehouse (for Issue/Transfer), Destination Warehouse (for Receipt/Transfer), Reference Document, Notes.
- **Line Items:** Product, Batch (FIFO auto-allocated for issues), Quantity, Unit Cost.

---

## Module 5: Production & Manufacturing (`/production/`) — *New*

### 5.1 Bill of Materials (BOM) Recipe Register (`/production/bom/`)
- **Navigation Location:** Sidebar $\to$ `Operations` $\to$ `Production` $\to$ `Bill of Materials`.
- **Table Columns:** Recipe Code, Finished Good SKU, Standard Batch Size, Base UOM, Ingredient Count, Standard Material Cost (₹), Status, Actions.
- **BOM Form Fields:**
  - Header: Recipe Code, Product SKU, Standard Yield Quantity, Packaging Size (e.g. 200g), Labor Allowance (₹), Overhead Allowance (₹).
  - Ingredient Table: Raw Material SKU, Quantity per Batch, UOM, Scrap Allowance (%).

### 5.2 Production Batch Runs (`/production/runs/`)
- **Table Columns:** Run #, Batch Number, Recipe, Planned Qty, Actual Output Qty, Scrap Qty, Yield Variance (%), Status (`SCHEDULED`, `IN_PROCESS`, `QC_HOLD`, `COMPLETED`), Actions.
- **Batch Completion Modal:** Enter final packaged units, total scrap weight, downtime reason; auto-generates inventory movement posting finished goods to `WH-QA-FACILITY`.

---

## Module 6: Quality Control & Lab Testing (`/qc/`) — *New*

### 6.1 Inward Material Inspection (`/qc/inward/`)
- **Navigation Location:** Sidebar $\to$ `Operations` $\to$ `Quality Control` $\to$ `Inward Inspection`.
- **Table Columns:** Test Slip #, GRN Ref, Material SKU, Supplier, Batch #, Sample Date, Test Result (`PASS`, `REJECT`, `QUARANTINE`), Inspector, Actions.
- **QC Test Form:**
  - Parameters: Moisture Content (%), Free Fatty Acids (FFA %), Foreign Particles, Aroma/Odor.
  - Acceptance Decision: "Approve to Stock" or "Quarantine Lot".

### 6.2 Finished Goods Quality Release (`/qc/finished/`)
- **Table Columns:** Batch #, SKU Name, Packaging Integrity, Net Weight Verification (200g ± 2g), Crispness Index, Release Certificate #, Status.

---

## Module 7: Sales & Commercial Order Booking (`/sales/`) — *New*

### 7.1 Customer Order Booking (`/sales/orders/new/`)
- **Navigation Location:** Sidebar $\to$ `Commerce` $\to$ `Sales Orders` $\to$ `New Order`.
- **Header:** Customer (combobox with credit balance alert), Order Date, Expected Delivery, Price Book Tier.
- **Catalog Grid / Order Line Items:**
  - Visual SKU card with picture, available warehouse stock chip, and stepper quantity control (`+` / `-`).
  - Unit Price, Discount (%), GST (%), Line Total.
  - Live Order Summary bar pinned at bottom on mobile devices.
- **Validation:** Live credit limit breach alert; stock shortage warning.

### 7.2 Sales Orders Management List (`/sales/orders/`)
- **Table Columns:** Order #, Customer Name, Salesman, Order Date, Total Items, Net Amount (₹), Approval Status (`DRAFT`, `CONFIRMED`, `DISPATCHED`, `CANCELLED`), Actions.
- **Actions:** Confirm Order, Download Packing Slip, Cancel.

---

## Module 8: Dispatch, Logistics & Invoicing (`/dispatch/`) — *New*

### 8.1 Delivery Challans Register (`/dispatch/challans/`)
- **Navigation Location:** Sidebar $\to$ `Commerce` $\to$ `Dispatch` $\to$ `Delivery Challans`.
- **Table Columns:** Challan #, Sales Order Ref, Customer, Transporter Name, Vehicle #, Total Cartons, Dispatch Date, E-Way Bill #, Actions.
- **Challan Creation Form:** Select confirmed Sales Order; allocate physical lot batches; enter transport details (Driver phone, LR number).

### 8.2 GST Tax Invoices (`/dispatch/invoices/`)
- **Table Columns:** Invoice #, Challan #, Customer Name, GSTIN, Taxable Value (₹), CGST (₹), SGST (₹), IGST (₹), Invoice Total (₹), Payment Status (`UNPAID`, `PARTIAL`, `PAID`), Actions.
- **Invoice Detail View:** Printable GST-compliant Tax Invoice formatted for WeasyPrint PDF generation.

---

## Module 9: Finance, General Ledger & Audit (`/finance/`) — *New*

### 9.1 Chart of Accounts (`/finance/coa/`)
- **Navigation Location:** Sidebar $\to$ `Finance & Audit` $\to$ `Chart of Accounts`.
- **Layout:** Tree hierarchy: Assets (Current, Fixed) $\to$ Liabilities $\to$ Equity $\to$ Revenue $\to$ Expenses.
- **Actions:** Add Account Node, View Sub-Ledger.

### 9.2 Accounts Receivable Ageing Matrix (`/finance/receivables/`)
- **Table Columns:** Customer Name, Credit Limit, Current Outstanding (₹), 0–30 Days, 31–60 Days, 61–90 Days, >90 Days, Actions (Send Reminder, Log Collection).

---

## Module 10: GST & Statutory Compliance (`/gst/`) — *New*

### 10.1 GSTR-1 Outward Summary Sheet (`/gst/gstr1/`)
- **Navigation Location:** Sidebar $\to$ `Finance & Audit` $\to$ `GST Compliance` $\to$ `GSTR-1`.
- **Layout:** Standard government GSTR-1 breakdown tables: Table 4 (B2B), Table 5/7 (B2C), Table 8 (Nil/Exempt), Table 12 (HSN Summary).
- **Actions:** Filter by tax period (Month/Year), Export JSON for GST Portal.

---

## Module 11: HR, Labor & Attendance (`/hr/`) — *New*

### 11.1 Shift Attendance Register (`/hr/attendance/`)
- **Navigation Location:** Sidebar $\to$ `Administration` $\to$ `HR & Payroll` $\to$ `Attendance`.
- **Layout:** Daily shift roll call matrix (Morning, Evening, Night). Worker name, department (Frying, Packaging, Warehouse), Status (`PRESENT`, `ABSENT`, `LEAVE`), Overtime Hours.

---

## Module 12: Reports, BI & Analytics (`/reports/`) — *New*

### 12.1 Centralized Reporting Hub (`/reports/`)
- **Navigation Location:** Sidebar $\to$ `Finance & Audit` $\to$ `Reports`.
- **Report Catalog Cards:**
  - Sales & Commercial: Sales by SKU, Salesman Target vs Actual, Customer Revenue Ranking.
  - Production & QC: Yield Variance & Scrap Analysis, Machine Downtime Log.
  - Inventory & Supply Chain: Stock Ageing (>60 days), Reorder Forecast, Warehouse Space Utilization.
  - Finance: Balance Sheet, Profit & Loss Statement, Cash Flow Forecast.

---

## Module 13: User & Access Management (`/users/`) — *New*

### 13.1 User Accounts Directory (`/users/`)
- **Navigation Location:** Sidebar $\to$ `Administration` $\to$ `User Management`.
- **Table Columns:** Username, Full Name, Email, Assigned Roles / Groups, Last Login, Status (`ACTIVE`, `LOCKED`), Actions.
- **User Form:** Username, Email, First Name, Last Name, Role Group selection (`owner`, `admin_desk`, `salesman`, `production`, `accountant`), Active Status toggle.
- **Active Sessions View:** Monitored IP addresses, login timestamps, and "Revoke Session" button.

---

## Module 14: System Settings & Utilities (`/settings/`) — *New*

### 14.1 Enterprise Configuration (`/settings/`)
- **Navigation Location:** Sidebar $\to$ `Administration` $\to$ `Settings`.
- **Tabs:**
  1. *Company Profile:* Trade Name, Legal Entity Name, GSTIN, PAN, Registered Address, Factory Plant Addresses.
  2. *Printer & Hardware:* Thermal label printer dimensions (4×6 inch, 50×25 mm barcode stickers).
  3. *Email & Alerts:* Low stock notification thresholds, daily summary recipient emails.
  4. *System Telemetry:* Live Redis ping, PostgreSQL connection latency, Daphne active channels counter.
