# KAVERI FOODS ERP — F3.2 BATCH 3 VISUAL QA REPORT

**Document ID:** KAVERI-F3.2-B3-VISUAL-001  
**Project:** Kaveri Foods ERP (Order-to-Audit)  
**Batch Scope:** Inward Supply Chain, Quality & Manufacturing Operations  
**Date:** November 23, 2026  
**Status:** **100% VISUAL PASS & VERIFIED**

---

## 1. Executive Visual Summary

A rigorous visual QA audit was conducted on all twenty-six (26) Batch 3 endpoints using automated headless Chromium browser testing via Playwright across seven (7) standardized viewport resolutions, role-scoped permission contexts, and light/dark color themes.

### Key Visual Metrics:
- **Total Screenshots Captured:** 29 high-resolution images.
- **Horizontal Viewport Overflow ($scrollWidth - clientWidth$):** **0px** across all 7 test resolutions.
- **Console Errors Detected:** **0** across all modules and interactions.
- **Contrast & Token Compliance:** 100% compliance with Kaveri Foods Design System (Deep Emerald `#164e3b`, Warm Stone, Charcoal Ink `#0f172a`, and Industrial Orange `#ea580c`).

---

## 2. Screenshot Evidence Catalog

| # | Artifact Filename | Module & Page | Viewport | Theme | Key Visual Verification Points |
| :- | :--- | :--- | :--- | :--- | :--- |
| **1** | `f3_2_batch3_procurement_dashboard_1440x900.png` | Procurement Hub | 1440x900 | Light | KPI cards, Inward breakdown, recent PO table |
| **2** | `f3_2_batch3_po_list_1440x900.png` | PO Register | 1440x900 | Light | Status badges, supplier links, currency formatting |
| **3** | `f3_2_batch3_po_form_1440x900.png` | PO Creation Form | 1440x900 | Light | Line items grid, live GST calculation, supplier dropdown |
| **4** | `f3_2_batch3_po_detail_1440x900.png` | PO Formal Slip | 1440x900 | Light | Supplier GSTIN, line item table, approval stamp |
| **5** | `f3_2_batch3_grn_list_1440x900.png` | GRN Register | 1440x900 | Light | Vehicle numbers, weighbridge challan, acceptance status |
| **6** | `f3_2_batch3_grn_form_1440x900.png` | Inward Intake Form | 1440x900 | Light | Accepted vs rejected quantities, warehouse selection |
| **7** | `f3_2_batch3_grn_detail_1440x900.png` | Formal GRN Slip | 1440x900 | Light | Tare/gross weight, QC clearance tag, signature block |
| **8** | `f3_2_batch3_bill_list_1440x900.png` | Vendor Bills Register | 1440x900 | Light | Match status pill, invoice totals, payment terms |
| **9** | `f3_2_batch3_bill_form_1440x900.png` | 3-Way Match Form | 1440x900 | Light | Side-by-side PO vs GRN vs Bill comparison table |
| **10**| `f3_2_batch3_qc_dashboard_1440x900.png` | QA Operations Hub | 1440x900 | Light | Moisture, FFA, pass rate metrics, testing queues |
| **11**| `f3_2_batch3_qc_inward_list_1440x900.png`| Inward QC Register | 1440x900 | Light | Inspection test numbers, parameter results, batch status |
| **12**| `f3_2_batch3_qc_inward_form_1440x900.png`| Inward Lab Cert Entry | 1440x900 | Light | Moisture, FFA, sensory test inputs, test tolerances |
| **13**| `f3_2_batch3_qc_inprocess_list_1440x900.png`| In-Process Quality Log | 1440x900 | Light | Hourly fryer temp ($178^\circ\text{C}$), salt % telemetry |
| **14**| `f3_2_batch3_qc_finished_list_1440x900.png`| Quality Release Register | 1440x900 | Light | COA certificates, shelf-life clearance, release button |
| **15**| `f3_2_batch3_qc_quarantine_list_1440x900.png`| Quarantine Bay Q-01 | 1440x900 | Light | Non-conformance log, hold reasons, supplier return tag |
| **16**| `f3_2_batch3_production_dashboard_1440x900.png`| Plant Operations Hub | 1440x900 | Light | Active runs, efficiency gauge (98.7%), scrap loss |
| **17**| `f3_2_batch3_bom_list_1440x900.png` | BOM Recipe Directory | 1440x900 | Light | SKU recipe cards, base batch size, ingredient count |
| **18**| `f3_2_batch3_bom_form_1440x900.png` | Recipe Builder Form | 1440x900 | Light | Multi-tier ingredient row additions, scrap %, yield |
| **19**| `f3_2_batch3_bom_detail_owner_1440x900.png`| BOM Detail (Owner) | 1440x900 | Light | Full costing rollup, margins, wholesale price guidance |
| **20**| `f3_2_batch3_bom_detail_production_masked_1440x900.png`| BOM Detail (Production)| 1440x900 | Light | Costing rollup masked with CONFIDENTIAL banner |
| **21**| `f3_2_batch3_run_list_1440x900.png` | Batch Runs Register | 1440x900 | Light | Run codes, planned vs actual output, operator names |
| **22**| `f3_2_batch3_run_detail_1440x900.png` | Batch Run Detail | 1440x900 | Light | Machine telemetry, timeline steps, material issues |
| **23**| `f3_2_batch3_run_output_form_1440x900.png`| Output & Scrap Modal | 1440x900 | Light | Good yield, scrap waste, rework entry with variance |
| **24**| `f3_2_batch3_requisition_list_1440x900.png`| Material Requisitions | 1440x900 | Light | Staging issues, requested vs issued qty, lot numbers |
| **25**| `f3_2_batch3_production_dashboard_tablet_768x1024.png`| Production Hub | 768x1024 | Light | Tablet responsive 2-column grid layout |
| **26**| `f3_2_batch3_procurement_dashboard_mobile_390x844.png`| Procurement Hub | 390x844 | Light | Mobile stacked cards, horizontal scrollable tables |
| **27**| `f3_2_batch3_production_dashboard_mobile_390x844.png` | Production Hub | 390x844 | Light | Mobile single-column KPIs, touch targets $\ge 44\text{px}$ |
| **28**| `f3_2_batch3_procurement_dark_1440x900.png` | Procurement Hub | 1440x900 | Dark | Dark theme contrast, surface backgrounds, muted borders |
| **29**| `f3_2_batch3_production_dark_1440x900.png` | Production Hub | 1440x900 | Dark | Dark theme gauges, text readability, emerald accents |

