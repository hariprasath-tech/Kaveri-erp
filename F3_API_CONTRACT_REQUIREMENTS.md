# Kaveri Foods Order-to-Audit ERP — F3 API Contract Requirements & Schema Specification

**Specification Date:** November 22, 2026  
**Version:** 3.1 (Frontend Integration Specification)  
**Standard:** RESTful JSON over HTTPS + HTMX Partial Responses  
**Data Integrity Rule:** Strictly Zero Floats (All financial rates and physical quantities formatted as strings/fixed Decimals)  

---

## 1. Global API Architectural Standards

### 1.1 Pagination Envelope
All list endpoints adhere to Django Rest Framework standard paginated envelope:
```json
{
  "count": 128,
  "next": "http://localhost:8000/api/v1/procurement/orders/?page=3",
  "previous": "http://localhost:8000/api/v1/procurement/orders/?page=1",
  "page_size": 25,
  "total_pages": 6,
  "results": []
}
```

### 1.2 Error Envelope
Validation and operational rejections return standardized error objects:
```json
{
  "error": {
    "code": "VALIDATION_FAILED",
    "message": "The submitted material request cannot be approved due to stock constraints.",
    "field_errors": {
      "quantity": ["Quantity exceeds available warehouse stock (Available: 400.0000, Requested: 500.0000)."]
    },
    "timestamp": "2026-11-22T15:30:00Z"
  }
}
```

### 1.3 Precision & Formatting Rules
- **Quantities:** Decimal strings with exactly 4 decimal places (e.g. `"450.0000"`, `"12.5000"`).
- **Currencies & Rates:** Decimal strings with 2 to 4 decimal places (e.g. `"55.00"`, `"45.2500"`).
- **Date & Timestamps:** ISO 8601 formatted strings (e.g. `"2026-11-22"`, `"2026-11-22T15:00:00Z"`).
- **Codes & References:** Upper-case alphanumeric strings with hyphen separators (e.g. `"PO-2026-0811"`, `"FG-MUR-200G"`).

---

## 2. Module API Contracts

### 2.1 Module 1: Dashboard APIs
- **Endpoint:** `GET /api/v1/dashboard/metrics/`
- **Permissions:** Scoped by caller role (`owner`, `admin_desk`, `salesman`, `production`, `accountant`).
- **Response Schema:**
```json
{
  "role": "owner",
  "kpis": {
    "active_skus": 24,
    "total_stock_units": "14250.0000",
    "total_valuation": "645200.00",
    "critical_alerts": 2,
    "today_sales_inr": "184500.00",
    "pending_dispatch_orders": 8,
    "active_production_runs": 3
  },
  "category_breakdown": [
    {"category": "SAV-MUR", "name": "Traditional Murukku", "quantity": "8200.0000", "valuation": "369000.00"},
    {"category": "RAW-MAT", "name": "Raw Materials", "quantity": "4500.0000", "valuation": "144000.00"},
    {"category": "PACK-MAT", "name": "Packaging Materials", "quantity": "1550.0000", "valuation": "132200.00"}
  ],
  "recent_activity": [
    {"type": "RECEIPT", "ref": "REC-2026-075A4F", "summary": "Received 100 units RM-RICE-01", "timestamp": "2026-11-22T15:05:04Z"}
  ]
}
```

---

### 2.2 Module 3: Procurement APIs
- **List/Filter POs:** `GET /api/v1/procurement/orders/?status=APPROVED&vendor=VEND-01`
- **Create PO:** `POST /api/v1/procurement/orders/`
```json
{
  "supplier_id": 4,
  "order_date": "2026-11-22",
  "delivery_due_date": "2026-11-26",
  "destination_warehouse_id": 1,
  "terms": "Net 30 Days",
  "notes": "Urgent procurement for batch run #104",
  "items": [
    {
      "product_id": 2,
      "quantity": "1000.0000",
      "unit_cost": "32.0000",
      "tax_rate_percent": "5.00"
    }
  ]
}
```
- **Response:** `201 Created` returning generated `po_number: "PO-2026-XXXXXX"`.
- **Goods Receipt (GRN):** `POST /api/v1/procurement/receipts/`
```json
{
  "po_id": 12,
  "supplier_delivery_challan": "DC-SRI-992",
  "received_at": "2026-11-22T10:30:00Z",
  "items": [
    {
      "po_item_id": 24,
      "received_quantity": "1000.0000",
      "rejected_quantity": "0.0000",
      "batch_number": "VLOT-8812",
      "manufacturing_date": "2026-11-20",
      "expiry_date": "2027-05-20"
    }
  ]
}
```

---

### 2.3 Module 5: Production & BOM APIs
- **List Recipes / BOM:** `GET /api/v1/production/bom/`
- **Create Recipe / BOM:** `POST /api/v1/production/bom/`
```json
{
  "output_product_id": 1,
  "batch_size": "200.0000",
  "uom": "PKT",
  "labor_cost_standard": "400.00",
  "overhead_cost_standard": "250.00",
  "ingredients": [
    {"product_id": 2, "quantity": "35.0000", "scrap_allowance_percent": "2.00"},
    {"product_id": 3, "quantity": "200.0000", "scrap_allowance_percent": "1.00"}
  ]
}
```
- **Record Batch Output:** `POST /api/v1/production/runs/<id>/record-output/`
```json
{
  "actual_output_quantity": "196.0000",
  "scrap_quantity": "4.0000",
  "batch_number": "B-2026-1122-01",
  "manufacturing_date": "2026-11-22",
  "expiry_date": "2027-02-22",
  "destination_warehouse_id": 1,
  "downtime_minutes": 15,
  "downtime_reason": "Sealing temperature adjustment"
}
```

