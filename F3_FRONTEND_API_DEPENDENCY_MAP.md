# Kaveri Foods Order-to-Audit ERP — F3 Frontend API Dependency Map

**Specification Date:** November 22, 2026  
**Version:** 3.1 (Complete Backend Dependency Specification)  
**Standard:** REST API v1 (`/api/v1/`) + Django Template Context (`views.py`)  

---

## 1. Dependency Mapping Matrix Across All 14 Modules

| Module # | Module Name | Frontend Page / Route | Backend API Endpoint | HTTP Method | Backend Status | Fallback Preview Fixture |
| :---: | :--- | :--- | :--- | :---: | :---: | :--- |
| **1** | **Dashboard** | `/dashboard/executive/` | `/api/v1/dashboard/metrics/` | `GET` | **Existing** | Live PostgreSQL Metrics Query |
| | | `/dashboard/salesman/` | `/api/v1/dashboard/salesman/` | `GET` | Missing | `fixtures.get_salesman_dashboard_preview()` |
| | | `/dashboard/plant/` | `/api/v1/dashboard/plant/` | `GET` | Missing | `fixtures.get_plant_dashboard_preview()` |
| **2** | **Master Data** | `/masters/products/` | `/api/v1/masters/products/` | `GET/POST` | **Existing** | Live QuerySet (`Product.objects.all()`) |
| | | `/masters/customers/` | `/api/v1/masters/customers/` | `GET/POST` | **Existing** | Live QuerySet (`Customer.objects.all()`) |
| | | `/masters/suppliers/` | `/api/v1/masters/suppliers/` | `GET/POST` | **Existing** | Live QuerySet (`Supplier.objects.all()`) |
| | | `/masters/pricing/` | `/api/v1/masters/prices/` | `GET/POST` | **Existing** | Live QuerySet (`ProductPrice.objects.all()`) |
| | | `/masters/gst/` | `/api/v1/masters/gst/` | `GET/POST` | **Existing** | Live QuerySet (`GSTTaxConfiguration.objects.all()`) |
| **3** | **Procurement** | `/procurement/orders/` | `/api/v1/procurement/orders/` | `GET/POST` | Missing (Phase B3) | `fixtures.get_purchase_orders_preview()` |
| | | `/procurement/receipts/` | `/api/v1/procurement/receipts/`| `GET/POST` | Missing (Phase B3) | `fixtures.get_goods_receipts_preview()` |
| | | `/procurement/bills/` | `/api/v1/procurement/bills/` | `GET/POST` | Missing (Phase B3) | `fixtures.get_purchase_bills_preview()` |
| **4** | **Inventory** | `/inventory/overview/` | `/api/v1/inventory/balances/` | `GET` | **Existing** | Live QuerySet (`StockBalance.objects.all()`) |
| | | `/inventory/ledger/` | `/api/v1/inventory/ledger/` | `GET` | **Existing** | Live QuerySet (`StockLedger.objects.all()`) |
| | | `/inventory/movements/` | `/api/v1/inventory/movements/` | `GET/POST` | **Existing** | Live QuerySet (`StockMovement.objects.all()`) |
| | | `/inventory/adjustments/`| `/api/v1/inventory/adjustments/`| `GET/POST`| **Existing** | Live QuerySet (`StockMovement.objects.filter(type='ADJUSTMENT')`) |
| | | `/inventory/alerts/` | `/api/v1/inventory/alerts/` | `GET/POST` | **Existing** | Live QuerySet (`StockAlert.objects.all()`) |
| **5** | **Production** | `/production/bom/` | `/api/v1/production/bom/` | `GET/POST` | Missing (Phase B5) | `fixtures.get_bom_recipes_preview()` |
| | | `/production/runs/` | `/api/v1/production/runs/` | `GET/POST` | Missing (Phase B5) | `fixtures.get_production_runs_preview()` |
| | | `/production/requisitions/`| `/api/v1/production/requisitions/`| `GET/POST`| Missing (Phase B5) | `fixtures.get_requisitions_preview()` |
| **6** | **Quality Control** | `/qc/inward/` | `/api/v1/qc/inward/` | `GET/POST` | Missing (Phase B3/B5)| `fixtures.get_qc_inward_preview()` |
| | | `/qc/finished/` | `/api/v1/qc/finished/` | `GET/POST` | Missing (Phase B5) | `fixtures.get_qc_finished_preview()` |
| **7** | **Sales & Booking** | `/sales/orders/` | `/api/v1/sales/orders/` | `GET/POST` | Missing (Phase B4) | `fixtures.get_sales_orders_preview()` |
| | | `/sales/catalog/` | `/api/v1/sales/catalog/` | `GET` | Missing (Phase B4) | `fixtures.get_sales_catalog_preview()` |
| | | `/sales/commissions/` | `/api/v1/sales/commissions/` | `GET` | Missing (Phase B4) | `fixtures.get_commissions_preview()` |
| **8** | **Dispatch & Logistics**| `/dispatch/challans/`| `/api/v1/dispatch/challans/` | `GET/POST` | Missing (Phase B6) | `fixtures.get_delivery_challans_preview()` |
| | | `/dispatch/invoices/` | `/api/v1/dispatch/invoices/` | `GET/POST` | Missing (Phase B6) | `fixtures.get_tax_invoices_preview()` |
| **9** | **Finance & Accounts**| `/finance/coa/` | `/api/v1/finance/coa/` | `GET` | Missing (Phase B7) | `fixtures.get_chart_of_accounts_preview()` |
| | | `/finance/receivables/` | `/api/v1/finance/receivables/`| `GET` | Missing (Phase B7) | `fixtures.get_ar_ageing_preview()` |
| | | `/finance/payables/` | `/api/v1/finance/payables/` | `GET` | Missing (Phase B7) | `fixtures.get_ap_ageing_preview()` |
| **10** | **GST & Compliance** | `/gst/gstr1/` | `/api/v1/gst/gstr1/` | `GET` | Missing (Phase B6) | `fixtures.get_gstr1_summary_preview()` |
| | | `/gst/eway/` | `/api/v1/gst/eway/` | `GET/POST` | Missing (Phase B6) | `fixtures.get_eway_bills_preview()` |
| **11** | **HR & Payroll** | `/hr/employees/` | `/api/v1/hr/employees/` | `GET/POST` | Missing (Phase B8) | `fixtures.get_employees_preview()` |
| | | `/hr/attendance/` | `/api/v1/hr/attendance/` | `GET/POST` | Missing (Phase B8) | `fixtures.get_attendance_preview()` |
| **12** | **Reports & Analytics**| `/reports/` | `/api/v1/reports/summary/` | `GET` | Missing (Phase B7) | `fixtures.get_reports_hub_preview()` |
| **13** | **User Management** | `/users/` | `/api/v1/users/` | `GET/POST` | Partial (CLI only) | `fixtures.get_user_directory_preview()` |
| | | `/users/sessions/` | `/api/v1/users/sessions/` | `GET/DELETE`| Partial (Session table)| Live QuerySet (`Session.objects.all()`) |
| **14** | **System Settings** | `/settings/` | `/api/v1/settings/general/` | `GET/POST` | Missing (Phase B10)| `fixtures.get_settings_preview()` |

