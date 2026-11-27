"""
Kaveri Foods Order-to-Audit ERP — Core Preview Fixture Engine.
Provides deterministic, isolated preview datasets for frontend development
and modules whose backend functionality is scheduled for subsequent phases.

STRICT OPERATIONAL RULES:
1. Preview datasets are in-memory Python structures only.
2. NEVER insert, update, or delete records in PostgreSQL.
3. NEVER replace live API or database data where a working backend already exists.
4. All preview records are explicitly identified with 'is_preview': True and
   prefixed identifiers (e.g. PREVIEW-PO-*, PREVIEW-RUN-*).
5. All monetary amounts and quantities use Decimal or fixed 2/4-decimal strings (Zero Floats).
"""

from decimal import Decimal
from typing import Any


def get_executive_preview_data() -> dict[str, Any]:
    """
    Returns simulated operational metrics for unbuilt pipelines
    (Commercial, Procurement, Production, Receivables) to complement
    live PostgreSQL inventory and master data.
    """
    return {
        "is_preview": True,
        "indicator_label": "PREVIEW / PHASE B3-B7 PLANNED",
        "sales_pipeline": {
            "monthly_target_inr": "12,50,000.00",
            "booked_mtd_inr": "8,42,500.00",
            "achievement_percent": "67.4%",
            "active_dealers_count": 48,
            "pending_dispatch_orders": 6,
            "dispatched_today_inr": "65,200.00",
        },
        "procurement_pipeline": {
            "open_po_count": 4,
            "pending_inward_value_inr": "1,85,400.00",
            "next_delivery_vendor": "Sri Murugan Flours & Grains",
            "expected_delivery_date": "2026-11-25",
        },
        "production_pipeline": {
            "active_lines_count": 2,
            "total_lines_count": 3,
            "today_planned_output_kg": "1,200.0000",
            "today_achieved_output_kg": "980.0000",
            "current_oee_percent": "84.2%",
            "active_batch": "PREVIEW-B-2026-1122",
        },
        "financial_summary": {
            "total_receivables_inr": "3,48,200.00",
            "overdue_receivables_inr": "42,000.00",
            "total_payables_inr": "1,94,500.00",
            "gst_liability_current_month": "58,240.00",
            "input_tax_credit_available": "44,120.00",
        },
        "recent_unbuilt_events": [
            {
                "module": "Sales",
                "tag": "Order Booked",
                "reference": "SO-2026-0412",
                "party": "Annapoorna Supermarket, Trichy",
                "amount": "₹34,500.00",
                "time": "45 mins ago",
                "status": "CONFIRMED",
            },
            {
                "module": "Procurement",
                "tag": "PO Approved",
                "reference": "PO-2026-0188",
                "party": "Kaveri Packaging Solutions",
                "amount": "₹45,000.00",
                "time": "2 hours ago",
                "status": "APPROVED",
            },
            {
                "module": "Production",
                "tag": "Batch Completed",
                "reference": "RUN-2026-0094",
                "party": "Line 1 - Butter Murukku 200g",
                "amount": "400.0000 PKT",
                "time": "3 hours ago",
                "status": "QC_HOLD",
            },
        ],
    }


def get_salesman_preview_data() -> dict[str, Any]:
    """
    Returns realistic context for the salesman booking terminal.
    """
    return {
        "is_preview": True,
        "daily_target_inr": "50,000.00",
        "today_achieved_inr": "34,500.00",
        "today_progress_percent": 69,
        "monthly_target_inr": "10,00,000.00",
        "monthly_achieved_inr": "6,80,000.00",
        "active_retailers_count": 28,
        "recent_bookings": [
            {
                "order_number": "SO-2026-0412",
                "customer_name": "Annapoorna Supermarket",
                "location": "Main Road, Thillai Nagar, Trichy",
                "amount_inr": "18,400.00",
                "item_count": 4,
                "status": "CONFIRMED",
                "booked_at": "10:30 AM Today",
            },
            {
                "order_number": "SO-2026-0411",
                "customer_name": "Murugan Sweet Stall",
                "location": "Rockfort Bazaar, Trichy",
                "amount_inr": "9,600.00",
                "item_count": 2,
                "status": "CONFIRMED",
                "booked_at": "09:45 AM Today",
            },
            {
                "order_number": "SO-2026-0410",
                "customer_name": "Vasantham Department Stores",
                "location": "Cantonment, Trichy",
                "amount_inr": "6,500.00",
                "item_count": 1,
                "status": "DISPATCHED",
                "booked_at": "Yesterday",
            },
        ],
        "beat_schedule": [
            {"shop_name": "Kavitha Bakery", "area": "KK Nagar", "balance_inr": "4,200.00", "visited": True},
            {"shop_name": "Annapoorna Supermarket", "area": "Thillai Nagar", "balance_inr": "0.00", "visited": True},
            {"shop_name": "Murugan Sweet Stall", "area": "Rockfort Bazaar", "balance_inr": "1,500.00", "visited": True},
            {"shop_name": "Saravana Traders", "area": "Gandhi Market", "balance_inr": "8,900.00", "visited": False},
            {"shop_name": "Sri Lakshmi Stores", "area": "Woraiyur", "balance_inr": "0.00", "visited": False},
        ],
    }


def get_plant_supervisor_preview_data() -> dict[str, Any]:
    """
    Returns realistic production floor telemetry for the plant supervisor.
    """
    return {
        "is_preview": True,
        "shift": "Morning Shift (06:00 - 14:00)",
        "active_line": "Frying & Extrusion Line 1",
        "shift_target_packets": "2,000",
        "shift_current_packets": "1,450",
        "shift_efficiency_percent": 86,
        "scrap_rate_percent": "1.8%",
        "current_runs": [
            {
                "run_number": "RUN-2026-0104",
                "recipe_name": "Traditional Butter Murukku 200g",
                "target_qty": "1,000.0000 PKT",
                "completed_qty": "780.0000 PKT",
                "batch_code": "B-2026-1122-01",
                "status": "IN_PROCESS",
                "line": "Frying Line 1",
                "started_at": "07:30 AM",
            },
            {
                "run_number": "RUN-2026-0105",
                "recipe_name": "Special Ribbon Pakoda 200g",
                "target_qty": "600.0000 PKT",
                "completed_qty": "0.0000 PKT",
                "batch_code": "B-2026-1122-02",
                "status": "SCHEDULED",
                "line": "Extrusion Line 2",
                "started_at": "11:00 AM (Scheduled)",
            },
        ],
        "machine_status": [
            {
                "machine": "Continuous Frying Machine 1",
                "state": "RUNNING",
                "temp_c": "178°C",
                "speed_ppm": "40 kg/h",
                "oil_quality": "OPTIMAL",
                "nitrogen_flush": "N/A",
            },
            {
                "machine": "Rotary Packing Machine A",
                "state": "RUNNING",
                "temp_c": "Ambient",
                "speed_ppm": "42 pkts/min",
                "oil_quality": "N/A",
                "nitrogen_flush": "ACTIVE",
            },
            {
                "machine": "Flour Kneader 2",
                "state": "IDLE",
                "temp_c": "Ambient",
                "speed_ppm": "0 rpm",
                "oil_quality": "STANDBY",
                "nitrogen_flush": "N/A",
            },
        ],
    }


def get_financial_auditor_preview_data() -> dict[str, Any]:
    """
    Returns audit controls, reconciliation status, and tax verification queues.
    """
    return {
        "is_preview": True,
        "reconciliation_status": "MATCHED",
        "reconciliation_variance_inr": "0.00",
        "last_reconciliation_time": "Today, 08:00 AM",
        "unreconciled_transactions_count": 0,
        "pending_invoice_authorizations": 3,
        "gstr1_readiness_percent": 94,
        "audit_checkpoints": [
            {"checkpoint": "Stock Balance = Immutable Ledger Sum", "status": "VERIFIED", "severity": "SUCCESS"},
            {"checkpoint": "Zero Negative Physical Balances", "status": "VERIFIED", "severity": "SUCCESS"},
            {"checkpoint": "Zero Float Precision Guard", "status": "ACTIVE (AST ENFORCED)", "severity": "SUCCESS"},
            {"checkpoint": "Outward Invoice Tax Rate Audit", "status": "3 PENDING REVIEW", "severity": "WARNING"},
            {"checkpoint": "HSN Code 1905 Classification", "status": "VERIFIED", "severity": "SUCCESS"},
        ],
        "receivables_summary": {
            "current_30_days": "2,45,000.00",
            "days_31_to_60": "68,200.00",
            "days_61_to_90": "24,000.00",
            "over_90_days": "11,000.00",
        },
    }


def get_customer_preview_detail() -> dict[str, Any]:
    """
    Returns realistic demonstration customer profile for UI preview without database insertion.
    """
    from django.utils import timezone
    return {
        "id": 0,
        "pk": 0,
        "is_preview": True,
        "code": "CUST-PREVIEW-001",
        "name": "Annapoorna Department Stores (Preview)",
        "customer_type": "retailer",
        "get_customer_type_display": "Retail Store / Supermarket",
        "contact_person": "R. Sundaram (Store Manager)",
        "phone": "+91 98421 55678",
        "email": "procurement@annapoornastores.com",
        "billing_address": "42 West Car Street, Near Meenakshi Temple, Madurai",
        "shipping_address": "Central Warehouse Bay 3, Ring Road, Madurai",
        "city": "Madurai",
        "state": "Tamil Nadu",
        "state_code": "33",
        "pin_code": "625001",
        "gstin": "33AABCA1234F1Z5",
        "pan": "AABCA1234F",
        "credit_limit": Decimal("150000.00"),
        "payment_terms": "Net 30 Days",
        "price_tier": "tier_1",
        "get_price_tier_display": "Tier 1 (Wholesale Standard)",
        "is_active": True,
        "created_at": timezone.now(),
        "created_by": None,
    }


def get_supplier_preview_detail() -> dict[str, Any]:
    """
    Returns realistic demonstration supplier profile for UI preview without database insertion.
    """
    from django.utils import timezone
    return {
        "id": 0,
        "pk": 0,
        "is_preview": True,
        "code": "SUP-PREVIEW-001",
        "name": "Sri Murugan Modern Rice & Flour Mills (Preview)",
        "supplier_type": "manufacturer",
        "get_supplier_type_display": "Primary Manufacturer / Miller",
        "contact_person": "K. Murugesan (Managing Partner)",
        "phone": "+91 94431 87654",
        "email": "orders@muruganflourmills.com",
        "address": "108 Industrial Estate, Bypass Road, Tirunelveli",
        "city": "Tirunelveli",
        "state": "Tamil Nadu",
        "pin_code": "627004",
        "gstin": "33AAACM5678K1ZQ",
        "pan": "AAACM5678K",
        "payment_terms": "Net 15 Days",
        "bank_name": "State Bank of India",
        "bank_acc_no": "XXXX-XXXX-4589",
        "bank_ifsc": "SBIN0000924",
        "is_active": True,
        "created_at": timezone.now(),
        "created_by": None,
    }


def get_purchase_orders_preview() -> list[dict[str, Any]]:
    """
    Returns deterministic preview list of Purchase Orders for Procurement module.
    """
    return [
        {
            "id": 101,
            "pk": 101,
            "is_preview": True,
            "po_number": "PREVIEW-PO-2026-0811",
            "supplier_name": "Sri Murugan Modern Rice & Flour Mills",
            "order_date": "2026-11-20",
            "expected_delivery": "2026-11-25",
            "destination_warehouse": "Plant 1 Central Warehouse",
            "total_items": 2,
            "total_amount": "82,500.00",
            "tax_amount": "4,125.00",
            "grand_total": "86,625.00",
            "status": "APPROVED",
            "created_by": "admin_user",
        },
        {
            "id": 102,
            "pk": 102,
            "is_preview": True,
            "po_number": "PREVIEW-PO-2026-0812",
            "supplier_name": "Kaveri Packaging Solutions",
            "order_date": "2026-11-21",
            "expected_delivery": "2026-11-26",
            "destination_warehouse": "Packaging Raw Depot",
            "total_items": 1,
            "total_amount": "25,000.00",
            "tax_amount": "4,500.00",
            "grand_total": "29,500.00",
            "status": "PARTIAL_RECEIVED",
            "created_by": "production",
        },
        {
            "id": 103,
            "pk": 103,
            "is_preview": True,
            "po_number": "PREVIEW-PO-2026-0813",
            "supplier_name": "Golden Grain Agro Traders",
            "order_date": "2026-11-22",
            "expected_delivery": "2026-11-28",
            "destination_warehouse": "Plant 1 Central Warehouse",
            "total_items": 3,
            "total_amount": "1,42,000.00",
            "tax_amount": "7,100.00",
            "grand_total": "1,49,100.00",
            "status": "DRAFT",
            "created_by": "admin_user",
        },
        {
            "id": 104,
            "pk": 104,
            "is_preview": True,
            "po_number": "PREVIEW-PO-2026-0810",
            "supplier_name": "Madurai Spices & Condiments",
            "order_date": "2026-11-15",
            "expected_delivery": "2026-11-18",
            "destination_warehouse": "Plant 1 Central Warehouse",
            "total_items": 4,
            "total_amount": "38,400.00",
            "tax_amount": "1,920.00",
            "grand_total": "40,320.00",
            "status": "COMPLETED",
            "created_by": "admin_user",
        },
    ]