---

### 2.4 Module 6: Quality Control (QC) APIs
- **Submit Inward Test:** `POST /api/v1/qc/inward/<id>/submit/`
```json
{
  "grn_item_id": 14,
  "tested_by": "qa_inspector",
  "parameters": [
    {"parameter": "Moisture %", "standard": "<= 12.0", "observed": "10.4", "status": "PASS"},
    {"parameter": "Foreign Matter", "standard": "Nil", "observed": "Nil", "status": "PASS"},
    {"parameter": "Aroma / Rancidity", "standard": "Fresh", "observed": "Fresh", "status": "PASS"}
  ],
  "decision": "APPROVED",
  "quarantine_qty": "0.0000",
  "remarks": "Sample passed physical and organoleptic testing."
}
```

---

### 2.5 Module 7: Sales Order Booking APIs
- **Create Sales Order:** `POST /api/v1/sales/orders/`
```json
{
  "customer_id": 1,
  "order_date": "2026-11-22",
  "expected_delivery_date": "2026-11-24",
  "salesman_id": 1,
  "order_type": "standard",
  "shipping_address": "42 West Car Street, Madurai",
  "items": [
    {
      "product_id": 1,
      "quantity": "500.0000",
      "unit_price": "40.00",
      "discount_percent": "2.50",
      "gst_rate_percent": "12.00"
    }
  ]
}
```

---

### 2.6 Module 8: Dispatch & Invoicing APIs
- **Generate Delivery Challan:** `POST /api/v1/dispatch/challans/`
```json
{
  "sales_order_id": 15,
  "source_warehouse_id": 1,
  "transporter_name": "VRL Logistics",
  "vehicle_number": "TN-45-AQ-8812",
  "driver_phone": "9842012345",
  "lr_number": "LR-99201",
  "items": [
    {
      "order_item_id": 30,
      "dispatched_quantity": "500.0000",
      "batch_id": 1
    }
  ]
}
```
- **Post Tax Invoice:** `POST /api/v1/dispatch/invoices/generate/`
```json
{
  "challan_id": 8,
  "invoice_date": "2026-11-22",
  "e_way_bill_number": "331099281200",
  "payment_terms": "Net 15 Days"
}
```

---

### 2.7 Module 9: Finance & General Ledger APIs
- **Post Journal Voucher:** `POST /api/v1/finance/journal/`
```json
{
  "voucher_date": "2026-11-22",
  "reference": "BANK-TRF-081",
  "narration": "Customer collection received against INV-2026-004",
  "entries": [
    {"account_code": "BANK-HDFC", "debit": "20000.00", "credit": "0.00"},
    {"account_code": "AR-CUST-001", "debit": "0.00", "credit": "20000.00"}
  ]
}
```

---

### 2.8 Module 10: GST Statutory Compliance APIs
- **GSTR-1 Summary Data:** `GET /api/v1/gst/gstr1/?period=2026-11`
- **Output:** Grouped totals for B2B Invoices, B2CL Invoices, B2CS Retail, Credit/Debit Notes, and HSN Summary table.

---

### 2.9 Module 11: HR & Labor APIs
- **Post Shift Attendance:** `POST /api/v1/hr/attendance/`
```json
{
  "date": "2026-11-22",
  "shift": "MORNING_06_14",
  "records": [
    {"employee_id": 101, "status": "PRESENT", "overtime_hours": "1.5"},
    {"employee_id": 102, "status": "PRESENT", "overtime_hours": "0.0"},
    {"employee_id": 103, "status": "ABSENT", "overtime_hours": "0.0"}
  ]
}
```

---

### 2.10 Module 13: User & Session Management APIs
- **List Active Sessions:** `GET /api/v1/users/sessions/`
- **Revoke Session:** `POST /api/v1/users/sessions/<session_key>/revoke/`
- **Modify User Groups:** `PATCH /api/v1/users/<id>/roles/` `{"groups": ["production", "admin_desk"]}`

---

## 3. Frontend Preview Fixtures Architecture

To allow frontend pages to render realistically during F3.1 and F3.2 **without altering PostgreSQL models or inserting dummy rows into live database tables**, a dedicated fixture provider `apps.core.fixtures` will be established:

```python
# apps/core/fixtures.py (Frontend Mock Provider)
def get_procurement_preview_context():
    """Returns realistic mock context for PO list and creation previews."""
    return {
        "orders": [
            {
                "id": 101,
                "po_number": "PO-2026-0811",
                "vendor_name": "Sri Murugan Flours & Grains",
                "vendor_gstin": "33AABCS1234F1Z8",
                "order_date": "2026-11-22",
                "status": "APPROVED",
                "items_count": 2,
                "total_amount": "64,000.00",
                "destination_warehouse": "WH-QA-FACILITY",
            },
            # ...
        ]
    }
```
- **Strict Isolation:** Preview context is loaded **only** when `is_preview=True` or when rendering frontend-only demo routes.
- **Production Safety:** Live routes switch automatically to ORM QuerySets once backend modules are applied in Phases B3 through B10.
