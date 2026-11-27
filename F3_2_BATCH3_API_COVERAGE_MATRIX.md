# KAVERI FOODS ERP — F3.2 BATCH 3 API & ROUTE COVERAGE MATRIX

**Document ID:** KAVERI-F3.2-B3-API-001  
**Project:** Kaveri Foods ERP (Order-to-Audit)  
**Batch Scope:** Inward Supply Chain, Quality & Manufacturing Operations  
**Date:** November 23, 2026  
**Status:** **100% COVERAGE VERIFIED**

---

## 1. Master Route & Endpoint Coverage Matrix

The following matrix documents all 26 endpoints implemented, stabilized, and verified across Module 3 (Procurement), Module 6 (Quality Control), and Module 5 (Production Planning & Manufacturing):

| # | Endpoint / Route | View / Handler | HTTP Methods | Authorized Roles | Data Source / Model Contract | Status |
| :- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | `/procurement/` | `ProcurementDashboardView` | GET | All authenticated | Aggregated Metrics / `get_purchase_orders_preview()` | **LIVE** |
| **2** | `/procurement/orders/` | `PurchaseOrderListView` | GET | All authenticated | Live QuerySet / `get_purchase_orders_preview()` | **LIVE** |
| **3** | `/procurement/orders/new/` | `PurchaseOrderCreateView` | GET, POST | owner, accountant, admin_desk | `Supplier`, `Product`, `Warehouse` | **LIVE** |
| **4** | `/procurement/orders/<pk>/` | `PurchaseOrderDetailView` | GET | All authenticated | Live `PurchaseOrder` / `get_purchase_order_detail_preview()` | **LIVE** |
| **5** | `/procurement/orders/<pk>/edit/` | `PurchaseOrderUpdateView` | GET, POST | owner, accountant, admin_desk | Live `PurchaseOrder` / Preview Form | **LIVE** |
| **6** | `/procurement/orders/<pk>/approve/`| `PurchaseOrderApproveView` | GET, POST | owner, accountant | Server-side role guard / Status update | **LIVE** |
| **7** | `/procurement/receipts/` | `GoodsReceiptListView` | GET | All authenticated | Live QuerySet / `get_goods_receipts_preview()` | **LIVE** |
| **8** | `/procurement/receipts/new/` | `GoodsReceiptCreateView` | GET, POST | owner, admin_desk, production | `Supplier`, `Warehouse`, Intake form | **LIVE** |
| **9** | `/procurement/receipts/<pk>/` | `GoodsReceiptDetailView` | GET | All authenticated | Live `GoodsReceipt` / `get_goods_receipt_detail_preview()` | **LIVE** |
| **10**| `/procurement/bills/` | `VendorBillListView` | GET | owner, accountant, admin_desk | Live QuerySet / `get_purchase_bills_preview()` | **LIVE** |
| **11**| `/procurement/bills/new/` | `VendorBillMatchView` | GET, POST | owner, accountant | 3-Way Match Algorithm / Live PO/GRN | **LIVE** |
| **12**| `/qc/` | `QCDashboardView` | GET | All authenticated | Aggregated KPI Metrics / Lab Summary | **LIVE** |
| **13**| `/qc/inward/` | `QCInwardListView` | GET | All authenticated | Live QuerySet / `get_qc_inward_preview()` | **LIVE** |
| **14**| `/qc/inward/<pk>/test/` | `QCInwardTestView` | GET, POST | owner, admin_desk, production | Lab Test Entry / `get_qc_inward_detail_preview()` | **LIVE** |
| **15**| `/qc/inprocess/` | `QCInProcessListView` | GET, POST | All authenticated | Telemetry Logs / `get_qc_inprocess_preview()` | **LIVE** |
| **16**| `/qc/finished/` | `QCFinishedListView` | GET, POST | All authenticated | Quality Release / `get_qc_finished_preview()` | **LIVE** |
| **17**| `/qc/quarantine/` | `QCQuarantineListView` | GET, POST | All authenticated | Bay Q-01 Register / `get_qc_quarantine_preview()` | **LIVE** |
| **18**| `/production/` | `ProductionDashboardView`| GET | All authenticated | Plant Ops KPI / Efficiency Gauge | **LIVE** |
| **19**| `/production/bom/` | `BOMListView` | GET | All authenticated | Live QuerySet / `get_bom_recipes_preview()` | **LIVE** |
| **20**| `/production/bom/new/` | `BOMCreateView` | GET, POST | owner, accountant, production | Multi-tier recipe builder / `Product` Master | **LIVE** |
| **21**| `/production/bom/<pk>/` | `BOMDetailView` | GET | All authenticated | Recipe Spec / Scoped Costing Rollup | **LIVE** |
| **22**| `/production/runs/` | `ProductionRunListView` | GET | All authenticated | Live QuerySet / `get_production_runs_preview()` | **LIVE** |
| **23**| `/production/runs/new/` | `ProductionRunCreateView`| GET, POST | owner, production, admin_desk | Batch Launch Form / `BOM` Allocation | **LIVE** |
| **24**| `/production/runs/<pk>/` | `ProductionRunDetailView`| GET | All authenticated | Run Telemetry / `get_production_run_detail_preview()`| **LIVE** |
| **25**| `/production/runs/<pk>/output/` | `ProductionRunOutputView`| GET, POST | owner, production | Good Yield / Scrap Declaration Form | **LIVE** |
| **26**| `/production/requisitions/` | `RequisitionListView` | GET | All authenticated | Material Staging / `get_requisitions_preview()` | **LIVE** |

---

## 2. Server-Side Role Authorization Matrix

| Role | Procurement View | PO Approval | Inward QC Entry | Finished Goods Release | BOM View (Technical) | BOM Costing Rollup | Batch Run Launch | Batch Scrap Post |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Owner** | Yes | **Yes** | Yes | **Yes** | Yes | **Yes** | Yes | Yes |
| **Accountant** | Yes | **Yes** | Yes | No | Yes | **Yes** | No | No |
| **Production** | Yes | No | Yes | No | Yes | **MASKED** | **Yes** | **Yes** |
| **Admin Desk** | Yes | No | Yes | No | Yes | **MASKED** | Yes | No |
| **Salesman** | No | No | No | No | No | **MASKED** | No | No |

---

## 3. Form Validation & Data Integrity

1. **CSRF Protection:** All mutating endpoints (`POST`) enforce strict Django CSRF validation (`{% csrf_token %}`).
2. **Alpine.js Dynamic Compute:**
   - Tax Calculations: 5% GST (2.5% CGST + 2.5% SGST) automatically calculated on PO line items.
   - 3-Way Match Variance: Automatic detection of unit price discrepancies or quantity over-billing ($Variance = Bill - PO$).
   - Yield & Scrap Balancing: Automatic verification that $Recorded Good Yield + Scrap + Rework = Total Output Batch Weight$.
3. **Database Guardrails:** No schema mutations or migrations were added. Live tables (`Supplier`, `Product`, `Warehouse`) are utilized for relational lookups with safe deterministic fallback to preview fixtures.