def get_purchase_order_detail_preview(po_id: int = 101) -> dict[str, Any]:
    """
    Returns full Purchase Order detail with line items for PO slip & inspection views.
    """
    return {
        "id": po_id,
        "pk": po_id,
        "is_preview": True,
        "po_number": f"PREVIEW-PO-2026-08{po_id % 100:02d}",
        "supplier": {
            "name": "Sri Murugan Modern Rice & Flour Mills",
            "code": "SUP-PREVIEW-001",
            "gstin": "33AAACM5678K1ZQ",
            "contact_person": "K. Murugesan (Managing Partner)",
            "phone": "+91 94431 87654",
            "address": "108 Industrial Estate, Bypass Road, Tirunelveli, TN - 627004",
        },
        "order_date": "2026-11-20",
        "expected_delivery": "2026-11-25",
        "destination_warehouse": "Plant 1 Central Warehouse (WH-CENTRAL-01)",
        "payment_terms": "Net 15 Days",
        "status": "APPROVED",
        "notes": "Premium quality raw wheat flour & besan for Murukku extrusion. Strict moisture <= 12% required.",
        "created_by": "admin_user",
        "approved_by": "owner",
        "subtotal": "82,500.00",
        "cgst_amount": "2,062.50",
        "sgst_amount": "2,062.50",
        "grand_total": "86,625.00",
        "items": [
            {
                "id": 1,
                "sku_code": "RM-WHT-001",
                "product_name": "Premium Milling Wheat Grain / Atta",
                "uom": "KG",
                "quantity": "1500.0000",
                "unit_cost": "35.0000",
                "gst_rate": "5%",
                "line_subtotal": "52,500.00",
                "received_qty": "1500.0000",
                "qc_status": "PASSED",
            },
            {
                "id": 2,
                "sku_code": "RM-BSN-001",
                "product_name": "Bengal Gram Besan Flour (Fine Ground)",
                "uom": "KG",
                "quantity": "500.0000",
                "unit_cost": "60.0000",
                "gst_rate": "5%",
                "line_subtotal": "30,000.00",
                "received_qty": "0.0000",
                "qc_status": "PENDING_INWARD",
            },
        ],
        "audit_trail": [
            {"action": "PO Created (Draft)", "by": "admin_user", "timestamp": "2026-11-20 09:30 AM"},
            {"action": "Submitted for Management Approval", "by": "admin_user", "timestamp": "2026-11-20 10:15 AM"},
            {"action": "Approved by Owner", "by": "owner", "timestamp": "2026-11-20 11:00 AM"},
            {"action": "Purchase Order Dispatched to Supplier", "by": "admin_user", "timestamp": "2026-11-20 11:30 AM"},
        ],
    }


def get_goods_receipts_preview() -> list[dict[str, Any]]:
    """
    Returns Goods Receipt Notes (GRN) inward register.
    """
    return [
        {
            "id": 201,
            "pk": 201,
            "is_preview": True,
            "grn_number": "PREVIEW-GRN-2026-0201",
            "po_number": "PREVIEW-PO-2026-0811",
            "supplier_name": "Sri Murugan Modern Rice & Flour Mills",
            "challan_number": "DC-MURUGAN-9842",
            "delivery_date": "2026-11-22",
            "warehouse": "Plant 1 Central Warehouse",
            "total_items": 1,
            "total_qty_received": "1,500.0000 KG",
            "qc_status": "PASSED",
            "status": "COMPLETED",
            "received_by": "production",
        },
        {
            "id": 202,
            "pk": 202,
            "is_preview": True,
            "grn_number": "PREVIEW-GRN-2026-0202",
            "po_number": "PREVIEW-PO-2026-0812",
            "supplier_name": "Kaveri Packaging Solutions",
            "challan_number": "DC-KPS-1104",
            "delivery_date": "2026-11-22",
            "warehouse": "Packaging Raw Depot",
            "total_items": 1,
            "total_qty_received": "5,000.0000 PKT",
            "qc_status": "PENDING_QC",
            "status": "UNDER_INSPECTION",
            "received_by": "production",
        },
        {
            "id": 203,
            "pk": 203,
            "is_preview": True,
            "grn_number": "PREVIEW-GRN-2026-0200",
            "po_number": "PREVIEW-PO-2026-0809",
            "supplier_name": "Salem Groundnut Oil Processors",
            "challan_number": "DC-SOP-4412",
            "delivery_date": "2026-11-18",
            "warehouse": "Plant 1 Central Warehouse",
            "total_items": 1,
            "total_qty_received": "800.0000 L",
            "qc_status": "REJECTED",
            "status": "QUARANTINED",
            "received_by": "production",
        },
    ]


def get_goods_receipt_detail_preview(grn_id: int = 201) -> dict[str, Any]:
    """
    Returns GRN detail with lot inspection metrics.
    """
    return {
        "id": grn_id,
        "pk": grn_id,
        "is_preview": True,
        "grn_number": f"PREVIEW-GRN-2026-02{grn_id % 100:02d}",
        "po_number": "PREVIEW-PO-2026-0811",
        "supplier_name": "Sri Murugan Modern Rice & Flour Mills",
        "challan_number": "DC-MURUGAN-9842",
        "delivery_date": "2026-11-22",
        "vehicle_number": "TN-72-AB-4512",
        "driver_name": "V. Selvam",
        "warehouse": "Plant 1 Central Warehouse (WH-CENTRAL-01)",
        "qc_status": "PASSED",
        "status": "COMPLETED",
        "remarks": "30 bags of 50kg each received in dry condition, undamaged gunny bags.",
        "received_by": "production",
        "items": [
            {
                "sku_code": "RM-WHT-001",
                "product_name": "Premium Milling Wheat Grain / Atta",
                "uom": "KG",
                "ordered_qty": "1500.0000",
                "received_qty": "1500.0000",
                "accepted_qty": "1500.0000",
                "rejected_qty": "0.0000",
                "supplier_batch": "MFL-WHT-992",
                "allocated_batch": "BATCH-WHT-2026-003",
                "qc_test_slip": "QC-IN-2026-0112",
                "qc_status": "PASSED",
            }
        ],
    }


def get_purchase_bills_preview() -> list[dict[str, Any]]:
    """
    Returns vendor commercial bills with 3-way match status.
    """
    return [
        {
            "id": 301,
            "pk": 301,
            "is_preview": True,
            "bill_number": "PREVIEW-BILL-2026-0301",
            "vendor_invoice_no": "INV-MURF-8841",
            "po_number": "PREVIEW-PO-2026-0811",
            "grn_number": "PREVIEW-GRN-2026-0201",
            "supplier_name": "Sri Murugan Modern Rice & Flour Mills",
            "bill_date": "2026-11-22",
            "due_date": "2026-12-07",
            "taxable_amount": "52,500.00",
            "tax_amount": "2,625.00",
            "total_amount": "55,125.00",
            "match_status": "MATCHED",
            "payment_status": "APPROVED_FOR_PAYMENT",
        },
        {
            "id": 302,
            "pk": 302,
            "is_preview": True,
            "bill_number": "PREVIEW-BILL-2026-0302",
            "vendor_invoice_no": "INV-KPS-2026-55",
            "po_number": "PREVIEW-PO-2026-0812",
            "grn_number": "PREVIEW-GRN-2026-0202",
            "supplier_name": "Kaveri Packaging Solutions",
            "bill_date": "2026-11-22",
            "due_date": "2026-12-22",
            "taxable_amount": "12,500.00",
            "tax_amount": "2,250.00",
            "total_amount": "14,750.00",
            "match_status": "PENDING_QC_HOLD",
            "payment_status": "HOLD",
        },
    ]


def get_qc_inward_preview() -> list[dict[str, Any]]:
    """
    Returns QC Inward Material Inspection register.
    """
    return [
        {
            "id": 301,
            "pk": 301,
            "is_preview": True,
            "test_slip": "PREVIEW-QC-IN-2026-0112",
            "grn_number": "PREVIEW-GRN-2026-0201",
            "sku_code": "RM-WHT-001",
            "product_name": "Premium Milling Wheat Grain / Atta",
            "supplier_name": "Sri Murugan Modern Rice & Flour Mills",
            "sample_date": "2026-11-22",
            "moisture_percent": "10.4%",
            "foreign_matter_percent": "0.1%",
            "aroma_score": "NORMAL / FRESH",
            "result": "PASS",
            "inspector": "production (Lab QA)",
        },
        {
            "id": 302,
            "pk": 302,
            "is_preview": True,
            "test_slip": "PREVIEW-QC-IN-2026-0113",
            "grn_number": "PREVIEW-GRN-2026-0202",
            "sku_code": "PKG-POUCH-01",
            "product_name": "Printed Standup Pouch 200g",
            "supplier_name": "Kaveri Packaging Solutions",
            "sample_date": "2026-11-22",
            "moisture_percent": "N/A",
            "foreign_matter_percent": "N/A",
            "aroma_score": "ODORLESS",
            "result": "IN_TESTING",
            "inspector": "production (Lab QA)",
        },
        {
            "id": 303,
            "pk": 303,
            "is_preview": True,
            "test_slip": "PREVIEW-QC-IN-2026-0110",
            "grn_number": "PREVIEW-GRN-2026-0200",
            "sku_code": "RM-OIL-001",
            "product_name": "Refined Groundnut Cooking Oil",
            "supplier_name": "Salem Groundnut Oil Processors",
            "sample_date": "2026-11-18",
            "moisture_percent": "0.4%",
            "foreign_matter_percent": "SUSPENDED FLOC",
            "aroma_score": "RANCID / ACIDIC",
            "result": "REJECT",
            "inspector": "production (Lab QA)",
        },
    ]


def get_qc_inward_detail_preview(qc_id: int = 301) -> dict[str, Any]:
    """
    Returns full Inward QC laboratory test certificate.
    """
    return {
        "id": qc_id,
        "pk": qc_id,
        "is_preview": True,
        "test_slip": f"PREVIEW-QC-IN-2026-01{qc_id % 100:02d}",
        "grn_number": "PREVIEW-GRN-2026-0201",
        "po_number": "PREVIEW-PO-2026-0811",
        "sku_code": "RM-WHT-001",
        "product_name": "Premium Milling Wheat Grain / Atta",
        "supplier_name": "Sri Murugan Modern Rice & Flour Mills",
        "supplier_batch": "MFL-WHT-992",
        "sample_size": "500 Grams (Composite from 5 Bags)",
        "sample_date": "2026-11-22 10:45 AM",
        "parameters": [
            {"parameter": "Moisture Content", "spec": "Max 12.0%", "actual": "10.4%", "status": "CONFORMS"},
            {"parameter": "Gluten Content (Wet)", "spec": "Min 26.0%", "actual": "28.2%", "status": "CONFORMS"},
            {"parameter": "Total Ash Value", "spec": "Max 1.5%", "actual": "1.1%", "status": "CONFORMS"},
            {"parameter": "Foreign / Inorganic Matter", "spec": "Max 0.2%", "actual": "0.1%", "status": "CONFORMS"},
            {"parameter": "Odor & Infestation", "spec": "Fresh, Zero Weevils", "actual": "Fresh, No Living Insects", "status": "CONFORMS"},
        ],
        "result": "PASS",
        "inspector": "production (Quality Supervisor)",
        "authorized_by": "owner",
        "decision_notes": "Sample meets FSSAI standards and Kaveri Foods factory incoming raw flour specifications. Released to Central Warehouse Bay 1.",
    }


def get_qc_inprocess_preview() -> list[dict[str, Any]]:
    """
    Returns In-Process Production Line quality checks.
    """
    return [
        {
            "id": 401,
            "pk": 401,
            "is_preview": True,
            "check_code": "PREVIEW-QC-IP-2026-0045",
            "batch_run": "RUN-2026-0104",
            "product_name": "Traditional Butter Murukku 200g",
            "line": "Frying & Extrusion Line 1",
            "timestamp": "10:15 AM",
            "oil_temperature": "178°C",
            "oil_ffa_percent": "0.45%",
            "salt_percent": "1.6%",
            "crispness": "EXCELLENT",
            "status": "CONFORMS",
        },
        {
            "id": 402,
            "pk": 402,
            "is_preview": True,
            "check_code": "PREVIEW-QC-IP-2026-0046",
            "batch_run": "RUN-2026-0104",
            "product_name": "Traditional Butter Murukku 200g",
            "line": "Frying & Extrusion Line 1",
            "timestamp": "11:45 AM",
            "oil_temperature": "179°C",
            "oil_ffa_percent": "0.48%",
            "salt_percent": "1.7%",
            "crispness": "EXCELLENT",
            "status": "CONFORMS",
        },
    ]


def get_qc_finished_preview() -> list[dict[str, Any]]:
    """
    Returns Finished Goods Quality Release Certificates.
    """
    return [
        {
            "id": 501,
            "pk": 501,
            "is_preview": True,
            "certificate_no": "PREVIEW-QC-FG-2026-0089",
            "batch_code": "B-2026-1122-01",
            "product_name": "Traditional Butter Murukku 200g",
            "packaged_units": "780 PKT",
            "weight_check": "201.4g (Tolerance ±2g)",
            "pouch_seal_integrity": "100% HERMETIC (PASSED)",
            "nitrogen_level": "Optimal Flush",
            "status": "RELEASED_TO_DISPATCH",
            "release_date": "2026-11-22 14:00",
            "certifying_officer": "production (Plant QA)",
        },
        {
            "id": 502,
            "pk": 502,
            "is_preview": True,
            "certificate_no": "PREVIEW-QC-FG-2026-0088",
            "batch_code": "B-2026-1121-02",
            "product_name": "Special Madras Mixture 200g",
            "packaged_units": "1,200 PKT",
            "weight_check": "200.8g (Tolerance ±2g)",
            "pouch_seal_integrity": "100% HERMETIC (PASSED)",
            "nitrogen_level": "Optimal Flush",
            "status": "RELEASED_TO_DISPATCH",
            "release_date": "2026-11-21 16:30",
            "certifying_officer": "production (Plant QA)",
        },
    ]


def get_qc_quarantine_preview() -> list[dict[str, Any]]:
    """
    Returns Quarantine & Rejected Material Register.
    """
    return [
        {
            "id": 601,
            "pk": 601,
            "is_preview": True,
            "quarantine_no": "PREVIEW-QUAR-2026-0012",
            "grn_number": "PREVIEW-GRN-2026-0200",
            "sku_code": "RM-OIL-001",
            "material_name": "Refined Groundnut Cooking Oil",
            "supplier_name": "Salem Groundnut Oil Processors",
            "quantity": "800.0000 L",
            "reason": "High Free Fatty Acids (FFA > 1.8%) & Rancid Off-odor",
            "hold_location": "Quarantine Bay Q-01 (Isolated)",
            "date_held": "2026-11-18",
            "status": "RETURN_TO_VENDOR_PENDING",
            "action_required": "Vendor Debit Note & Physical Return Challan",
        }
    ]


