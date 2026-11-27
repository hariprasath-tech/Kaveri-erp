# Kaveri Foods Order-to-Audit ERP — F3 Complete ERP Sitemap & Navigation Matrix

**Specification Date:** November 22, 2026  
**Version:** 3.1 (Complete Frontend Architecture)  
**Total Modules:** 14 Standard Modules  
**Target Architecture:** Django 5.2 Server-Rendered + HTMX Partials + Alpine.js State + Tailwind Responsive Shell  

---

## 1. Top-Level Architectural Sitemap

```mermaid
graph TD
    Root["/ (Landing Redirect)"] --> Auth["/accounts/"]
    Root --> App["App Shell (/base_app/)"]
    
    Auth --> Login["/accounts/login/"]
    Auth --> Register["/accounts/register/"]
    Auth --> Forgot["/accounts/forgot-password/"]
    
    App --> M01["1. Dashboard (/dashboard/)"]
    App --> M02["2. Master Data (/masters/)"]
    App --> M03["3. Procurement (/procurement/)"]
    App --> M04["4. Inventory (/inventory/)"]
    App --> M05["5. Production (/production/)"]
    App --> M06["6. Quality Control (/qc/)"]
    App --> M07["7. Sales & Booking (/sales/)"]
    App --> M08["8. Dispatch (/dispatch/)"]
    App --> M09["9. Finance & Accounts (/finance/)"]
    App --> M10["10. GST & Compliance (/gst/)"]
    App --> M11["11. HR & Payroll (/hr/)"]
    App --> M12["12. Reports & Analytics (/reports/)"]
    App --> M13["13. User Management (/users/)"]
    App --> M14["14. System Settings (/settings/)"]
    App --> Imp["Import Center (/imports/)"]
```

---

## 2. Exhaustive Module-by-Module Route Matrix

### Module 1: Dashboard (`/dashboard/`)
| Route / URL Path | View Name | Template | Allowed Roles | Description |
| :--- | :--- | :--- | :--- | :--- |
| `/` | `home_redirect` | — | All | Redirects to role landing or login |
| `/accounts/landing/` | `role_landing` | Dynamic | All | Dispatches user to role-specific dashboard |
| `/dashboard/executive/` | `dashboard_executive` | `dashboard/executive.html` | `owner` | Live revenue, stock valuation, critical alerts, production yield |
| `/dashboard/salesman/` | `dashboard_salesman` | `dashboard/salesman.html` | `salesman`, `owner` | Today's order booking, target variance, beat customer list |
| `/dashboard/plant/` | `dashboard_plant` | `dashboard/plant.html` | `production`, `owner` | Active line status, batch progress, raw material readiness |
| `/dashboard/audit/` | `dashboard_audit` | `dashboard/audit.html` | `accountant`, `owner` | Reconciliation exceptions, ledger variances, pending invoices |

---

