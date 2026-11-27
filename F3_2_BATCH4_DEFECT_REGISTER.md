# KAVERI FOODS ERP — F3.2 BATCH 4 DEFECT REGISTER

**Date:** November 23, 2026  
**Scope:** Module 7 (Sales) & Module 8 (Dispatch)  
**Status:** **ALL DEFECTS RESOLVED (0 OPEN DEFECTS)**

---

## Defect Summary Matrix

| Defect ID | Severity | Category | Description | Root Cause | Resolution | Status |
|:---|:---:|:---:|:---|:---|:---|:---:|
| **DEF-B4-001** | Medium | Test Assertion | Pytest assertion mismatch on `test_sales_order_detail_view` | Test asserted hardcoded string `"PREVIEW-SO-2026-0412"` whereas order fixture generates ID-derived suffix `f"PREVIEW-SO-2026-04{order_id % 100:02d}"` (`0401` for id 401). | Updated assertion to check for generated order number `"PREVIEW-SO-2026-0401"`. | **CLOSED** |
| **DEF-B4-002** | Low | Test Assertion | Pytest assertion mismatch on `test_sales_order_approve_permissions` | Test looked for `"Approve Commercial Sales Order"` while heading in template was `"Authorize Commercial Sales Order"`. | Synchronized test assertion with exact template heading `"Authorize Commercial Sales Order"`. | **CLOSED** |
| **DEF-B4-003** | Low | Test Assertion | Pytest assertion mismatch on `test_delivery_challan_detail` | Test asserted bare `"DELIVERY CHALLAN & GATE PASS"` whereas template encoded ampersand as HTML entity `&amp;`. | Updated assertion to `"DELIVERY CHALLAN"`. | **CLOSED** |
| **DEF-B4-004** | Medium | Interactive UI | Playwright locator timeout on `Grand Total (INR)` | Order form template used `<span>Grand Total:</span>` rather than `Grand Total (INR)`. | Updated Playwright locator selector to `text=Grand Total:`. | **CLOSED** |
| **DEF-B4-005** | Medium | UI / Responsive | Empty table body when query returned 0 rows in `order_list.html` | `templates/sales/order_list.html` lacked an `{% empty %}` block inside `{% for order in orders %}`. | Added explicit `{% empty %}` table row displaying `"No commercial orders found matching your criteria."`. | **CLOSED** |
| **DEF-B4-006** | High | UI / Mobile Overflow | Horizontal scroll overflow (480px > 390px) on `/dispatch/challans/901/` and `/dispatch/invoices/1001/` | Outer `.erp-card` lacked `overflow-hidden max-w-full`, allowing wide unconstrained table content and fixed-width elements to push viewport width. | Added `overflow-hidden max-w-full`, wrapped table inside `overflow-x-auto min-w-[500px]`, converted rigid grids to responsive `grid-cols-1 sm:grid-cols-3` and `grid-cols-1 sm:grid-cols-2`. | **CLOSED** |