def get_bom_recipes_preview() -> list[dict[str, Any]]:
    """
    Returns Bill of Materials (BOM) standard manufacturing recipes.
    """
    return [
        {
            "id": 401,
            "pk": 401,
            "is_preview": True,
            "bom_code": "PREVIEW-BOM-MRK-001",
            "finished_sku": "FG-MRK-200G",
            "product_name": "Traditional Butter Murukku 200g Pouch",
            "batch_size": "200.0000 KG",
            "yield_packets": "1,000 PKT",
            "ingredient_count": 5,
            "std_material_cost": "32.40",
            "std_packaging_cost": "3.50",
            "std_unit_cost": "35.90",
            "status": "ACTIVE",
            "version": "v2.1",
        },
        {
            "id": 402,
            "pk": 402,
            "is_preview": True,
            "bom_code": "PREVIEW-BOM-MIX-001",
            "finished_sku": "FG-MIX-200G",
            "product_name": "Special Madras Spicy Mixture 200g",
            "batch_size": "300.0000 KG",
            "yield_packets": "1,500 PKT",
            "ingredient_count": 7,
            "std_material_cost": "38.20",
            "std_packaging_cost": "3.50",
            "std_unit_cost": "41.70",
            "status": "ACTIVE",
            "version": "v1.8",
        },
        {
            "id": 403,
            "pk": 403,
            "is_preview": True,
            "bom_code": "PREVIEW-BOM-SEV-001",
            "finished_sku": "FG-SEV-200G",
            "product_name": "Garlic Omapodi / Sev 200g Pouch",
            "batch_size": "150.0000 KG",
            "yield_packets": "750 PKT",
            "ingredient_count": 4,
            "std_material_cost": "29.80",
            "std_packaging_cost": "3.50",
            "std_unit_cost": "33.30",
            "status": "DRAFT",
            "version": "v1.0",
        },
    ]


def get_bom_detail_preview(bom_id: int = 401) -> dict[str, Any]:
    """
    Returns full Recipe / BOM Specification with ingredient table and scrap allowances.
    """
    return {
        "id": bom_id,
        "pk": bom_id,
        "is_preview": True,
        "bom_code": "PREVIEW-BOM-MRK-001",
        "finished_sku": "FG-MRK-200G",
        "product_name": "Traditional Butter Murukku 200g Pouch",
        "description": "Crisp traditional Tamil Nadu style rice & urad flour extruded savory ring seasoned with pure butter and cumin.",
        "standard_batch_size": "200.0000 KG",
        "standard_yield_quantity": "1,000.0000 PKT",
        "net_packet_weight": "200 Grams",
        "labor_allowance_inr": "2,500.00",
        "overhead_allowance_inr": "1,800.00",
        "scrap_allowance_percent": "1.5%",
        "status": "ACTIVE",
        "ingredients": [
            {
                "sku_code": "RM-RICE-001",
                "name": "Raw Rice Flour (Extrusion Grade)",
                "quantity": "140.0000",
                "uom": "KG",
                "unit_cost": "32.0000",
                "scrap_pct": "1.0%",
                "cost_contribution": "4,480.00",
            },
            {
                "sku_code": "RM-URD-001",
                "name": "Roasted Urad Dal Flour",
                "quantity": "30.0000",
                "uom": "KG",
                "unit_cost": "95.0000",
                "scrap_pct": "0.5%",
                "cost_contribution": "2,850.00",
            },
            {
                "sku_code": "RM-BTR-001",
                "name": "Pure Creamery Butter (Salted)",
                "quantity": "10.0000",
                "uom": "KG",
                "unit_cost": "420.0000",
                "scrap_pct": "0.0%",
                "cost_contribution": "4,200.00",
            },
            {
                "sku_code": "RM-OIL-001",
                "name": "Refined Groundnut Frying Oil",
                "quantity": "25.0000",
                "uom": "KG",
                "unit_cost": "165.0000",
                "scrap_pct": "2.0%",
                "cost_contribution": "4,125.00",
            },
            {
                "sku_code": "RM-SPC-001",
                "name": "White Sesame Seeds & Asafoetida",
                "quantity": "3.0000",
                "uom": "KG",
                "unit_cost": "180.0000",
                "scrap_pct": "0.5%",
                "cost_contribution": "540.00",
            },
            {
                "sku_code": "PKG-POUCH-01",
                "name": "Printed Standup Pouch 200g (Nitrogen Flush)",
                "quantity": "1015.0000",
                "uom": "PKT",
                "unit_cost": "3.5000",
                "scrap_pct": "1.5%",
                "cost_contribution": "3,552.50",
            },
        ],
        "costing_summary": {
            "total_material_cost": "19,747.50",
            "material_cost_per_pkt": "19.75",
            "packaging_cost_per_pkt": "3.55",
            "labor_overhead_per_pkt": "4.30",
            "standard_cost_ex_factory": "27.60",
            "recommended_wholesale_price": "42.00",
            "mrp": "55.00",
        },
    }


def get_production_runs_preview() -> list[dict[str, Any]]:
    """
    Returns Production Batch Runs list for shop floor operations.
    """
    return [
        {
            "id": 501,
            "pk": 501,
            "is_preview": True,
            "run_number": "PREVIEW-RUN-2026-0104",
            "batch_code": "B-2026-1122-01",
            "bom_code": "PREVIEW-BOM-MRK-001",
            "product_name": "Traditional Butter Murukku 200g",
            "line": "Frying & Extrusion Line 1",
            "planned_qty": "1,000 PKT",
            "actual_output": "780 PKT",
            "scrap_qty": "12.5 KG",
            "yield_variance_percent": "+0.4%",
            "started_at": "07:30 AM Today",
            "status": "IN_PROCESS",
            "supervisor": "production",
        },
        {
            "id": 502,
            "pk": 502,
            "is_preview": True,
            "run_number": "PREVIEW-RUN-2026-0105",
            "batch_code": "B-2026-1122-02",
            "bom_code": "PREVIEW-BOM-MIX-001",
            "product_name": "Special Madras Spicy Mixture 200g",
            "line": "Extrusion Line 2",
            "planned_qty": "1,500 PKT",
            "actual_output": "0 PKT",
            "scrap_qty": "0.0 KG",
            "yield_variance_percent": "0.0%",
            "started_at": "11:00 AM (Scheduled)",
            "status": "SCHEDULED",
            "supervisor": "production",
        },
        {
            "id": 503,
            "pk": 503,
            "is_preview": True,
            "run_number": "PREVIEW-RUN-2026-0103",
            "batch_code": "B-2026-1121-02",
            "bom_code": "PREVIEW-BOM-MRK-001",
            "product_name": "Traditional Butter Murukku 200g",
            "line": "Frying & Extrusion Line 1",
            "planned_qty": "1,000 PKT",
            "actual_output": "988 PKT",
            "scrap_qty": "14.2 KG",
            "yield_variance_percent": "-1.2%",
            "started_at": "Yesterday",
            "status": "COMPLETED",
            "supervisor": "production",
        },
    ]


def get_production_run_detail_preview(run_id: int = 501) -> dict[str, Any]:
    """
    Returns detailed telemetry, material allocations, and yield metrics for a production run.
    """
    return {
        "id": run_id,
        "pk": run_id,
        "is_preview": True,
        "run_number": f"PREVIEW-RUN-2026-01{run_id % 100:02d}",
        "batch_code": "B-2026-1122-01",
        "bom_code": "PREVIEW-BOM-MRK-001",
        "product_name": "Traditional Butter Murukku 200g Pouch",
        "manufacturing_line": "Continuous Frying & Extrusion Line 1",
        "supervisor": "production (Plant Supervisor)",
        "shift": "Morning Shift (06:00 - 14:00)",
        "planned_quantity": "1,000.0000 PKT",
        "actual_output": "780.0000 PKT",
        "scrap_weight_kg": "12.5000 KG",
        "oil_absorption_rate": "18.2%",
        "fryer_temp_avg": "178.4°C",
        "oee_percentage": "88.4%",
        "status": "IN_PROCESS",
        "material_requisition_ref": "PREVIEW-REQ-2026-0088",
        "allocated_materials": [
            {"sku": "RM-RICE-001", "name": "Raw Rice Flour", "required": "140.0000 KG", "issued": "140.0000 KG", "status": "ISSUED"},
            {"sku": "RM-URD-001", "name": "Roasted Urad Dal Flour", "required": "30.0000 KG", "issued": "30.0000 KG", "status": "ISSUED"},
            {"sku": "RM-BTR-001", "name": "Pure Creamery Butter", "required": "10.0000 KG", "issued": "10.0000 KG", "status": "ISSUED"},
            {"sku": "RM-OIL-001", "name": "Frying Cooking Oil", "required": "25.0000 KG", "issued": "25.0000 KG", "status": "ISSUED"},
            {"sku": "PKG-POUCH-01", "name": "Standup Pouch 200g", "required": "1015 PKT", "issued": "1015 PKT", "status": "ISSUED"},
        ],
        "hourly_logs": [
            {"hour": "07:30 - 08:30", "output_pkts": 210, "oil_temp": "177°C", "downtime_mins": 0, "remarks": "Clean run, optimal extrusion"},
            {"hour": "08:30 - 09:30", "output_pkts": 195, "oil_temp": "179°C", "downtime_mins": 5, "remarks": "Pouch reel replacement"},
            {"hour": "09:30 - 10:30", "output_pkts": 205, "oil_temp": "178°C", "downtime_mins": 0, "remarks": "Optimal extrusion & nitrogen flush"},
            {"hour": "10:30 - 11:30", "output_pkts": 170, "oil_temp": "178°C", "downtime_mins": 10, "remarks": "Dough hopper refill"},
        ],
    }


def get_requisitions_preview() -> list[dict[str, Any]]:
    """
    Returns Floor Material Requisition register linking batch runs to raw materials.
    """
    return [
        {
            "id": 701,
            "pk": 701,
            "is_preview": True,
            "req_number": "PREVIEW-REQ-2026-0088",
            "run_number": "PREVIEW-RUN-2026-0104",
            "batch_code": "B-2026-1122-01",
            "line": "Frying Line 1",
            "requested_date": "2026-11-22 06:30 AM",
            "issued_from_warehouse": "Plant 1 Central Warehouse",
            "total_items": 5,
            "status": "ISSUED_TO_FLOOR",
            "issued_by": "admin_user",
        },
        {
            "id": 702,
            "pk": 702,
            "is_preview": True,
            "req_number": "PREVIEW-REQ-2026-0089",
            "run_number": "PREVIEW-RUN-2026-0105",
            "batch_code": "B-2026-1122-02",
            "line": "Extrusion Line 2",
            "requested_date": "2026-11-22 10:00 AM",
            "issued_from_warehouse": "Plant 1 Central Warehouse",
            "total_items": 6,
            "status": "APPROVED",
            "issued_by": "admin_user",
        },
    ]



# ==============================================================================
# BATCH 4: SALES ORDER MANAGEMENT & COMMERCIAL BOOKING FIXTURES
# ==============================================================================

def get_sales_orders_preview() -> list[dict[str, Any]]:
    """
    Returns simulated customer sales orders for commercial desk and salesman routes.
    """
    return [
        {
            "id": 801,
            "pk": 801,
            "is_preview": True,
            "order_number": "PREVIEW-SO-2026-0412",
            "order_date": "2026-11-23",
            "customer_code": "CUST-MDU-01",
            "customer_name": "Annapoorna Supermarket (Trichy Road Branch)",
            "customer_city": "Madurai",
            "salesman": "salesman_a",
            "total_boxes": 35,
            "subtotal_inr": "32,857.14",
            "tax_inr": "1,642.86",
            "total_amount_inr": "34,500.00",
            "payment_terms": "Credit 15 Days",
            "status": "APPROVED",
            "dispatch_status": "STAGING",
        },
        {
            "id": 802,
            "pk": 802,
            "is_preview": True,
            "order_number": "PREVIEW-SO-2026-0413",
            "order_date": "2026-11-23",
            "customer_code": "CUST-CBE-04",
            "customer_name": "Sri Krishna Sweets & Savories Wholesale",
            "customer_city": "Coimbatore",
            "salesman": "salesman_b",
            "total_boxes": 60,
            "subtotal_inr": "54,285.71",
            "tax_inr": "2,714.29",
            "total_amount_inr": "57,000.00",
            "payment_terms": "Immediate NEFT",
            "status": "BOOKED",
            "dispatch_status": "PENDING_APPROVAL",
        },
        {
            "id": 803,
            "pk": 803,
            "is_preview": True,
            "order_number": "PREVIEW-SO-2026-0414",
            "order_date": "2026-11-22",
            "customer_code": "CUST-CHE-09",
            "customer_name": "Ganga Retail Chains Private Limited",
            "customer_city": "Chennai",
            "salesman": "salesman_a",
            "total_boxes": 120,
            "subtotal_inr": "1,12,380.95",
            "tax_inr": "5,619.05",
            "total_amount_inr": "1,18,000.00",
            "payment_terms": "Credit 30 Days",
            "status": "DISPATCHED",
            "dispatch_status": "IN_TRANSIT",
        },
        {
            "id": 804,
            "pk": 804,
            "is_preview": True,
            "order_number": "PREVIEW-SO-2026-0415",
            "order_date": "2026-11-23",
            "customer_code": "CUST-SLM-02",
            "customer_name": "Vasantham Departmental Stores",
            "customer_city": "Salem",
            "salesman": "salesman_b",
            "total_boxes": 20,
            "subtotal_inr": "18,095.24",
            "tax_inr": "904.76",
            "total_amount_inr": "19,000.00",
            "payment_terms": "Cheque on Delivery",
            "status": "DRAFT",
            "dispatch_status": "UNAPPROVED",
        },
    ]