---

## 2. Mock Preview Fixtures Specification (`apps.core.fixtures`)

To guarantee that templates render accurately without requiring database migrations or fake database records:

### 2.1 Design of `apps/core/fixtures.py`
The module will provide deterministic Python dictionaries and typed dataclasses:
```python
# apps/core/fixtures.py
from decimal import Decimal

def get_purchase_orders_preview():
    return [
        {
            "id": 101,
            "po_number": "PO-2026-0811",
            "supplier_name": "Sri Murugan Flours & Grains",
            "order_date": "2026-11-22",
            "due_date": "2026-11-26",
            "total_amount": "64,000.00",
            "status": "APPROVED",
            "destination_warehouse": "WH-QA-FACILITY",
            "items": [
                {"product_code": "RM-RICE-01", "name": "Premium Rice Flour 50kg", "quantity": "2000.0000", "unit_cost": "32.0000"}
            ]
        },
        {
            "id": 102,
            "po_number": "PO-2026-0812",
            "supplier_name": "Kaveri Packaging Solutions",
            "order_date": "2026-11-22",
            "due_date": "2026-11-28",
            "total_amount": "25,000.00",
            "status": "DRAFT",
            "destination_warehouse": "WH-QA-FACILITY",
            "items": [
                {"product_code": "PKG-POUCH-01", "name": "Printed Standup Pouch 200g", "quantity": "10000.0000", "unit_cost": "2.5000"}
            ]
        }
    ]
```

### 2.2 Template Integration Pattern
Views render using a conditional fallback pattern:
```python
# Example View: apps/procurement/views.py
def purchase_order_list(request):
    # In Phase F3 (Frontend Build), if database table does not exist, serve preview fixture
    orders = get_purchase_orders_preview()
    return render(request, "procurement/po_list.html", {"orders": orders, "is_preview": True})
```
- When backend phases (e.g. Phase B3) create the actual `PurchaseOrder` models, the view switches to `PurchaseOrder.objects.all()` seamlessly.