### Module 2: Master Data Management (`/masters/`) — *Existing / Verified*
| Route / URL Path | View Name | Template | Allowed Roles | Description |
| :--- | :--- | :--- | :--- | :--- |
| `/masters/` | `masters:dashboard` | `masters/dashboard.html` | `owner`, `admin_desk` | Master entity counters & status |
| `/masters/categories/` | `masters:category_list` | `masters/category_list.html` | `owner`, `admin_desk` | Product category catalog |
| `/masters/categories/new/` | `masters:category_create` | `masters/category_form.html` | `admin_desk` | Add product category |
| `/masters/categories/<id>/edit/` | `masters:category_edit` | `masters/category_form.html` | `admin_desk` | Edit category attributes |
| `/masters/uom/` | `masters:uom_list` | `masters/uom_list.html` | `owner`, `admin_desk` | Units of measurement register |
| `/masters/uom/new/` | `masters:uom_create` | `masters/uom_form.html` | `admin_desk` | Create base unit |
| `/masters/uom/conversions/new/` | `masters:uom_conversion_create` | `masters/conversion_form.html` | `admin_desk` | Multi-UOM conversion multipliers |
| `/masters/products/` | `masters:product_list` | `masters/product_list.html` | All (Valuation scoped) | Master SKU directory |
| `/masters/products/new/` | `masters:product_create` | `masters/product_form.html` | `admin_desk` | New SKU registration |
| `/masters/products/<id>/` | `masters:product_detail` | `masters/product_detail.html` | All (Valuation scoped) | Detailed product specification |
| `/masters/products/<id>/edit/` | `masters:product_edit` | `masters/product_form.html` | `admin_desk` | Modify product attributes |
| `/masters/customers/` | `masters:customer_list` | `masters/customer_list.html` | `owner`, `admin_desk`, `salesman` | Customer & retailer directory |
| `/masters/customers/new/` | `masters:customer_create` | `masters/customer_form.html` | `admin_desk`, `salesman` | Register new customer |
| `/masters/customers/<id>/` | `masters:customer_detail` | `masters/customer_detail.html` | `owner`, `admin_desk`, `salesman` | Customer credit & order history |
| `/masters/customers/<id>/edit/` | `masters:customer_edit` | `masters/customer_form.html` | `admin_desk` | Modify customer details |
| `/masters/suppliers/` | `masters:supplier_list` | `masters/supplier_list.html` | `owner`, `admin_desk`, `production` | Raw material vendor register |
| `/masters/suppliers/new/` | `masters:supplier_create` | `masters/supplier_form.html` | `admin_desk` | Onboard supplier |
| `/masters/suppliers/<id>/` | `masters:supplier_detail` | `masters/supplier_detail.html` | `owner`, `admin_desk` (Bank masked) | Supplier details & GST status |
| `/masters/suppliers/<id>/edit/` | `masters:supplier_edit` | `masters/supplier_form.html` | `admin_desk` | Modify vendor profile |
| `/masters/pricing/` | `masters:pricing_list` | `masters/pricing_list.html` | `owner`, `admin_desk` | Tiered price books |
| `/masters/pricing/new/` | `masters:pricing_create` | `masters/pricing_form.html` | `admin_desk` | Add customer tier pricing |
| `/masters/gst/` | `masters:gst_list` | `masters/gst_list.html` | `owner`, `accountant`, `admin_desk` | HSN / SAC rate master |
| `/masters/gst/new/` | `masters:gst_create` | `masters/gst_form.html` | `admin_desk`, `accountant` | Configure GST rate |
| `/masters/audit/` | `masters:audit_list` | `masters/audit_list.html` | `owner`, `accountant` | Master data modification log |

---

### Module 3: Procurement & Vendor Management (`/procurement/`) — *New*
| Route / URL Path | View Name | Template | Allowed Roles | Description |
| :--- | :--- | :--- | :--- | :--- |
| `/procurement/` | `procurement_dashboard` | `procurement/dashboard.html` | `owner`, `admin_desk`, `production` | Inward PO pipeline, pending receipts |
| `/procurement/orders/` | `purchase_order_list` | `procurement/po_list.html` | `owner`, `admin_desk`, `production` | Searchable Purchase Orders list |
| `/procurement/orders/new/` | `purchase_order_create` | `procurement/po_form.html` | `admin_desk`, `production` | Multi-line PO drafting |
| `/procurement/orders/<id>/` | `purchase_order_detail` | `procurement/po_detail.html` | `owner`, `admin_desk`, `production` | PO status, line items, and audit |
| `/procurement/orders/<id>/edit/` | `purchase_order_edit` | `procurement/po_form.html` | `admin_desk` | Edit draft Purchase Order |
| `/procurement/orders/<id>/approve/` | `purchase_order_approve` | `procurement/po_approve.html` | `owner`, `admin_desk` | PO authorization dialog |
| `/procurement/receipts/` | `goods_receipt_list` | `procurement/grn_list.html` | `owner`, `production`, `admin_desk` | Inward Goods Receipt Notes |
| `/procurement/receipts/new/` | `goods_receipt_create` | `procurement/grn_form.html` | `production` | Record physical vendor delivery |
| `/procurement/receipts/<id>/` | `goods_receipt_detail` | `procurement/grn_detail.html` | `owner`, `production`, `accountant` | GRN inspection status & batch tags |
| `/procurement/bills/` | `purchase_invoice_list` | `procurement/bill_list.html` | `owner`, `accountant` | Vendor commercial bills |
| `/procurement/bills/new/` | `purchase_invoice_create` | `procurement/bill_form.html` | `accountant` | 3-way match (PO + GRN + Bill) |

---