def get_sales_order_detail_preview(order_id: int = 801) -> dict[str, Any]:
    """
    Returns full Sales Order booking confirmation slip with line items and credit audit.
    """
    return {
        "id": order_id,
        "pk": order_id,
        "is_preview": True,
        "order_number": f"PREVIEW-SO-2026-04{order_id % 100:02d}",
        "order_date": "2026-11-23",
        "expected_delivery_date": "2026-11-25",
        "customer_code": "CUST-MDU-01",
        "customer_name": "Annapoorna Supermarket (Trichy Road Branch)",
        "gstin": "33AABCA4589F1Z2",
        "delivery_address": "No. 45 Trichy Main Road, Ramanathapuram Ring, Madurai - 625009, Tamil Nadu",
        "billing_address": "Corporate Accounts: 12 West Veli Street, Madurai - 625001",
        "salesman": "salesman_a (Murugan Vel)",
        "payment_terms": "Credit 15 Days",
        "credit_limit_inr": "1,50,000.00",
        "current_outstanding_inr": "42,500.00",
        "status": "APPROVED",
        "dispatch_status": "STAGING",
        "approved_by": "admin_user",
        "approved_at": "2026-11-23 10:15 AM",
        "items": [
            {
                "sku": "FG-MRK-200G",
                "name": "Traditional Butter Murukku 200g Pouch",
                "hsn": "21069099",
                "boxes": 15,
                "pack_size": "24 Pouches / Box",
                "total_units": 360,
                "unit_rate_inr": "38.50",
                "gst_rate": "5.0%",
                "subtotal_inr": "13,860.00",
                "allocated_batch": "B-2026-1122-01",
            },
            {
                "sku": "FG-MIX-200G",
                "name": "Special Madras Spicy Mixture 200g Pouch",
                "hsn": "21069099",
                "boxes": 12,
                "pack_size": "24 Pouches / Box",
                "total_units": 288,
                "unit_rate_inr": "42.00",
                "gst_rate": "5.0%",
                "subtotal_inr": "12,096.00",
                "allocated_batch": "B-2026-1121-02",
            },
            {
                "sku": "FG-PAK-150G",
                "name": "Crispy Ribbon Pakoda 150g Pouch",
                "hsn": "21069099",
                "boxes": 8,
                "pack_size": "24 Pouches / Box",
                "total_units": 192,
                "unit_rate_inr": "36.00",
                "gst_rate": "5.0%",
                "subtotal_inr": "6,912.00",
                "allocated_batch": "B-2026-1120-01",
            },
        ],
        "financials": {
            "gross_taxable_amount_inr": "32,868.00",
            "cgst_amount_inr": "821.70",
            "sgst_amount_inr": "821.70",
            "igst_amount_inr": "0.00",
            "total_tax_inr": "1,643.40",
            "round_off_inr": "-0.40",
            "net_order_total_inr": "34,511.00",
        },
    }


def get_sales_catalog_preview() -> list[dict[str, Any]]:
    """
    Returns visual mobile-friendly SKU catalog items with packaging and pricing specs.
    """
    return [
        {
            "id": 1,
            "sku": "FG-MRK-200G",
            "name": "Traditional Butter Murukku",
            "packaging": "200g Pouch (24 Pkt / Box)",
            "wholesale_rate": "38.50",
            "mrp": "55.00",
            "category": "Murukku & Rings",
            "stock_boxes": 420,
            "hsn": "21069099",
            "gst_rate": "5%",
            "status": "IN_STOCK",
        },
        {
            "id": 2,
            "sku": "FG-MIX-200G",
            "name": "Special Madras Spicy Mixture",
            "packaging": "200g Pouch (24 Pkt / Box)",
            "wholesale_rate": "42.00",
            "mrp": "60.00",
            "category": "Mixtures & Sev",
            "stock_boxes": 280,
            "hsn": "21069099",
            "gst_rate": "5%",
            "status": "IN_STOCK",
        },
        {
            "id": 3,
            "sku": "FG-PAK-150G",
            "name": "Crispy Ribbon Pakoda",
            "packaging": "150g Pouch (24 Pkt / Box)",
            "wholesale_rate": "36.00",
            "mrp": "50.00",
            "category": "Pakoda & Crunchies",
            "stock_boxes": 195,
            "hsn": "21069099",
            "gst_rate": "5%",
            "status": "IN_STOCK",
        },
        {
            "id": 4,
            "sku": "FG-THK-100G",
            "name": "Authentic Thattai Crunchies",
            "packaging": "100g Pouch (30 Pkt / Box)",
            "wholesale_rate": "28.00",
            "mrp": "40.00",
            "category": "Traditional Crisp",
            "stock_boxes": 85,
            "hsn": "21069099",
            "gst_rate": "5%",
            "status": "LOW_STOCK",
        },
        {
            "id": 5,
            "sku": "FG-SEV-200G",
            "name": "Oma Podi (Ajwain Fine Sev)",
            "packaging": "200g Pouch (24 Pkt / Box)",
            "wholesale_rate": "37.00",
            "mrp": "52.00",
            "category": "Mixtures & Sev",
            "stock_boxes": 310,
            "hsn": "21069099",
            "gst_rate": "5%",
            "status": "IN_STOCK",
        },
    ]


def get_sales_commissions_preview() -> dict[str, Any]:
    """
    Returns monthly salesman commission targets and incentive realization sheet.
    """
    return {
        "is_preview": True,
        "month": "November 2026",
        "salesmen": [
            {
                "username": "salesman_a",
                "name": "Murugan Vel",
                "beat_region": "Madurai - Dindigul - Trichy Route",
                "target_inr": "6,00,000.00",
                "achieved_inr": "4,82,500.00",
                "achievement_pct": "80.4%",
                "orders_count": 34,
                "base_commission_pct": "2.0%",
                "earned_incentive_inr": "9,650.00",
                "status": "ON_TRACK",
            },
            {
                "username": "salesman_b",
                "name": "Karthik Subramanian",
                "beat_region": "Coimbatore - Tirupur - Erode Route",
                "target_inr": "6,50,000.00",
                "achieved_inr": "5,14,000.00",
                "achievement_pct": "79.1%",
                "orders_count": 41,
                "base_commission_pct": "2.0%",
                "earned_incentive_inr": "10,280.00",
                "status": "ON_TRACK",
            },
        ],
        "overall_summary": {
            "total_monthly_target_inr": "12,50,000.00",
            "total_booked_mtd_inr": "9,96,500.00",
            "total_realized_pct": "79.7%",
            "total_incentives_accrued_inr": "19,930.00",
        },
    }


# ==============================================================================
# BATCH 4: DISPATCH, LOGISTICS & GST INVOICING FIXTURES
# ==============================================================================

def get_delivery_challans_preview() -> list[dict[str, Any]]:
    """
    Returns Delivery Challan Register linking sales orders to transport vehicles.
    """
    return [
        {
            "id": 901,
            "pk": 901,
            "is_preview": True,
            "challan_number": "PREVIEW-DC-2026-0210",
            "challan_date": "2026-11-23",
            "order_number": "PREVIEW-SO-2026-0412",
            "customer_name": "Annapoorna Supermarket (Madurai)",
            "transporter_name": "KPN Speed Cargo Logistics",
            "vehicle_number": "TN-59-BZ-4819",
            "driver_name": "Senthil Kumar (98421-12345)",
            "boxes_count": 35,
            "gross_weight_kg": "285.50",
            "dispatch_status": "READY_FOR_LOADING",
        },
        {
            "id": 902,
            "pk": 902,
            "is_preview": True,
            "challan_number": "PREVIEW-DC-2026-0209",
            "challan_date": "2026-11-22",
            "order_number": "PREVIEW-SO-2026-0414",
            "customer_name": "Ganga Retail Chains (Chennai)",
            "transporter_name": "VRL Logistics Fleet",
            "vehicle_number": "TN-04-AR-8812",
            "driver_name": "M. Ramanathan (94432-88711)",
            "boxes_count": 120,
            "gross_weight_kg": "960.00",
            "dispatch_status": "IN_TRANSIT",
        },
        {
            "id": 903,
            "pk": 903,
            "is_preview": True,
            "challan_number": "PREVIEW-DC-2026-0208",
            "challan_date": "2026-11-21",
            "order_number": "PREVIEW-SO-2026-0408",
            "customer_name": "Sri Krishna Sweets (Coimbatore)",
            "transporter_name": "Local Dedicated Delivery Truck 1",
            "vehicle_number": "TN-58-Y-2940",
            "driver_name": "A. Chinnasamy (98430-99212)",
            "boxes_count": 45,
            "gross_weight_kg": "365.00",
            "dispatch_status": "DELIVERED",
        },
    ]


def get_delivery_challan_detail_preview(challan_id: int = 901) -> dict[str, Any]:
    """
    Returns printable Delivery Challan slip with vehicle, driver, and lot tracking details.
    """
    return {
        "id": challan_id,
        "pk": challan_id,
        "is_preview": True,
        "challan_number": f"PREVIEW-DC-2026-02{challan_id % 100:02d}",
        "challan_date": "2026-11-23",
        "order_reference": "PREVIEW-SO-2026-0412",
        "customer_name": "Annapoorna Supermarket (Trichy Road Branch)",
        "destination_address": "No. 45 Trichy Main Road, Ramanathapuram Ring, Madurai - 625009",
        "transporter_name": "KPN Speed Cargo Logistics",
        "lr_number": "LR-MDU-99824",
        "vehicle_number": "TN-59-BZ-4819",
        "driver_name": "Senthil Kumar",
        "driver_contact": "+91 98421-12345",
        "dispatch_warehouse": "Plant 1 Central Finished Goods Warehouse",
        "total_cartons": 35,
        "gross_weight_kg": "285.50 KG",
        "tare_weight_kg": "35.00 KG",
        "net_weight_kg": "250.50 KG",
        "status": "READY_FOR_LOADING",
        "dispatched_by": "admin_user (Dispatch In-Charge)",
        "items": [
            {
                "sku": "FG-MRK-200G",
                "name": "Traditional Butter Murukku 200g Pouch",
                "lot_batch": "B-2026-1122-01",
                "boxes": 15,
                "pouches_per_box": 24,
                "total_quantity": 360,
                "mfg_date": "2026-11-22",
                "expiry_date": "2027-05-21",
            },
            {
                "sku": "FG-MIX-200G",
                "name": "Special Madras Spicy Mixture 200g Pouch",
                "lot_batch": "B-2026-1121-02",
                "boxes": 12,
                "pouches_per_box": 24,
                "total_quantity": 288,
                "mfg_date": "2026-11-21",
                "expiry_date": "2027-05-20",
            },
            {
                "sku": "FG-PAK-150G",
                "name": "Crispy Ribbon Pakoda 150g Pouch",
                "lot_batch": "B-2026-1120-01",
                "boxes": 8,
                "pouches_per_box": 24,
                "total_quantity": 192,
                "mfg_date": "2026-11-20",
                "expiry_date": "2027-05-19",
            },
        ],
    }


def get_dispatch_staging_preview() -> list[dict[str, Any]]:
    """
    Returns Staged Carton scanning register for packaging & loading bay verification.
    """
    return [
        {
            "id": 1,
            "carton_barcode": "CARTON-MRK-20261122-0012",
            "order_number": "PREVIEW-SO-2026-0412",
            "customer": "Annapoorna Supermarket",
            "sku": "FG-MRK-200G",
            "pouches_count": 24,
            "batch_lot": "B-2026-1122-01",
            "weight_kg": "5.20",
            "staging_bay": "Bay 2 (Outbound Madurai)",
            "scanned": True,
            "scanned_at": "11:05 AM",
        },
        {
            "id": 2,
            "carton_barcode": "CARTON-MRK-20261122-0013",
            "order_number": "PREVIEW-SO-2026-0412",
            "customer": "Annapoorna Supermarket",
            "sku": "FG-MRK-200G",
            "pouches_count": 24,
            "batch_lot": "B-2026-1122-01",
            "weight_kg": "5.18",
            "staging_bay": "Bay 2 (Outbound Madurai)",
            "scanned": True,
            "scanned_at": "11:06 AM",
        },
        {
            "id": 3,
            "carton_barcode": "CARTON-MIX-20261121-0044",
            "order_number": "PREVIEW-SO-2026-0412",
            "customer": "Annapoorna Supermarket",
            "sku": "FG-MIX-200G",
            "pouches_count": 24,
            "batch_lot": "B-2026-1121-02",
            "weight_kg": "5.35",
            "staging_bay": "Bay 2 (Outbound Madurai)",
            "scanned": False,
            "scanned_at": "Pending",
        },
    ]


def get_tax_invoices_preview() -> list[dict[str, Any]]:
    """
    Returns GST Tax Invoices register for financial accounting & audit reconciliation.
    """
    return [
        {
            "id": 1001,
            "pk": 1001,
            "is_preview": True,
            "invoice_number": "INV-2026-0881",
            "invoice_date": "2026-11-23",
            "order_reference": "PREVIEW-SO-2026-0412",
            "challan_reference": "PREVIEW-DC-2026-0210",
            "customer_name": "Annapoorna Supermarket",
            "customer_gstin": "33AABCA4589F1Z2",
            "taxable_amount_inr": "32,868.00",
            "cgst_amount_inr": "821.70",
            "sgst_amount_inr": "821.70",
            "igst_amount_inr": "0.00",
            "total_invoice_inr": "34,511.00",
            "einvoice_status": "IRN_GENERATED",
            "payment_status": "UNPAID",
        },
        {
            "id": 1002,
            "pk": 1002,
            "is_preview": True,
            "invoice_number": "INV-2026-0880",
            "invoice_date": "2026-11-22",
            "order_reference": "PREVIEW-SO-2026-0414",
            "challan_reference": "PREVIEW-DC-2026-0209",
            "customer_name": "Ganga Retail Chains (Chennai)",
            "customer_gstin": "33AABCG1290K1Z8",
            "taxable_amount_inr": "1,12,380.95",
            "cgst_amount_inr": "2,809.52",
            "sgst_amount_inr": "2,809.52",
            "igst_amount_inr": "0.00",
            "total_invoice_inr": "1,18,000.00",
            "einvoice_status": "IRN_GENERATED",
            "payment_status": "PARTIALLY_PAID",
        },
        {
            "id": 1003,
            "pk": 1003,
            "is_preview": True,
            "invoice_number": "INV-2026-0879",
            "invoice_date": "2026-11-21",
            "order_reference": "PREVIEW-SO-2026-0408",
            "challan_reference": "PREVIEW-DC-2026-0208",
            "customer_name": "Sri Krishna Sweets (Coimbatore)",
            "customer_gstin": "33AAECB9941L1Z4",
            "taxable_amount_inr": "42,857.14",
            "cgst_amount_inr": "1,071.43",
            "sgst_amount_inr": "1,071.43",
            "igst_amount_inr": "0.00",
            "total_invoice_inr": "45,000.00",
            "einvoice_status": "IRN_GENERATED",
            "payment_status": "PAID",
        },
    ]


