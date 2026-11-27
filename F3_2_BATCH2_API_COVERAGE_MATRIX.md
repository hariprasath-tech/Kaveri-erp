# KAVERI FOODS ERP — F3.2 BATCH 2 API & ROUTE COVERAGE MATRIX

**Document ID:** KAVERI-F3.2-B2-API-001  
**Project:** Kaveri Foods ERP (Order-to-Audit)  
**Phase:** F3.2 Frontend Batch 2: Core Master Data & Inventory Management  
**Audit Date:** November 23, 2026  
**Status:** **AUTHORITATIVE & VERIFIED** (100% Contract Compliance)

---

## 1. Scope & Architectural Principles

In accordance with strict frontend engineering directives:
1. **Frontend First, Backend Expansion Later:** No new backend endpoints, migrations, or database alterations were introduced. All frontend views and templates bind strictly to existing Django URL patterns, views, and forms.
2. **Authoritative Backend Contracts:** Views, permissions, and models in `apps/masters/` and `apps/inventory/` serve as authoritative backend contracts.
3. **Zero Fake Live Data:** PostgreSQL database records are preserved intact. For zero-record tables (`Customer`, `Supplier`), in-memory deterministic fixtures (`apps/core/fixtures.py`) provide safe demonstration preview routes (`pk=0`) with explicit UI banners, eliminating the need to insert synthetic database records.
4. **Role-Based Security & Valuation Masking:** Sensitive valuation rates and values are strictly guarded server-side and omitted in templates for unauthorized roles (`salesman`, `production`, anonymous).

---

## 2. Comprehensive Route & API Coverage Matrix