### Module 4: Inventory Management (`/inventory/`) — *Existing / Verified*
| Route / URL Path | View Name | Template | Allowed Roles | Description |
| :--- | :--- | :--- | :--- | :--- |
| `/inventory/` | `inventory:dashboard` | `inventory/dashboard.html` | All (Valuation scoped) | Stock valuation, SKU counts, alerts |
| `/inventory/overview/` | `inventory:stock_overview` | `inventory/stock_overview.html` | All (Valuation scoped) | Multi-warehouse balance matrix |
| `/inventory/ledger/` | `inventory:stock_ledger_list` | `inventory/ledger_list.html` | `owner`, `accountant` | Append-only immutable stock ledger |
| `/inventory/warehouses/` | `inventory:warehouse_list` | `inventory/warehouse_list.html` | All | Warehouse facilities list |
| `/inventory/warehouses/new/` | `inventory:warehouse_create` | `inventory/warehouse_form.html` | `admin_desk` | Create warehouse |
| `/inventory/locations/` | `inventory:location_list` | `inventory/location_list.html` | All | Aisle/bin locations list |
| `/inventory/locations/new/` | `inventory:location_create` | `inventory/location_form.html` | `admin_desk` | Add storage bin |
| `/inventory/opening-stock/` | `inventory:opening_stock_list` | `inventory/opening_stock_list.html` | `owner`, `accountant`, `admin_desk` | Initial inventory entries |
| `/inventory/opening-stock/new/` | `inventory:opening_stock_create` | `inventory/opening_stock_form.html` | `admin_desk` | Post opening stock |
| `/inventory/movements/` | `inventory:movement_list` | `inventory/movement_list.html` | All (Valuation scoped) | Movement transaction journal |
| `/inventory/movements/new/<type>/` | `inventory:movement_create` | `inventory/movement_form.html` | `production`, `admin_desk` | Dispatch receipt/issue/transfer |
| `/inventory/adjustments/` | `inventory:adjustment_list` | `inventory/adjustment_list.html` | `owner`, `accountant` | Physical count reconciliation log |
| `/inventory/adjustments/new/` | `inventory:adjustment_create` | `inventory/adjustment_form.html` | `accountant`, `admin_desk` | Stock adjustment with reason |
| `/inventory/batches/` | `inventory:batch_list` | `inventory/batch_list.html` | `owner`, `production` | FIFO lot tracking & expiry dates |
| `/inventory/alerts/` | `inventory:alert_list` | `inventory/alert_list.html` | All | Low stock, reorder, and expiry |

---

### Module 5: Production & Manufacturing (`/production/`) — *New*
| Route / URL Path | View Name | Template | Allowed Roles | Description |
| :--- | :--- | :--- | :--- | :--- |
| `/production/` | `production_dashboard` | `production/dashboard.html` | `owner`, `production` | Plant status, daily output, OEE |
| `/production/bom/` | `bom_list` | `production/bom_list.html` | `owner`, `production`, `accountant` | Standard Bill of Materials register |
| `/production/bom/new/` | `bom_create` | `production/bom_form.html` | `production` | Create recipe with scrap allowances |
| `/production/bom/<id>/` | `bom_detail` | `production/bom_detail.html` | All (Cost scoped) | BOM ingredient list & costing |
| `/production/runs/` | `production_run_list` | `production/run_list.html` | `owner`, `production` | Manufacturing batches list |
| `/production/runs/new/` | `production_run_create` | `production/run_form.html` | `production` | Schedule batch run against BOM |
| `/production/runs/<id>/` | `production_run_detail` | `production/run_detail.html` | `owner`, `production` | Real-time batch progress & metrics |
| `/production/runs/<id>/output/` | `production_run_output` | `production/output_form.html` | `production` | Post finished goods yield & scrap |
| `/production/requisitions/` | `material_requisition_list`| `production/requisition_list.html`| `production` | Floor raw material requisitions |

---

### Module 6: Quality Control & Lab Testing (`/qc/`) — *New*
| Route / URL Path | View Name | Template | Allowed Roles | Description |
| :--- | :--- | :--- | :--- | :--- |
| `/qc/` | `qc_dashboard` | `qc/dashboard.html` | `owner`, `production` | Quality metrics, defect rates, quarantine |
| `/qc/inward/` | `qc_inward_list` | `qc/inward_list.html` | `production`, `admin_desk` | Inward vendor material testing |
| `/qc/inward/<id>/test/` | `qc_inward_test` | `qc/inward_form.html` | `production` | Moisture, oil purity, and visual check |
| `/qc/inprocess/` | `qc_inprocess_list` | `qc/inprocess_list.html` | `production` | Frying line temperature & salt test |
| `/qc/finished/` | `qc_finished_list` | `qc/finished_list.html` | `production`, `owner` | Finished goods release certificates |
| `/qc/quarantine/` | `qc_quarantine_list` | `qc/quarantine_list.html` | `owner`, `production` | Rejected/quarantined lot register |

---