def get_tax_invoice_detail_preview(invoice_id: int = 1001) -> dict[str, Any]:
    """
    Returns compliant GST Tax Invoice structure with HSN tax summary, bank mandates, and QR code representation.
    """
    return {
        "id": invoice_id,
        "pk": invoice_id,
        "is_preview": True,
        "invoice_number": f"INV-2026-08{invoice_id % 100:02d}",
        "invoice_date": "2026-11-23",
        "irn_hash": "a1b2c3d4e5f67890123456789abcdef0123456789abcdef0123456789abcdef0",
        "ack_no": "112345678901234",
        "ack_date": "2026-11-23 11:32:00",
        "order_reference": "PREVIEW-SO-2026-0412",
        "challan_reference": "PREVIEW-DC-2026-0210",
        "supplier": {
            "name": "Kaveri Foods Manufacturing Unit",
            "address": "SF No. 128/2, Factory Industrial Estate, Kovilpatti Road, Virudhunagar - 626001, Tamil Nadu",
            "gstin": "33AAAAK1234A1Z5",
            "pan": "AAAAK1234A",
            "fssai": "12421028000142",
            "bank_name": "State Bank of India",
            "branch": "Virudhunagar Industrial Complex",
            "account_no": "389201948291",
            "ifsc": "SBIN0001842",
        },
        "customer": {
            "name": "Annapoorna Supermarket (Trichy Road Branch)",
            "billing_address": "12 West Veli Street, Madurai - 625001, Tamil Nadu",
            "shipping_address": "No. 45 Trichy Main Road, Ramanathapuram Ring, Madurai - 625009, Tamil Nadu",
            "gstin": "33AABCA4589F1Z2",
            "pan": "AABCA4589F",
            "state_code": "33 (Tamil Nadu)",
        },
        "items": [
            {
                "s_no": 1,
                "sku": "FG-MRK-200G",
                "name": "Traditional Butter Murukku 200g Pouch",
                "hsn": "21069099",
                "batch_lot": "B-2026-1122-01",
                "quantity": 360,
                "uom": "PKT",
                "rate": "38.50",
                "taxable_value": "13,860.00",
                "cgst_rate": "2.5%",
                "cgst_amount": "346.50",
                "sgst_rate": "2.5%",
                "sgst_amount": "346.50",
                "total": "14,553.00",
            },
            {
                "s_no": 2,
                "sku": "FG-MIX-200G",
                "name": "Special Madras Spicy Mixture 200g Pouch",
                "hsn": "21069099",
                "batch_lot": "B-2026-1121-02",
                "quantity": 288,
                "uom": "PKT",
                "rate": "42.00",
                "taxable_value": "12,096.00",
                "cgst_rate": "2.5%",
                "cgst_amount": "302.40",
                "sgst_rate": "2.5%",
                "sgst_amount": "302.40",
                "total": "12,700.80",
            },
            {
                "s_no": 3,
                "sku": "FG-PAK-150G",
                "name": "Crispy Ribbon Pakoda 150g Pouch",
                "hsn": "21069099",
                "batch_lot": "B-2026-1120-01",
                "quantity": 192,
                "uom": "PKT",
                "rate": "36.00",
                "taxable_value": "6,912.00",
                "cgst_rate": "2.5%",
                "cgst_amount": "172.80",
                "sgst_rate": "2.5%",
                "sgst_amount": "172.80",
                "total": "7,257.60",
            },
        ],
        "hsn_summary": [
            {
                "hsn": "21069099",
                "taxable_value": "32,868.00",
                "cgst_rate": "2.5%",
                "cgst_amount": "821.70",
                "sgst_rate": "2.5%",
                "sgst_amount": "821.70",
                "total_tax": "1,643.40",
            }
        ],
        "totals": {
            "total_taxable": "32,868.00",
            "total_cgst": "821.70",
            "total_sgst": "821.70",
            "total_igst": "0.00",
            "total_tax": "1,643.40",
            "round_off": "-0.40",
            "invoice_grand_total": "34,511.00",
            "amount_in_words": "INR Thirty Four Thousand Five Hundred and Eleven Only",
        },
    }


def get_transporters_preview() -> list[dict[str, Any]]:
    """
    Returns Transporter & Fleet Directory.
    """
    return [
        {
            "id": 1,
            "code": "TRN-KPN-01",
            "name": "KPN Speed Cargo Logistics",
            "contact_person": "V. Sadasivam (Operations Head)",
            "phone": "+91 94431-48291",
            "gstin": "33AABCK8842J1Z0",
            "city": "Madurai Hub",
            "fleet_size": "24 Vehicles",
            "status": "ACTIVE_EMPANELLED",
        },
        {
            "id": 2,
            "code": "TRN-VRL-02",
            "name": "VRL Logistics Intercity Division",
            "contact_person": "P. Nagarajan (Branch In-charge)",
            "phone": "+91 98420-11234",
            "gstin": "33AAACV9812L1ZM",
            "city": "Chennai Central Hub",
            "fleet_size": "80+ Fleet",
            "status": "ACTIVE_EMPANELLED",
        },
        {
            "id": 3,
            "code": "TRN-OWN-03",
            "name": "Kaveri Foods Dedicated Local Truck 1",
            "contact_person": "A. Chinnasamy (Company Driver)",
            "phone": "+91 98430-99212",
            "gstin": "Internal Fleet",
            "city": "Virudhunagar Plant",
            "fleet_size": "1 Vehicle (Eicher 14ft)",
            "status": "COMPANY_OWNED",
        },
    ]


# ==============================================================================
# F3.2 BATCH 5: FINANCE, ACCOUNTING, GST COMPLIANCE & REPORTS FIXTURES
# ==============================================================================

def get_chart_of_accounts_preview() -> list[dict[str, Any]]:
    """Standard 5-tier Chart of Accounts (COA) hierarchy for food manufacturing."""
    return [
        {
            "category": "Assets (1000s)",
            "accounts": [
                {"code": "1110", "name": "Cash on Hand (Factory Petty Cash)", "type": "Cash", "balance": "18,450.00", "debit_credit": "Dr"},
                {"code": "1120", "name": "State Bank of India (Current A/C #389201948291)", "type": "Bank", "balance": "4,12,850.00", "debit_credit": "Dr"},
                {"code": "1200", "name": "Accounts Receivable (Sundry Debtors)", "type": "Receivable", "balance": "3,48,200.00", "debit_credit": "Dr"},
                {"code": "1310", "name": "Raw Materials Inventory (Flour, Oil, Spices)", "type": "Current Asset", "balance": "5,82,400.00", "debit_credit": "Dr"},
                {"code": "1320", "name": "Packaging Materials Inventory (Pouches & Cartons)", "type": "Current Asset", "balance": "1,45,600.00", "debit_credit": "Dr"},
                {"code": "1330", "name": "Finished Goods Stock (Packed Savories)", "type": "Current Asset", "balance": "3,95,000.00", "debit_credit": "Dr"},
                {"code": "1510", "name": "Continuous Snack Fryers & Extruders", "type": "Fixed Asset", "balance": "12,50,000.00", "debit_credit": "Dr"},
            ],
        },
        {
            "category": "Liabilities (2000s)",
            "accounts": [
                {"code": "2100", "name": "Accounts Payable (Sundry Creditors)", "type": "Payable", "balance": "2,84,300.00", "debit_credit": "Cr"},
                {"code": "2210", "name": "Output CGST Payable", "type": "Tax Liability", "balance": "71,130.00", "debit_credit": "Cr"},
                {"code": "2220", "name": "Output SGST Payable", "type": "Tax Liability", "balance": "71,130.00", "debit_credit": "Cr"},
                {"code": "2310", "name": "Accrued Plant Wages", "type": "Current Liability", "balance": "1,20,000.00", "debit_credit": "Cr"},
            ],
        },
        {
            "category": "Equity (3000s)",
            "accounts": [
                {"code": "3100", "name": "Proprietor Capital Account", "type": "Equity", "balance": "20,00,000.00", "debit_credit": "Cr"},
                {"code": "3200", "name": "Retained Earnings / Operating Reserve", "type": "Equity", "balance": "6,05,940.00", "debit_credit": "Cr"},
            ],
        },
        {
            "category": "Revenue (4000s)",
            "accounts": [
                {"code": "4100", "name": "Commercial Snack Wholesale Revenue", "type": "Revenue", "balance": "28,45,200.00", "debit_credit": "Cr"},
                {"code": "4200", "name": "Scrap & Residual Oil Sale", "type": "Other Income", "balance": "24,500.00", "debit_credit": "Cr"},
            ],
        },
        {
            "category": "Expenses (5000s)",
            "accounts": [
                {"code": "5100", "name": "Raw Material Consumption (Wheat, Oil, Besan)", "type": "Direct Expense", "balance": "14,80,000.00", "debit_credit": "Dr"},
                {"code": "5200", "name": "Frying Diesel & Energy Utility", "type": "Direct Expense", "balance": "1,45,000.00", "debit_credit": "Dr"},
                {"code": "5300", "name": "Packaging Corrugation & Pouches", "type": "Direct Expense", "balance": "1,85,000.00", "debit_credit": "Dr"},
                {"code": "5400", "name": "Direct Plant Floor Wages", "type": "Direct Expense", "balance": "2,40,000.00", "debit_credit": "Dr"},
                {"code": "5500", "name": "Outbound Transporter Freight", "type": "Operating Expense", "balance": "95,400.00", "debit_credit": "Dr"},
            ],
        },
    ]


def get_general_ledger_daybook_preview() -> list[dict[str, Any]]:
    """Journal entries and daily financial transactions register."""
    return [
        {
            "id": 1,
            "voucher_no": "JV-2026-0512",
            "date": "2026-11-23",
            "voucher_type": "JOURNAL",
            "debit_account": "5100 - Raw Material Consumption",
            "credit_account": "1310 - Raw Materials Inventory",
            "amount": "45,200.00",
            "narration": "Batch B-2026-1123-01 flour and cooking oil issued to frying floor.",
            "posted_by": "accountant",
        },
        {
            "id": 2,
            "voucher_no": "RV-2026-0318",
            "date": "2026-11-23",
            "voucher_type": "RECEIPT",
            "debit_account": "1120 - SBI Current Account",
            "credit_account": "1200 - Annapoorna Supermarket (Receivable)",
            "amount": "34,511.00",
            "narration": "NEFT UTR #SBIN263278914 received against Tax Inv #INV-2026-0881.",
            "posted_by": "accountant",
        },
        {
            "id": 3,
            "voucher_no": "PV-2026-0422",
            "date": "2026-11-22",
            "voucher_type": "PAYMENT",
            "debit_account": "2100 - Sri Murugan Flour Mills (Payable)",
            "credit_account": "1120 - SBI Current Account",
            "amount": "55,125.00",
            "narration": "RTGS payment against verified Bill #PREVIEW-BILL-2026-0301.",
            "posted_by": "accountant",
        },
        {
            "id": 4,
            "voucher_no": "SV-2026-0814",
            "date": "2026-11-22",
            "voucher_type": "SALES",
            "debit_account": "1200 - Ganga Retail Chains (Receivable)",
            "credit_account": "4100 - Snack Wholesale Revenue",
            "amount": "1,18,000.00",
            "narration": "Sales Tax Invoice #INV-2026-0880 generated for Chennai shipment.",
            "posted_by": "accountant",
        },
        {
            "id": 5,
            "voucher_no": "PV-2026-0420",
            "date": "2026-11-21",
            "voucher_type": "PAYMENT",
            "debit_account": "5500 - Outbound Transporter Freight",
            "credit_account": "1110 - Factory Petty Cash",
            "amount": "4,500.00",
            "narration": "Local truck driver fuel and gate toll reimbursement.",
            "posted_by": "accountant",
        },
    ]


def get_accounts_receivable_ageing_preview() -> dict[str, Any]:
    """Customer accounts receivable ledger with 30-60-90 aging buckets."""
    return {
        "summary": {
            "total_receivable": "3,48,200.00",
            "current_0_30": "2,45,000.00",
            "aging_31_60": "72,200.00",
            "aging_61_90": "31,000.00",
            "over_90": "0.00",
        },
        "customers": [
            {
                "customer_name": "Annapoorna Supermarket (Madurai)",
                "credit_limit": "1,50,000.00",
                "total_outstanding": "34,511.00",
                "current_0_30": "34,511.00",
                "aging_31_60": "0.00",
                "aging_61_90": "0.00",
                "over_90": "0.00",
                "status": "HEALTHY",
            },
            {
                "customer_name": "Ganga Retail Chains (Chennai)",
                "credit_limit": "2,50,000.00",
                "total_outstanding": "1,82,689.00",
                "current_0_30": "1,18,000.00",
                "aging_31_60": "64,689.00",
                "aging_61_90": "0.00",
                "over_90": "0.00",
                "status": "WATCH",
            },
            {
                "customer_name": "Sri Krishna Sweets (Coimbatore)",
                "credit_limit": "1,00,000.00",
                "total_outstanding": "31,000.00",
                "current_0_30": "0.00",
                "aging_31_60": "0.00",
                "aging_61_90": "31,000.00",
                "over_90": "0.00",
                "status": "PAYMENT_DUE",
            },
            {
                "customer_name": "Murugan Stores (Tirunelveli)",
                "credit_limit": "1,00,000.00",
                "total_outstanding": "1,00,000.00",
                "current_0_30": "92,489.00",
                "aging_31_60": "7,511.00",
                "aging_61_90": "0.00",
                "over_90": "0.00",
                "status": "LIMIT_REACHED",
            },
        ],
    }