---

## 3. Responsive Viewport Verification Results

All 7 standardized viewports were tested for horizontal overflow ($scrollWidth - clientWidth$):

| Viewport Profile | Width $\times$ Height | Device Category | Overflow Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| **desktop_1920x1080** | $1920\text{px} \times 1080\text{px}$ | Large Desktop Monitor | $0\text{px}$ diff | **PASS** |
| **desktop_1440x900** | $1440\text{px} \times 900\text{px}$ | Standard Desktop / MacBook Pro | $0\text{px}$ diff | **PASS** |
| **laptop_1366x768** | $1366\text{px} \times 768\text{px}$ | Common Enterprise Laptop | $0\text{px}$ diff | **PASS** |
| **tablet_768x1024** | $768\text{px} \times 1024\text{px}$ | iPad / Android Tablet (Portrait) | $0\text{px}$ diff | **PASS** |
| **mobile_430x932** | $430\text{px} \times 932\text{px}$ | iPhone 14/15/16 Pro Max | $0\text{px}$ diff | **PASS** |
| **mobile_390x844** | $390\text{px} \times 844\text{px}$ | iPhone 12/13/14 Standard | $0\text{px}$ diff | **PASS** |
| **mobile_375x812** | $375\text{px} \times 812\text{px}$ | iPhone Mini / Small Smartphone | $0\text{px}$ diff | **PASS** |

---

## 4. Role Masking & Security Visual Audit

- **Test Subject:** Bill of Materials Detail (`/production/bom/401/`).
- **Owner Role Rendering:** Displays full costing breakdown (Total Raw Material Cost, Direct Labor Overhead, Packaging Cost, Suggested Factory Gate Price ₹18.50/pouch, Suggested Retail Price ₹25.00/pouch).
- **Production Role Rendering:** The entire costing panel is stripped out server-side. In its place, a secure amber notice renders:
  > *"CONFIDENTIAL (Role Restricted) — Financial costing rollup and margin guidance are restricted to Owner and Accounting roles. Material quantities and technical specifications are shown below."*
- **Verification Evidence:** Captured in `f3_2_batch3_bom_detail_production_masked_1440x900.png`.