### Module 7: Sales Order Management (`/sales/`) — *New*
| Route / URL Path | View Name | Template | Allowed Roles | Description |
| :--- | :--- | :--- | :--- | :--- |
| `/sales/` | `sales_dashboard` | `sales/dashboard.html` | `owner`, `admin_desk`, `salesman` | Sales funnel, booking targets |
| `/sales/orders/` | `sales_order_list` | `sales/order_list.html` | `owner`, `admin_desk`, `salesman` | Customer sales orders |
| `/sales/orders/new/` | `sales_order_create` | `sales/order_form.html` | `salesman`, `admin_desk` | Multi-SKU order booking form |
| `/sales/orders/<id>/` | `sales_order_detail` | `sales/order_detail.html` | `owner`, `admin_desk`, `salesman` | Order detail, approval & stock status |
| `/sales/orders/<id>/approve/`| `sales_order_approve` | `sales/order_approve.html` | `owner`, `admin_desk` | Order confirmation & credit check |
| `/sales/catalog/` | `sales_catalog` | `sales/catalog.html` | `salesman`, `admin_desk` | Visual mobile order booking sheet |
| `/sales/commissions/` | `sales_commissions` | `sales/commissions.html` | `salesman`, `owner` | Sales rep monthly performance |

---

### Module 8: Dispatch, Logistics & Invoicing (`/dispatch/`) — *New*
| Route / URL Path | View Name | Template | Allowed Roles | Description |
| :--- | :--- | :--- | :--- | :--- |
| `/dispatch/` | `dispatch_dashboard` | `dispatch/dashboard.html` | `owner`, `admin_desk` | Ready to ship, loading queue |
| `/dispatch/staging/` | `dispatch_staging_list` | `dispatch/staging_list.html` | `admin_desk`, `production` | Staged packages & carton scanning |
| `/dispatch/challans/` | `delivery_challan_list` | `dispatch/challan_list.html` | `owner`, `admin_desk` | Delivery Challans register |
| `/dispatch/challans/new/` | `delivery_challan_create` | `dispatch/challan_form.html` | `admin_desk` | Generate DC against approved SO |
| `/dispatch/challans/<id>/` | `delivery_challan_detail` | `dispatch/challan_detail.html` | All | Challan slip & vehicle transport details |
| `/dispatch/invoices/` | `tax_invoice_list` | `dispatch/invoice_list.html` | `owner`, `accountant`, `admin_desk` | GST Tax Invoices |
| `/dispatch/invoices/<id>/` | `tax_invoice_detail` | `dispatch/invoice_detail.html` | `owner`, `accountant`, `admin_desk` | Printable GST Tax Invoice (WeasyPrint) |
| `/dispatch/transporters/` | `transporter_list` | `dispatch/transporter_list.html` | `admin_desk` | Transport agency directory & vehicles |

---

### Module 9: Finance, General Ledger & Audit (`/finance/`) — *New*
| Route / URL Path | View Name | Template | Allowed Roles | Description |
| :--- | :--- | :--- | :--- | :--- |
| `/finance/` | `finance_dashboard` | `finance/dashboard.html` | `owner`, `accountant` | Cash flow, receivables, payables |
| `/finance/coa/` | `chart_of_accounts` | `finance/coa.html` | `owner`, `accountant` | Account hierarchy & sub-ledgers |
| `/finance/daybook/` | `general_ledger_daybook`| `finance/daybook.html` | `owner`, `accountant` | Daily journal debits and credits |
| `/finance/receivables/` | `accounts_receivable` | `finance/receivables.html` | `owner`, `accountant` | Customer balance ageing (30-60-90) |
| `/finance/payables/` | `accounts_payable` | `finance/payables.html` | `owner`, `accountant` | Supplier payment obligations |
| `/finance/payments/` | `payment_entry_list` | `finance/payment_list.html` | `owner`, `accountant` | Collections & vendor disbursements |
| `/finance/payments/new/` | `payment_entry_create` | `finance/payment_form.html` | `accountant` | Post receipt/payment voucher |
| `/finance/reconcile/` | `bank_reconciliation` | `finance/reconcile.html` | `accountant` | Bank statement vs ERP ledger match |

---

### Module 10: GST & Statutory Compliance (`/gst/`) — *New*
| Route / URL Path | View Name | Template | Allowed Roles | Description |
| :--- | :--- | :--- | :--- | :--- |
| `/gst/` | `gst_dashboard` | `gst/dashboard.html` | `owner`, `accountant` | Monthly tax liability & input credit |
| `/gst/gstr1/` | `gstr1_report` | `gst/gstr1.html` | `owner`, `accountant` | B2B, B2C, HSN invoice summary |
| `/gst/gstr3b/` | `gstr3b_worksheet` | `gst/gstr3b.html` | `owner`, `accountant` | Net tax payable calculation |
| `/gst/eway/` | `eway_bill_list` | `gst/eway_list.html` | `admin_desk`, `accountant` | E-Way Bill numbers & validity |
| `/gst/einvoice/` | `einvoice_register` | `gst/einvoice_list.html` | `accountant` | IRN & QR code status tracker |