def get_accounts_payable_schedule_preview() -> dict[str, Any]:
    """Vendor bills due for settlement with 3-way match validation."""
    return {
        "summary": {
            "total_payable": "2,84,300.00",
            "due_this_week": "69,875.00",
            "due_this_month": "2,14,425.00",
            "disputed_hold": "14,750.00",
        },
        "vendors": [
            {
                "supplier_name": "Sri Murugan Modern Rice & Flour Mills",
                "bill_number": "PREVIEW-BILL-2026-0301",
                "bill_date": "2026-11-22",
                "due_date": "2026-12-07",
                "amount": "55,125.00",
                "match_status": "MATCHED",
                "approval_status": "APPROVED_FOR_PAYMENT",
            },
            {
                "supplier_name": "Salem Groundnut Oil Processors",
                "bill_number": "PREVIEW-BILL-2026-0298",
                "bill_date": "2026-11-16",
                "due_date": "2026-11-30",
                "amount": "1,14,425.00",
                "match_status": "MATCHED",
                "approval_status": "APPROVED_FOR_PAYMENT",
            },
            {
                "supplier_name": "Kaveri Packaging Solutions",
                "bill_number": "PREVIEW-BILL-2026-0302",
                "bill_date": "2026-11-22",
                "due_date": "2026-12-22",
                "amount": "14,750.00",
                "match_status": "PENDING_QC_HOLD",
                "approval_status": "ON_HOLD",
            },
            {
                "supplier_name": "Universal Spice Traders (Madurai)",
                "bill_number": "PREVIEW-BILL-2026-0289",
                "bill_date": "2026-11-10",
                "due_date": "2026-11-25",
                "amount": "1,00,000.00",
                "match_status": "MATCHED",
                "approval_status": "APPROVED_FOR_PAYMENT",
            },
        ],
    }


def get_payment_vouchers_preview() -> list[dict[str, Any]]:
    """Cash and bank payment/receipt vouchers."""
    return [
        {
            "id": 1,
            "voucher_no": "PAY-2026-0182",
            "date": "2026-11-23",
            "type": "PAYMENT",
            "mode": "RTGS",
            "counterparty": "Sri Murugan Modern Rice & Flour Mills",
            "amount": "55,125.00",
            "reference_utr": "SBINR5202611239921",
            "account": "SBI Current A/C #389201948291",
            "status": "CLEARED",
        },
        {
            "id": 2,
            "voucher_no": "REC-2026-0245",
            "date": "2026-11-23",
            "type": "RECEIPT",
            "mode": "NEFT",
            "counterparty": "Annapoorna Supermarket",
            "amount": "34,511.00",
            "reference_utr": "HDFCN202611238841",
            "account": "SBI Current A/C #389201948291",
            "status": "CLEARED",
        },
        {
            "id": 3,
            "voucher_no": "PAY-2026-0181",
            "date": "2026-11-21",
            "type": "PAYMENT",
            "mode": "CASH",
            "counterparty": "Local Transporter Toll & Loading",
            "amount": "4,500.00",
            "reference_utr": "PETTY-VOUCHER-49",
            "account": "Factory Petty Cash",
            "status": "CLEARED",
        },
    ]


def get_bank_reconciliation_preview() -> dict[str, Any]:
    """Bank statement vs general ledger balance reconciliation."""
    return {
        "account_name": "State Bank of India (Virudhunagar Industrial Complex)",
        "account_number": "389201948291",
        "statement_date": "2026-11-23",
        "statement_balance": "4,35,550.00",
        "book_balance": "4,12,850.00",
        "uncredited_receipts": "65,200.00",
        "unpresented_cheques": "42,500.00",
        "reconciled_balance": "4,35,550.00",
        "variance": "0.00",
        "statement_entries": [
            {"date": "2026-11-23", "description": "NEFT CR - Annapoorna Supermarket", "amount": "34,511.00", "type": "CR", "matched": True},
            {"date": "2026-11-22", "description": "RTGS DR - Sri Murugan Mills", "amount": "55,125.00", "type": "DR", "matched": True},
            {"date": "2026-11-21", "description": "ACH DR - Factory Electricity TNEB", "amount": "28,400.00", "type": "DR", "matched": True},
        ],
    }


def get_gst_dashboard_metrics_preview() -> dict[str, Any]:
    """GST monthly compliance metrics and liability calculation."""
    return {
        "period": "November 2026",
        "gstin": "33AAAAK1234A1Z5",
        "gross_turnover": "28,45,200.00",
        "output_cgst": "71,130.00",
        "output_sgst": "71,130.00",
        "total_output_tax": "1,42,260.00",
        "input_credit_cgst": "58,400.00",
        "input_credit_sgst": "58,400.00",
        "total_itc_available": "1,16,800.00",
        "net_payable_cgst": "12,730.00",
        "net_payable_sgst": "12,730.00",
        "net_cash_liability": "25,460.00",
        "gstr1_status": "READY_FOR_FILING",
        "gstr1_due_date": "2026-12-11",
        "gstr3b_status": "DRAFT_CALCULATED",
        "gstr3b_due_date": "2026-12-20",
    }


def get_gstr1_summary_preview() -> dict[str, Any]:
    """GSTR-1 Outward Supply Return structure."""
    return {
        "period": "November 2026",
        "filing_mode": "MONTHLY_RETURN",
        "tables": [
            {
                "table_no": "4A, 4B, 4C, 6B, 6C",
                "name": "B2B Taxable Invoices",
                "count": 42,
                "taxable_value": "24,80,000.00",
                "cgst": "62,000.00",
                "sgst": "62,000.00",
                "igst": "0.00",
                "total_tax": "1,24,000.00",
            },
            {
                "table_no": "7",
                "name": "B2C (Others) Small Supplies",
                "count": 15,
                "taxable_value": "3,65,200.00",
                "cgst": "9,130.00",
                "sgst": "9,130.00",
                "igst": "0.00",
                "total_tax": "18,260.00",
            },
            {
                "table_no": "12",
                "name": "HSN Summary of Outward Supplies (21069099)",
                "count": 57,
                "taxable_value": "28,45,200.00",
                "cgst": "71,130.00",
                "sgst": "71,130.00",
                "igst": "0.00",
                "total_tax": "1,42,260.00",
            },
            {
                "table_no": "13",
                "name": "Documents Issued (Tax Invoices: 0840-0896)",
                "count": 57,
                "taxable_value": "28,45,200.00",
                "cgst": "71,130.00",
                "sgst": "71,130.00",
                "igst": "0.00",
                "total_tax": "1,42,260.00",
            },
        ],
    }


def get_gstr3b_worksheet_preview() -> dict[str, Any]:
    """GSTR-3B monthly tax computation and payment schedule."""
    return {
        "period": "November 2026",
        "sections": [
            {
                "section": "3.1 (a)",
                "description": "Outward taxable supplies (other than zero rated, nil rated and exempted)",
                "taxable": "28,45,200.00",
                "igst": "0.00",
                "cgst": "71,130.00",
                "sgst": "71,130.00",
            },
            {
                "section": "4 (A) (5)",
                "description": "All other Input Tax Credit (ITC) from inward suppliers",
                "taxable": "23,36,000.00",
                "igst": "0.00",
                "cgst": "58,400.00",
                "sgst": "58,400.00",
            },
            {
                "section": "5.1",
                "description": "Interest and Late Fee Payable",
                "taxable": "0.00",
                "igst": "0.00",
                "cgst": "0.00",
                "sgst": "0.00",
            },
            {
                "section": "6.1",
                "description": "Net Tax Paid in Cash through Challan (PMT-06)",
                "taxable": "N/A",
                "igst": "0.00",
                "cgst": "12,730.00",
                "sgst": "12,730.00",
            },
        ],
    }


def get_eway_bills_preview() -> list[dict[str, Any]]:
    """E-Way Bill register for intercity and intrastate goods movement."""
    return [
        {
            "id": 1,
            "eway_bill_no": "111829104829",
            "eway_date": "2026-11-23 10:15 AM",
            "valid_until": "2026-11-24 11:59 PM",
            "invoice_ref": "INV-2026-0881",
            "customer_name": "Annapoorna Supermarket (Madurai)",
            "vehicle_no": "TN-59-BZ-4819",
            "distance_km": "58 km",
            "status": "ACTIVE_VALID",
        },
        {
            "id": 2,
            "eway_bill_no": "111829104830",
            "eway_date": "2026-11-22 04:30 PM",
            "valid_until": "2026-11-24 11:59 PM",
            "invoice_ref": "INV-2026-0880",
            "customer_name": "Ganga Retail Chains (Chennai)",
            "vehicle_no": "TN-72-AB-4512",
            "distance_km": "495 km",
            "status": "IN_TRANSIT",
        },
        {
            "id": 3,
            "eway_bill_no": "111829104812",
            "eway_date": "2026-11-21 09:00 AM",
            "valid_until": "2026-11-22 11:59 PM",
            "invoice_ref": "INV-2026-0879",
            "customer_name": "Sri Krishna Sweets (Coimbatore)",
            "vehicle_no": "TN-58-Y-2940",
            "distance_km": "210 km",
            "status": "DELIVERED_CLOSED",
        },
    ]


def get_einvoice_register_preview() -> list[dict[str, Any]]:
    """NIC E-Invoice portal IRN generation and signed QR code register."""
    return [
        {
            "id": 1,
            "invoice_number": "INV-2026-0881",
            "invoice_date": "2026-11-23",
            "customer": "Annapoorna Supermarket",
            "gstin": "33AABCA4589F1Z2",
            "irn": "a1b2c3d4e5f67890123456789abcdef0123456789abcdef0123456789abcdef0",
            "ack_no": "112345678901234",
            "ack_date": "2026-11-23 11:32:00",
            "qr_status": "SIGNED_QR_VERIFIED",
            "status": "ACTIVE",
        },
        {
            "id": 2,
            "invoice_number": "INV-2026-0880",
            "invoice_date": "2026-11-22",
            "customer": "Ganga Retail Chains",
            "gstin": "33AABCG1290K1Z8",
            "irn": "b2c3d4e5f67890123456789abcdef0123456789abcdef0123456789abcdef01",
            "ack_no": "112345678901235",
            "ack_date": "2026-11-22 17:10:00",
            "qr_status": "SIGNED_QR_VERIFIED",
            "status": "ACTIVE",
        },
        {
            "id": 3,
            "invoice_number": "INV-2026-0879",
            "invoice_date": "2026-11-21",
            "customer": "Sri Krishna Sweets",
            "gstin": "33AAECB9941L1Z4",
            "irn": "c3d4e5f67890123456789abcdef0123456789abcdef0123456789abcdef012",
            "ack_no": "112345678901236",
            "ack_date": "2026-11-21 12:45:00",
            "qr_status": "SIGNED_QR_VERIFIED",
            "status": "ACTIVE",
        },
    ]


def get_reports_directory_preview() -> list[dict[str, Any]]:
    """Centralized business intelligence and audit reporting directory."""
    return [
        {
            "category": "Sales & Commercial Analytics",
            "reports": [
                {
                    "title": "Sales Volume & Revenue by SKU",
                    "code": "REP-SALES-01",
                    "route": "reports:sales_by_sku",
                    "description": "Comprehensive product-wise breakdown of carton volumes, wholesale realizations, and gross margins.",
                    "icon": "chart-bar",
                },
            ],
        },
        {
            "category": "Inventory & Supply Chain Analytics",
            "reports": [
                {
                    "title": "FIFO Stock Ageing & Expiry Analysis",
                    "code": "REP-STOCK-02",
                    "route": "reports:stock_ageing",
                    "description": "Warehouse and batch-lot age distribution (0-30, 31-60, 61-90, >90 days) with shelf life warnings.",
                    "icon": "clock",
                },
            ],
        },
        {
            "category": "Manufacturing & Plant Analytics",
            "reports": [
                {
                    "title": "Production Yield & Scrap Variance",
                    "code": "REP-MFG-03",
                    "route": "reports:production_yield",
                    "description": "Comparison of theoretical recipe yield against actual output with moisture loss and scrap tracking.",
                    "icon": "scale",
                },
            ],
        },
        {
            "category": "Financial & Executive Performance",
            "reports": [
                {
                    "title": "Operational P&L & Contribution Margin",
                    "code": "REP-FIN-04",
                    "route": "reports:financial_summary",
                    "description": "Executive profit & loss statement highlighting Cost of Goods Sold (COGS) and EBITDA margins.",
                    "icon": "currency-rupee",
                },
            ],
        },
        {
            "category": "Security, Governance & Compliance",
            "reports": [
                {
                    "title": "Security & Transaction Audit Trail",
                    "code": "REP-AUDIT-05",
                    "route": "reports:audit_trail",
                    "description": "Immutable chronological system event log capturing operator actions, role escalations, and record diffs.",
                    "icon": "shield-check",
                },
            ],
        },
    ]


def get_sales_by_sku_report_preview() -> dict[str, Any]:
    """Sales volume and revenue breakdown by finished product SKU."""
    return {
        "period": "November 2026 MTD",
        "total_volume_cartons": 524,
        "total_revenue_inr": "28,45,200.00",
        "overall_margin_percent": "31.8%",
        "items": [
            {
                "sku": "FG-MRK-200G",
                "name": "Traditional Butter Murukku 200g Pouch",
                "category": "Savories",
                "boxes_sold": 220,
                "pouches_sold": 5280,
                "rate": "38.50",
                "net_revenue_inr": "2,03,280.00",
                "cost_inr": "1,34,165.00",
                "margin_percent": "34.0%",
            },
            {
                "sku": "FG-MIX-200G",
                "name": "Special Madras Spicy Mixture 200g Pouch",
                "category": "Mixtures",
                "boxes_sold": 180,
                "pouches_sold": 4320,
                "rate": "42.00",
                "net_revenue_inr": "1,81,440.00",
                "cost_inr": "1,25,193.00",
                "margin_percent": "31.0%",
            },
            {
                "sku": "FG-PAK-150G",
                "name": "Crispy Ribbon Pakoda 150g Pouch",
                "category": "Savories",
                "boxes_sold": 84,
                "pouches_sold": 2016,
                "rate": "36.00",
                "net_revenue_inr": "72,576.00",
                "cost_inr": "50,803.00",
                "margin_percent": "30.0%",
            },
            {
                "sku": "FG-THK-100G",
                "name": "Authentic Thattai Crunchies 100g Pouch",
                "category": "Crisps",
                "boxes_sold": 40,
                "pouches_sold": 1200,
                "rate": "28.00",
                "net_revenue_inr": "33,600.00",
                "cost_inr": "23,184.00",
                "margin_percent": "31.0%",
            },
        ],
    }