| Module | URL Pattern | View Name / Handler | Django Model(s) | Data Source | Authorized Roles | Security & Guardrails | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **A: Products** | `/masters/products/` | `product_list_view` | `Product`, `ProductCategory`, `Unit` | Live PostgreSQL (`Product.objects.select_related(...)`) | Authenticated (Owner, Accountant, Admin Desk, Salesman, Production) | Query sanitization, Pagination (25/page), Search by SKU/Name | **VERIFIED ACTIVE** |
| **A: Products** | `/masters/products/<pk>/` | `product_detail_view` | `Product`, `ProductPrice`, `StockAlert` | Live PostgreSQL | Authenticated | Read-only detail, GST HSN code, Pricing rules | **VERIFIED ACTIVE** |
| **A: Products** | `/masters/products/new/` | `product_create_view` | `Product`, `ProductForm` | Live PostgreSQL | Owner, Admin Desk | CSRF protection, ModelForm validation, HSN validation | **VERIFIED ACTIVE** |
| **A: Products** | `/masters/products/<pk>/edit/` | `product_edit_view` | `Product`, `ProductForm` | Live PostgreSQL | Owner, Admin Desk | CSRF protection, Optimistic locking / validation | **VERIFIED ACTIVE** |
| **A: Products** | `/masters/products/export/csv/` | `product_export_csv` | `Product` | Live PostgreSQL | Authenticated | CWE-1236 Formula Injection sanitization (`'`, `=`, `+`, `-`, `@`) | **VERIFIED ACTIVE** |
| **A: Products** | `/masters/products/export/excel/` | `product_export_excel` | `Product` | Live PostgreSQL | Authenticated | MIME `application/vnd.openxmlformats-officedocument...` | **VERIFIED ACTIVE** |
| **B: Categories** | `/masters/categories/` | `category_list_view` | `ProductCategory` | Live PostgreSQL (`ProductCategory.objects.annotate(...)`) | Authenticated | Hierarchical tree view, Product count annotation | **VERIFIED ACTIVE** |
| **B: Categories** | `/masters/categories/new/` | `category_create_view` | `ProductCategory` | Live PostgreSQL | Owner, Admin Desk | CSRF protection, Unique slug/code validation | **VERIFIED ACTIVE** |
| **B: Categories** | `/masters/categories/<pk>/edit/` | `category_edit_view` | `ProductCategory` | Live PostgreSQL | Owner, Admin Desk | CSRF protection, Self-referential loop prevention | **VERIFIED ACTIVE** |
| **B: UOM** | `/masters/uom/` | `uom_list_view` | `Unit`, `UnitConversion` | Live PostgreSQL (`Unit.objects.prefetch_related(...)`) | Authenticated | Precision formatting (0-4 dp), Conversion matrix | **VERIFIED ACTIVE** |
| **B: UOM** | `/masters/uom/new/` | `uom_create_view` | `Unit` | Live PostgreSQL | Owner, Admin Desk | CSRF protection, Symbol uniqueness check | **VERIFIED ACTIVE** |
| **B: UOM** | `/masters/uom/conversions/new/` | `uom_conversion_create_view` | `UnitConversion` | Live PostgreSQL | Owner, Admin Desk | Non-zero conversion factor validation | **VERIFIED ACTIVE** |
| **C: Customers** | `/masters/customers/` | `customer_list_view` | `Customer` | Live PostgreSQL (`Customer.objects.all()`) | Authenticated | High-clarity empty state, Direct sample link | **VERIFIED ACTIVE** |
| **C: Customers** | `/masters/customers/0/` | `customer_detail_view` | In-Memory Fixture (`get_customer_preview_detail`) | Python In-Memory Object | Authenticated | Non-persisting preview banner, Actions disabled | **VERIFIED ACTIVE** |
| **C: Customers** | `/masters/customers/<pk>/` | `customer_detail_view` | `Customer` | Live PostgreSQL | Authenticated | Territory isolation for Salesman role | **VERIFIED ACTIVE** |
| **C: Customers** | `/masters/customers/new/` | `customer_create_view` | `Customer`, `CustomerForm` | Live PostgreSQL | Owner, Admin Desk, Salesman | GSTIN format validation (22AAAAA0000A1Z5), PAN check | **VERIFIED ACTIVE** |
| **C: Customers** | `/masters/customers/<pk>/edit/` | `customer_edit_view` | `Customer`, `CustomerForm` | Live PostgreSQL | Owner, Admin Desk | Credit limit verification, Audit trail tracking | **VERIFIED ACTIVE** |
| **D: Suppliers** | `/masters/suppliers/` | `supplier_list_view` | `Supplier` | Live PostgreSQL (`Supplier.objects.all()`) | Authenticated | High-clarity empty state, Direct sample link | **VERIFIED ACTIVE** |
| **D: Suppliers** | `/masters/suppliers/0/` | `supplier_detail_view` | In-Memory Fixture (`get_supplier_preview_detail`) | Python In-Memory Object | Authenticated | Sensitive banking masked, Non-persisting banner | **VERIFIED ACTIVE** |
| **D: Suppliers** | `/masters/suppliers/<pk>/` | `supplier_detail_view` | `Supplier` | Live PostgreSQL | Authenticated | Bank account masking for non-accounting roles | **VERIFIED ACTIVE** |
| **D: Suppliers** | `/masters/suppliers/new/` | `supplier_create_view` | `Supplier`, `SupplierForm` | Live PostgreSQL | Owner, Admin Desk | MSME registration check, GSTIN validation | **VERIFIED ACTIVE** |
| **D: Suppliers** | `/masters/suppliers/<pk>/edit/` | `supplier_edit_view` | `Supplier`, `SupplierForm` | Live PostgreSQL | Owner, Admin Desk | CSRF protection, Audit logging | **VERIFIED ACTIVE** |
| **E: Warehouses** | `/inventory/warehouses/` | `warehouse_list_view` | `Warehouse`, `StorageLocation` | Live PostgreSQL (`Warehouse.objects.annotate(...)`) | Authenticated | Deep links to locations and stock balances | **VERIFIED ACTIVE** |
| **E: Warehouses** | `/inventory/warehouses/new/` | `warehouse_create_view` | `Warehouse` | Live PostgreSQL | Owner, Admin Desk | Plant ID association, Address verification | **VERIFIED ACTIVE** |
| **E: Locations** | `/inventory/locations/` | `location_list_view` | `StorageLocation`, `Warehouse` | Live PostgreSQL (`StorageLocation.objects.select_related(...)`) | Authenticated | Filter by warehouse ID, Aisle/Rack hierarchy | **VERIFIED ACTIVE** |
| **E: Locations** | `/inventory/locations/new/` | `location_create_view` | `StorageLocation` | Live PostgreSQL | Owner, Admin Desk | Unique location code per warehouse constraint | **VERIFIED ACTIVE** |
| **F: Stock Overview** | `/inventory/overview/` | `stock_overview` | `StockBalance`, `Product`, `Warehouse` | Live PostgreSQL + Dashboard KPIs (`get_inventory_dashboard_metrics`) | Authenticated (Masked for Salesman/Prod) | **Role-Based Valuation Masking**: Unit Rate & Total Value completely hidden from Salesman/Prod | **VERIFIED ACTIVE** |
| **G: Stock Ledger** | `/inventory/ledger/` | `stock_ledger_view` | `StockLedger`, `Product`, `Warehouse` | Live PostgreSQL (`StockLedger.objects.order_by('-created_at')`) | Authenticated | Read-only append-only ledger, Inward/Outward tracking | **VERIFIED ACTIVE** |
| **G: Movements** | `/inventory/movements/` | `stock_movement_list` | `StockMovement`, `StockMovementItem` | Live PostgreSQL (`StockMovement.objects.prefetch_related(...)`) | Authenticated | Status badges (Draft, Confirmed, Cancelled) | **VERIFIED ACTIVE** |
| **G: Adjustments** | `/inventory/adjustments/` | `stock_adjustment_list` | `StockMovement` (type=ADJUSTMENT) | Live PostgreSQL | Owner, Accountant, Admin Desk | Reason code requirement, Verification workflow | **VERIFIED ACTIVE** |
| **H: Batches** | `/inventory/batches/` | `batch_list_view` | `Batch`, `Product` | Live PostgreSQL (`Batch.objects.select_related('product')`) | Authenticated | FIFO shelf-life progress bar, Expiry status badges | **VERIFIED ACTIVE** |