---

### Module 11: HR, Labor & Attendance (`/hr/`) — *New*
| Route / URL Path | View Name | Template | Allowed Roles | Description |
| :--- | :--- | :--- | :--- | :--- |
| `/hr/` | `hr_dashboard` | `hr/dashboard.html` | `owner`, `admin_desk` | Worker headcount, shift attendance |
| `/hr/employees/` | `employee_list` | `hr/employee_list.html` | `owner`, `admin_desk` | Factory employee & operator roster |
| `/hr/employees/new/` | `employee_create` | `hr/employee_form.html` | `admin_desk` | Employee registration form |
| `/hr/attendance/` | `attendance_register` | `hr/attendance.html` | `admin_desk`, `production` | Shift-wise morning roll call |
| `/hr/payroll/` | `payroll_list` | `hr/payroll_list.html` | `owner`, `accountant` | Monthly salary & daily wage sheet |

---

### Module 12: Reports, BI & Analytics (`/reports/`) — *New*
| Route / URL Path | View Name | Template | Allowed Roles | Description |
| :--- | :--- | :--- | :--- | :--- |
| `/reports/` | `reports_hub` | `reports/hub.html` | `owner`, `accountant` | Centralized reporting directory |
| `/reports/sales-by-sku/`| `report_sales_by_sku` | `reports/sales_by_sku.html` | `owner`, `admin_desk` | Volume & revenue per product |
| `/reports/stock-ageing/` | `report_stock_ageing` | `reports/stock_ageing.html` | `owner`, `production` | FIFO aging lots (>60 days warning) |
| `/reports/production-yield/`| `report_production_yield`| `reports/yield_variance.html` | `owner`, `production` | Standard vs actual recipe variance |
| `/reports/financials/` | `report_profit_loss` | `reports/financial_summary.html`| `owner`, `accountant` | Gross margin & operational summary |

---

### Module 13: User & Access Management (`/users/`) — *New*
| Route / URL Path | View Name | Template | Allowed Roles | Description |
| :--- | :--- | :--- | :--- | :--- |
| `/users/` | `user_list` | `users/user_list.html` | `owner`, `admin_desk` | Operator accounts & role assignments |
| `/users/new/` | `user_create` | `users/user_form.html` | `owner`, `admin_desk` | User onboarding with role group |
| `/users/<id>/edit/` | `user_edit` | `users/user_form.html` | `owner` | Role modification & status toggle |
| `/users/sessions/` | `user_sessions` | `users/sessions.html` | `owner` | Active sessions & IP address monitor |
| `/users/roles/` | `role_permission_matrix` | `users/roles.html` | `owner` | Group permissions visualization |

---

### Module 14: System Settings & Utilities (`/settings/`) — *New*
| Route / URL Path | View Name | Template | Allowed Roles | Description |
| :--- | :--- | :--- | :--- | :--- |
| `/settings/` | `settings_general` | `settings/general.html` | `owner` | Company branding, GSTIN, PAN |
| `/settings/printers/` | `settings_printers` | `settings/printers.html` | `admin_desk`, `production` | Thermal printer & sticker dimensions |
| `/settings/notifications/`| `settings_notifications` | `settings/notifications.html` | `owner` | Low stock, PO alert rules |
| `/settings/backup/` | `settings_backup` | `settings/backup.html` | `owner` | PostgreSQL snapshot download trigger |
| `/settings/health/` | `settings_telemetry` | `settings/health.html` | `owner` | Database latency, Redis ping, Daphne stats |

---

## 3. Universal Data Import Center (`/imports/`) — *Existing / Verified*
| Route / URL Path | View Name | Template | Allowed Roles | Description |
| :--- | :--- | :--- | :--- | :--- |
| `/imports/` | `imports:dashboard` | `imports/dashboard.html` | All authorized | Universal import history & metrics |
| `/imports/upload/` | `imports:upload` | `imports/upload.html` | `admin_desk`, `owner` | File drag-and-drop & category selector |
| `/imports/<uuid>/mapping/` | `imports:mapping` | `imports/mapping.html` | `admin_desk`, `owner` | Column mapping verification |
| `/imports/<uuid>/preview/` | `imports:preview` | `imports/preview.html` | `admin_desk`, `owner` | Row preview & duplicate policy selector |
| `/imports/<uuid>/report/` | `imports:report` | `imports/report.html` | All | Final execution summary & audit log |