def get_stock_ageing_report_preview() -> dict[str, Any]:
    """Inventory aging analysis with FIFO lots and shelf life warnings."""
    return {
        "as_of_date": "2026-11-23",
        "total_valuation_inr": "11,23,000.00",
        "critical_age_count": 1,
        "items": [
            {
                "warehouse": "Central Finished Goods Depot",
                "sku": "FG-MRK-200G",
                "product_name": "Traditional Butter Murukku 200g",
                "batch_lot": "B-2026-1122-01",
                "mfg_date": "2026-11-22",
                "expiry_date": "2027-05-21",
                "quantity": "360 PKT",
                "valuation_inr": "13,860.00",
                "age_days": 1,
                "age_bucket": "0-30 Days",
                "shelf_life_status": "FRESH",
            },
            {
                "warehouse": "Central Finished Goods Depot",
                "sku": "FG-MIX-200G",
                "product_name": "Special Madras Spicy Mixture 200g",
                "batch_lot": "B-2026-1121-02",
                "mfg_date": "2026-11-21",
                "expiry_date": "2027-05-20",
                "quantity": "288 PKT",
                "valuation_inr": "12,096.00",
                "age_days": 2,
                "age_bucket": "0-30 Days",
                "shelf_life_status": "FRESH",
            },
            {
                "warehouse": "Raw Flour & Grains Store",
                "sku": "RM-WHT-001",
                "product_name": "Premium Milling Wheat / Atta",
                "batch_lot": "MFL-WHT-992",
                "mfg_date": "2026-10-15",
                "expiry_date": "2027-04-15",
                "quantity": "1,500.00 KG",
                "valuation_inr": "52,500.00",
                "age_days": 39,
                "age_bucket": "31-60 Days",
                "shelf_life_status": "GOOD",
            },
            {
                "warehouse": "Edible Oils Depot",
                "sku": "RM-OIL-002",
                "product_name": "Filtered Groundnut Oil",
                "batch_lot": "SOP-OIL-4412",
                "mfg_date": "2026-09-10",
                "expiry_date": "2027-03-10",
                "quantity": "800.00 L",
                "valuation_inr": "1,14,400.00",
                "age_days": 74,
                "age_bucket": "61-90 Days",
                "shelf_life_status": "ATTENTION",
            },
        ],
    }


def get_production_yield_variance_report_preview() -> dict[str, Any]:
    """Manufacturing recipe standard vs actual yield analysis."""
    return {
        "period": "November 2026 MTD",
        "total_batches_analyzed": 18,
        "avg_yield_percent": "94.6%",
        "runs": [
            {
                "run_id": "RUN-2026-0501",
                "recipe": "Standard Butter Murukku Recipe",
                "date": "2026-11-22",
                "input_kg": "120.00",
                "expected_output_kg": "114.00",
                "actual_output_kg": "111.60",
                "yield_percent": "93.0%",
                "scrap_loss_percent": "7.0%",
                "variance": "-2.40 kg",
                "status": "WITHIN_TOLERANCE",
            },
            {
                "run_id": "RUN-2026-0498",
                "recipe": "Special Madras Spicy Mixture Recipe",
                "date": "2026-11-21",
                "input_kg": "250.00",
                "expected_output_kg": "242.50",
                "actual_output_kg": "241.00",
                "yield_percent": "96.4%",
                "scrap_loss_percent": "3.6%",
                "variance": "-1.50 kg",
                "status": "EXCELLENT",
            },
            {
                "run_id": "RUN-2026-0495",
                "recipe": "Crispy Ribbon Pakoda Recipe",
                "date": "2026-11-20",
                "input_kg": "80.00",
                "expected_output_kg": "76.80",
                "actual_output_kg": "73.20",
                "yield_percent": "91.5%",
                "scrap_loss_percent": "8.5%",
                "variance": "-3.60 kg",
                "status": "SCRAP_ALERT",
            },
        ],
    }


def get_financial_profit_loss_preview() -> dict[str, Any]:
    """Executive operational P&L and EBITDA contribution margin."""
    return {
        "period": "November 2026 MTD (As of 23-Nov-2026)",
        "gross_revenue": "28,45,200.00",
        "cogs": {
            "raw_materials": "14,80,000.00",
            "frying_energy_diesel": "1,45,000.00",
            "packaging_supplies": "1,85,000.00",
            "direct_plant_labor": "2,40,000.00",
            "total_cogs": "20,50,000.00",
        },
        "gross_profit": "7,95,200.00",
        "gross_margin_percent": "27.9%",
        "operating_expenses": {
            "transporter_logistics": "95,400.00",
            "plant_electricity_tneb": "28,400.00",
            "factory_administration": "45,000.00",
            "depreciation_equipment": "20,460.00",
            "total_opex": "1,89,260.00",
        },
        "operating_ebitda": "6,05,940.00",
        "ebitda_margin_percent": "21.3%",
    }


def get_audit_trail_preview() -> list[dict[str, Any]]:
    """Immutable system security, authentication, and transaction audit log."""
    return [
        {
            "id": 1,
            "timestamp": "2026-11-23 11:32:15",
            "username": "admin_desk",
            "role": "admin_desk",
            "ip_address": "192.168.1.104",
            "module": "Dispatch",
            "action": "CREATE",
            "target": "Delivery Challan PREVIEW-DC-2026-0210",
            "details": "Generated outward gate pass and vehicle assignment TN-59-BZ-4819.",
        },
        {
            "id": 2,
            "timestamp": "2026-11-23 11:05:42",
            "username": "production",
            "role": "production",
            "ip_address": "192.168.1.112",
            "module": "Dispatch",
            "action": "UPDATE",
            "target": "Carton CARTON-MRK-20261122-0012",
            "details": "Barcode verified at loading dock Bay 2.",
        },
        {
            "id": 3,
            "timestamp": "2026-11-23 09:40:18",
            "username": "owner_user",
            "role": "owner",
            "ip_address": "192.168.1.101",
            "module": "Sales",
            "action": "APPROVE",
            "target": "Sales Order PREVIEW-SO-2026-0412",
            "details": "Approved credit exposure of INR 34,511.00 for Annapoorna Supermarket.",
        },
        {
            "id": 4,
            "timestamp": "2026-11-22 17:15:02",
            "username": "accountant",
            "role": "accountant",
            "ip_address": "192.168.1.108",
            "module": "Finance",
            "action": "CREATE",
            "target": "Journal Voucher JV-2026-0512",
            "details": "Raw material consumption posted to general ledger.",
        },
        {
            "id": 5,
            "timestamp": "2026-11-22 08:30:10",
            "username": "owner_user",
            "role": "owner",
            "ip_address": "192.168.1.101",
            "module": "Auth",
            "action": "AUTH_SUCCESS",
            "target": "Session awncje51621ruzrbx22mqx1fqz2cn59d",
            "details": "Authenticated via 2FA session verification.",
        },
    ]


# ==============================================================================
# F3.2 BATCH 6 PREVIEW FIXTURES: HR, LABOR, USERS & SETTINGS
# ==============================================================================


def get_hr_dashboard_preview() -> dict[str, Any]:
    """Summary metrics for factory labor, attendance, and shift schedules."""
    return {
        "is_preview": True,
        "indicator_label": "Preview Contract Mode — Verified F3.2 Batch 6 Schema (Zero Database Mutation)",
        "total_workforce": 48,
        "active_on_shift": 34,
        "on_leave": 4,
        "absent": 2,
        "contract_labor_today": 8,
        "monthly_payroll_estimate": "6,85,000.00",
        "attendance_rate": "94.4%",
        "safety_incident_free_days": 184,
        "upcoming_shifts": [
            {"shift": "Morning Shift A", "time": "06:00 - 14:00", "supervisor": "K. Murugan", "headcount": 18, "status": "In Progress"},
            {"shift": "General Shift G", "time": "09:00 - 17:30", "supervisor": "S. Ramachandran", "headcount": 12, "status": "Scheduled"},
            {"shift": "Evening Shift B", "time": "14:00 - 22:00", "supervisor": "P. Venkatesh", "headcount": 14, "status": "Scheduled"},
        ],
    }


def get_employees_directory_preview() -> list[dict[str, Any]]:
    """Complete employee and plant staff directory."""
    return [
        {
            "id": 1,
            "emp_code": "KAV-EMP-001",
            "name": "K. Murugan",
            "designation": "Plant Supervisor",
            "department": "Production",
            "employment_type": "Permanent",
            "date_of_joining": "2021-04-15",
            "phone": "+91 98401 22334",
            "email": "murugan.k@kaverifoods.com",
            "status": "Active",
            "daily_wage_inr": "1,200.00",
        },
        {
            "id": 2,
            "emp_code": "KAV-EMP-002",
            "name": "R. Selvam",
            "designation": "Master Fryer Operator",
            "department": "Production",
            "employment_type": "Permanent",
            "date_of_joining": "2022-01-10",
            "phone": "+91 97890 44556",
            "email": "selvam.r@kaverifoods.com",
            "status": "Active",
            "daily_wage_inr": "950.00",
        },
        {
            "id": 3,
            "emp_code": "KAV-EMP-003",
            "name": "M. Kavitha",
            "designation": "Quality Control Chemist",
            "department": "Quality Assurance",
            "employment_type": "Permanent",
            "date_of_joining": "2022-08-01",
            "phone": "+91 94441 55667",
            "email": "kavitha.m@kaverifoods.com",
            "status": "Active",
            "daily_wage_inr": "1,100.00",
        },
        {
            "id": 4,
            "emp_code": "KAV-EMP-004",
            "name": "S. Ramachandran",
            "designation": "Warehouse & Dispatch Officer",
            "department": "Logistics",
            "employment_type": "Permanent",
            "date_of_joining": "2023-03-20",
            "phone": "+91 98840 66778",
            "email": "ramachandran.s@kaverifoods.com",
            "status": "Active",
            "daily_wage_inr": "1,050.00",
        },
        {
            "id": 5,
            "emp_code": "KAV-EMP-005",
            "name": "P. Venkatesh",
            "designation": "Extruder Line Operator",
            "department": "Production",
            "employment_type": "Contract",
            "date_of_joining": "2023-11-05",
            "phone": "+91 96001 77889",
            "email": "venkatesh.p@kaverifoods.com",
            "status": "Active",
            "daily_wage_inr": "750.00",
        },
        {
            "id": 6,
            "emp_code": "KAV-EMP-006",
            "name": "T. Anitha",
            "designation": "Primary Packing Operator",
            "department": "Packaging",
            "employment_type": "Contract",
            "date_of_joining": "2024-02-15",
            "phone": "+91 97910 88990",
            "email": "anitha.t@kaverifoods.com",
            "status": "Active",
            "daily_wage_inr": "650.00",
        },
    ]


def get_shift_attendance_preview() -> list[dict[str, Any]]:
    """Shift-wise daily attendance roll call register."""
    return [
        {
            "id": 1,
            "emp_code": "KAV-EMP-001",
            "name": "K. Murugan",
            "shift": "Shift A (06:00 - 14:00)",
            "punch_in": "05:52",
            "punch_out": "--:--",
            "overtime_hours": "0.0",
            "status": "Present",
            "device": "Biometric Bay 1",
        },
        {
            "id": 2,
            "emp_code": "KAV-EMP-002",
            "name": "R. Selvam",
            "shift": "Shift A (06:00 - 14:00)",
            "punch_in": "05:48",
            "punch_out": "--:--",
            "overtime_hours": "0.5",
            "status": "Present",
            "device": "Biometric Bay 1",
        },
        {
            "id": 3,
            "emp_code": "KAV-EMP-003",
            "name": "M. Kavitha",
            "shift": "General Shift (09:00 - 17:30)",
            "punch_in": "08:55",
            "punch_out": "--:--",
            "overtime_hours": "0.0",
            "status": "Present",
            "device": "Lab Tablet T-02",
        },
        {
            "id": 4,
            "emp_code": "KAV-EMP-004",
            "name": "S. Ramachandran",
            "shift": "General Shift (09:00 - 17:30)",
            "punch_in": "09:02",
            "punch_out": "--:--",
            "overtime_hours": "0.0",
            "status": "Present",
            "device": "Admin Portal AP-1",
        },
        {
            "id": 5,
            "emp_code": "KAV-EMP-005",
            "name": "P. Venkatesh",
            "shift": "Shift B (14:00 - 22:00)",
            "punch_in": "--:--",
            "punch_out": "--:--",
            "overtime_hours": "0.0",
            "status": "Scheduled",
            "device": "--",
        },
        {
            "id": 6,
            "emp_code": "KAV-EMP-006",
            "name": "T. Anitha",
            "shift": "Shift A (06:00 - 14:00)",
            "punch_in": "--:--",
            "punch_out": "--:--",
            "overtime_hours": "0.0",
            "status": "Leave (Medical)",
            "device": "--",
        },
    ]