---

## 3. Role-Based Access Control (RBAC) & Security Guardrails

### 3.1 Valuation Masking Contract
The table below specifies access control for sensitive valuation fields across all Master Data & Inventory endpoints:

| Sensitive Field | Owner | Accountant | Admin Desk | Salesman | Production |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Standard Cost / Purchase Rate** | ALLOWED | ALLOWED | ALLOWED | **MASKED (DENIED)** | **MASKED (DENIED)** |
| **Stock Valuation Rate** | ALLOWED | ALLOWED | ALLOWED | **MASKED (DENIED)** | **MASKED (DENIED)** |
| **Total Inventory Value (₹)** | ALLOWED | ALLOWED | ALLOWED | **MASKED (DENIED)** | **MASKED (DENIED)** |
| **Physical Stock Quantities** | ALLOWED | ALLOWED | ALLOWED | ALLOWED | ALLOWED |
| **Batch Expiry & Shelf Life** | ALLOWED | ALLOWED | ALLOWED | ALLOWED | ALLOWED |
| **Customer Credit Limit / Outstanding** | ALLOWED | ALLOWED | ALLOWED | ALLOWED (Territory) | **DENIED** |
| **Supplier Bank Details** | ALLOWED | ALLOWED | **MASKED** | **DENIED** | **DENIED** |

*Verification Evidence:* Automated Playwright assertion on `/inventory/overview/` confirmed that `salesman` session DOM contains zero instances of `Rate` or `Value` headers or currency totals, while `owner` session displays full precision values.

---

## 4. Decimal Precision & Financial Integrity

All endpoints and template representations conform to ERP Zero-Float specifications:
- **Physical Quantities:** `Decimal("0.0001")` (4 decimal places). Rendered with standard trimming where appropriate (e.g. `1,250.0000`).
- **Valuation Rates & Unit Costs:** `Decimal("0.00000001")` (8 decimal places for moving average calculations).
- **Financial Balances & Totals:** `Decimal("0.01")` (2 decimal places) with Indian Rupee formatting (`₹ 1,23,456.78`).

---

## 5. Future Phase Integration Points

| Module | Dependent Future Phase | Integration Point |
| :--- | :--- | :--- |
| **Customer Master** | Phase 3.3 (Sales Orders) | Dropdown lookup, credit limit verification, territory auto-assignment |
| **Supplier Master** | Phase 3.4 (Purchase Orders) | Vendor evaluation scorecards, AP ledger balance sync |
| **Stock Ledger** | Phase 4.1 (General Ledger) | Automated double-entry inventory valuation journal creation |
| **Batch Tracking** | Phase 4.2 (Production Batches) | Bill of Materials (BOM) lot allocation and recall traceability |