def get_factory_payroll_preview() -> list[dict[str, Any]]:
    """Monthly salary and wage disbursement sheet."""
    return [
        {
            "id": 1,
            "emp_code": "KAV-EMP-001",
            "name": "K. Murugan",
            "days_payable": 26,
            "basic_salary": "28,000.00",
            "hra_allowance": "8,000.00",
            "overtime_pay": "2,400.00",
            "gross_wages": "38,400.00",
            "pf_deduction": "1,800.00",
            "esi_deduction": "288.00",
            "net_payable": "36,312.00",
            "payment_status": "Processed",
        },
        {
            "id": 2,
            "emp_code": "KAV-EMP-002",
            "name": "R. Selvam",
            "days_payable": 26,
            "basic_salary": "22,000.00",
            "hra_allowance": "6,000.00",
            "overtime_pay": "3,150.00",
            "gross_wages": "31,150.00",
            "pf_deduction": "1,800.00",
            "esi_deduction": "233.00",
            "net_payable": "29,117.00",
            "payment_status": "Processed",
        },
        {
            "id": 3,
            "emp_code": "KAV-EMP-003",
            "name": "M. Kavitha",
            "days_payable": 25,
            "basic_salary": "25,000.00",
            "hra_allowance": "7,500.00",
            "overtime_pay": "0.00",
            "gross_wages": "32,500.00",
            "pf_deduction": "1,800.00",
            "esi_deduction": "244.00",
            "net_payable": "30,456.00",
            "payment_status": "Processed",
        },
        {
            "id": 4,
            "emp_code": "KAV-EMP-004",
            "name": "S. Ramachandran",
            "days_payable": 26,
            "basic_salary": "24,000.00",
            "hra_allowance": "7,000.00",
            "overtime_pay": "1,200.00",
            "gross_wages": "32,200.00",
            "pf_deduction": "1,800.00",
            "esi_deduction": "241.00",
            "net_payable": "30,159.00",
            "payment_status": "Processed",
        },
        {
            "id": 5,
            "emp_code": "KAV-EMP-005",
            "name": "P. Venkatesh",
            "days_payable": 24,
            "basic_salary": "18,000.00",
            "hra_allowance": "3,000.00",
            "overtime_pay": "1,500.00",
            "gross_wages": "22,500.00",
            "pf_deduction": "0.00",
            "esi_deduction": "169.00",
            "net_payable": "22,331.00",
            "payment_status": "Pending Verification",
        },
    ]


def get_shift_roster_preview() -> list[dict[str, Any]]:
    """Shift timetable and plant operator allocation."""
    return [
        {
            "shift_id": "SHIFT-A",
            "name": "Morning Processing Shift",
            "timing": "06:00 AM - 02:00 PM",
            "break_time": "09:30 AM (30 mins) + 12:00 PM (15 mins)",
            "supervisor": "K. Murugan",
            "line_1_operators": 6,
            "line_2_operators": 5,
            "packers": 7,
            "qc_inspector": "M. Kavitha",
            "status": "Active Now",
        },
        {
            "shift_id": "SHIFT-B",
            "name": "Evening Extrusion & Fryer Shift",
            "timing": "02:00 PM - 10:00 PM",
            "break_time": "05:30 PM (30 mins) + 08:00 PM (15 mins)",
            "supervisor": "P. Venkatesh",
            "line_1_operators": 5,
            "line_2_operators": 4,
            "packers": 5,
            "qc_inspector": "S. Geetha",
            "status": "Upcoming",
        },
        {
            "shift_id": "SHIFT-N",
            "name": "Night Sanitation & CIP Maintenance",
            "timing": "10:00 PM - 06:00 AM",
            "break_time": "02:00 AM (30 mins)",
            "supervisor": "A. Rajendran",
            "line_1_operators": 2,
            "line_2_operators": 2,
            "packers": 0,
            "qc_inspector": "--",
            "status": "Scheduled",
        },
    ]


def get_contract_labor_preview() -> list[dict[str, Any]]:
    """Third-party contractor and daily wage labor tracking."""
    return [
        {
            "contractor_id": "CTR-01",
            "contractor_name": "Sri Lakshmi Manpower Services",
            "supervisor_contact": "+91 94432 11002",
            "workers_deployed": 14,
            "shift": "Shift A",
            "rate_per_day": "550.00",
            "daily_liability": "7,700.00",
            "gstin": "33AAACL1234F1Z8",
            "verification_status": "KYC Verified",
        },
        {
            "contractor_id": "CTR-02",
            "contractor_name": "Maruthi Packing Contractors",
            "supervisor_contact": "+91 98421 99881",
            "workers_deployed": 8,
            "shift": "Shift B",
            "rate_per_day": "520.00",
            "daily_liability": "4,160.00",
            "gstin": "33BBBPK5678M1ZQ",
            "verification_status": "KYC Verified",
        },
    ]


def get_users_directory_preview() -> list[dict[str, Any]]:
    """User account directory with roles, authentication status, and last login."""
    return [
        {
            "id": 1,
            "username": "owner",
            "full_name": "K. S. Narayanan (Owner & MD)",
            "email": "owner@kaverifoods.com",
            "role": "owner",
            "role_display": "Managing Director / Owner",
            "is_active": True,
            "mfa_enabled": True,
            "last_login": "2026-11-23 11:30:00",
            "department": "Executive Management",
        },
        {
            "id": 2,
            "username": "admin_user",
            "full_name": "R. Soundararajan (Admin Desk)",
            "email": "admin@kaverifoods.com",
            "role": "admin_desk",
            "role_display": "Admin Desk & Compliance Officer",
            "is_active": True,
            "mfa_enabled": True,
            "last_login": "2026-11-23 11:15:20",
            "department": "Plant Administration",
        },
        {
            "id": 3,
            "username": "accountant",
            "full_name": "S. Vasanth (Chief Accountant)",
            "email": "accounts@kaverifoods.com",
            "role": "accountant",
            "role_display": "Financial Controller & Tax Auditor",
            "is_active": True,
            "mfa_enabled": True,
            "last_login": "2026-11-23 10:45:12",
            "department": "Finance & Taxation",
        },
        {
            "id": 4,
            "username": "production",
            "full_name": "K. Murugan (Plant Supervisor)",
            "email": "production@kaverifoods.com",
            "role": "production",
            "role_display": "Plant Supervisor & Head Brewer/Fryer",
            "is_active": True,
            "mfa_enabled": False,
            "last_login": "2026-11-23 06:12:05",
            "department": "Manufacturing Operations",
        },
        {
            "id": 5,
            "username": "salesman_a",
            "full_name": "M. Karthik (Senior Sales Officer)",
            "email": "sales_a@kaverifoods.com",
            "role": "salesman",
            "role_display": "Sales Executive (Madurai Central Beat)",
            "is_active": True,
            "mfa_enabled": False,
            "last_login": "2026-11-23 08:50:44",
            "department": "Commercial Sales",
        },
        {
            "id": 6,
            "username": "salesman_b",
            "full_name": "V. Dhandapani (Sales Officer)",
            "email": "sales_b@kaverifoods.com",
            "role": "salesman",
            "role_display": "Sales Executive (Theni Outer Beat)",
            "is_active": True,
            "mfa_enabled": False,
            "last_login": "2026-11-22 18:22:10",
            "department": "Commercial Sales",
        },
    ]


def get_rbac_matrix_preview() -> list[dict[str, Any]]:
    """Granular Role-Based Access Control matrix across all ERP modules."""
    return [
        {
            "module": "1. Executive Dashboard",
            "scope": "/dashboard/executive/",
            "owner": "Full Access",
            "admin_desk": "No Access",
            "production": "No Access",
            "accountant": "No Access",
            "salesman": "No Access",
        },
        {
            "module": "2. Master Data",
            "scope": "/masters/*",
            "owner": "Full Access",
            "admin_desk": "Create / Edit / View",
            "production": "View Suppliers / BOM",
            "accountant": "View GST / Pricing",
            "salesman": "View Customers / Price Book",
        },
        {
            "module": "3. Procurement",
            "scope": "/procurement/*",
            "owner": "Full Approve / View",
            "admin_desk": "Draft PO / Create",
            "production": "Create GRN / Inspect",
            "accountant": "Match Bills / Disburse",
            "salesman": "No Access",
        },
        {
            "module": "4. Inventory",
            "scope": "/inventory/*",
            "owner": "Full Stock Valuation",
            "admin_desk": "Transfer / Locations",
            "production": "Movement Issues / Receipts",
            "accountant": "Ledger Audit & Adjustments",
            "salesman": "View Stock Availability",
        },
        {
            "module": "5. Production",
            "scope": "/production/*",
            "owner": "Full Yield & Cost Audit",
            "admin_desk": "Requisitions Only",
            "production": "Create Runs / Post Yield",
            "accountant": "BOM Costing View",
            "salesman": "No Access",
        },
        {
            "module": "6. Quality Control",
            "scope": "/qc/*",
            "owner": "Review & Override",
            "admin_desk": "Inward Sampling View",
            "production": "Perform Tests / Release",
            "accountant": "No Access",
            "salesman": "No Access",
        },
        {
            "module": "7. Sales & Orders",
            "scope": "/sales/*",
            "owner": "Approve Credit / View All",
            "admin_desk": "Approve Orders / Confirm",
            "production": "View Production Queue",
            "accountant": "Payment Tracking",
            "salesman": "Book Orders / View Catalog",
        },
        {
            "module": "8. Dispatch & Delivery",
            "scope": "/dispatch/*",
            "owner": "View All Gate Passes",
            "admin_desk": "Issue Challan / Vehicle Assign",
            "production": "Staging & Barcode Scan",
            "accountant": "Generate Tax Invoices",
            "salesman": "Delivery Status Tracking",
        },
        {
            "module": "9. Finance & Accounting",
            "scope": "/finance/*",
            "owner": "Full P&L & Banking",
            "admin_desk": "No Access",
            "production": "No Access",
            "accountant": "Vouchers / General Ledger",
            "salesman": "No Access",
        },
        {
            "module": "10. GST Compliance",
            "scope": "/gst/*",
            "owner": "Filing Authorization",
            "admin_desk": "Generate E-Way Bills",
            "production": "No Access",
            "accountant": "GSTR-1 / GSTR-3B / IRN",
            "salesman": "No Access",
        },
        {
            "module": "11. HR & Payroll",
            "scope": "/hr/*",
            "owner": "Approve Payroll & Salaries",
            "admin_desk": "Roll Call / Contractor Log",
            "production": "Shift Attendance Check",
            "accountant": "Salary Disbursement",
            "salesman": "No Access",
        },
        {
            "module": "12. Reports & BI",
            "scope": "/reports/*",
            "owner": "Executive & Financial BI",
            "admin_desk": "Sales & Dispatch Reports",
            "production": "Yield & Loss Reports",
            "accountant": "Trial Balance & Tax Reports",
            "salesman": "Personal Beat Reports",
        },
        {
            "module": "13. User Management",
            "scope": "/settings/users/",
            "owner": "Full User Admin",
            "admin_desk": "View Directory",
            "production": "No Access",
            "accountant": "No Access",
            "salesman": "No Access",
        },
        {
            "module": "14. System Configuration",
            "scope": "/settings/*",
            "owner": "System Master & Backups",
            "admin_desk": "Thermal Printers Config",
            "production": "Line Printers Config",
            "accountant": "Fiscal Year Settings",
            "salesman": "No Access",
        },
    ]


def get_active_sessions_preview() -> list[dict[str, Any]]:
    """Active user sessions, IPs, devices, and security telemetry."""
    return [
        {
            "session_key": "awncje51621ruzrbx22mqx1fqz2cn59d",
            "username": "owner",
            "ip_address": "192.168.1.101",
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130.0.0.0",
            "device": "Desktop Workstation (Plant Office)",
            "login_time": "2026-11-23 08:30:10",
            "last_activity": "Just now",
            "status": "Active (Current Session)",
            "is_current": True,
        },
        {
            "session_key": "x89fja0293js92la0sl2903jskla0123",
            "username": "admin_user",
            "ip_address": "192.168.1.104",
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/129.0.0.0",
            "device": "Desktop Admin Desk Bay 1",
            "login_time": "2026-11-23 09:15:22",
            "last_activity": "4 mins ago",
            "status": "Active",
            "is_current": False,
        },
        {
            "session_key": "p019283jska0192kspwoqis920192837",
            "username": "accountant",
            "ip_address": "192.168.1.108",
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Firefox/132.0",
            "device": "Accounts Terminal Office",
            "login_time": "2026-11-23 09:45:00",
            "last_activity": "12 mins ago",
            "status": "Active",
            "is_current": False,
        },
        {
            "session_key": "k92810293jsiowq0129384jsiowq0192",
            "username": "production",
            "ip_address": "192.168.1.112",
            "user_agent": "Mozilla/5.0 (Linux; Android 14) Chrome/130.0.0 Mobile",
            "device": "Factory Floor Rugged Tablet",
            "login_time": "2026-11-23 06:05:14",
            "last_activity": "25 mins ago",
            "status": "Active",
            "is_current": False,
        },
    ]


def get_system_settings_preview() -> dict[str, Any]:
    """Company settings, plant configuration, statutory identifiers, and printer setups."""
    return {
        "is_preview": True,
        "indicator_label": "Preview Contract Mode — Verified F3.2 Batch 6 Schema (Zero Database Mutation)",
        "company": {
            "legal_name": "Kaveri Food Products Private Limited",
            "trade_name": "Kaveri Foods",
            "cin": "U15400TN2018PTC123456",
            "gstin": "33AABCK1234F1Z5",
            "pan": "AABCK1234F",
            "fssai_license": "12421008000456",
            "registered_address": "Plot No. 42-45, SIDCO Industrial Estate, Kappalur, Madurai, Tamil Nadu - 625008",
            "plant_phone": "+91 452 248 9900",
            "official_email": "compliance@kaverifoods.com",
            "fiscal_year_start": "01 April",
            "base_currency": "INR (\u20b9)",
        },
        "printers": [
            {"id": "PRN-01", "name": "Dispatch Gate Thermal 4x6", "model": "TVS LP 46 Neo", "ip": "192.168.1.201", "port": 9100, "status": "Online", "purpose": "Dispatch Stickers & Challans"},
            {"id": "PRN-02", "name": "Production Batch Barcode 2x1", "model": "Zebra ZD220", "ip": "192.168.1.202", "port": 9100, "status": "Online", "purpose": "Carton Barcode Lot Tags"},
            {"id": "PRN-03", "name": "Accounts Laser Invoice A4", "model": "HP LaserJet Pro M404dn", "ip": "192.168.1.203", "port": 9100, "status": "Online", "purpose": "B2B GST Tax Invoices"},
        ],
        "diagnostics": {
            "django_version": "5.2.19",
            "asgi_server": "Daphne 4.1.2",
            "database_engine": "PostgreSQL 16-alpine",
            "redis_cache": "Redis 7-alpine (Cluster Ready)",
            "uptime_hours": "384 hours",
            "active_db_pool": "5 / 20 connections",
            "audit_immutability": "Strict Append-Only (SHA-256 Hashed)",
        },
    }
