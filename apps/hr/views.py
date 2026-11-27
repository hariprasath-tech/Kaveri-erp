"""
HR, Labor, Attendance & Plant Workforce Management Views for Kaveri Foods ERP.
Module 11 Implementation with Live PostgreSQL database integration and preview fallback.
"""

from django.shortcuts import render

from apps.accounts.decorators import role_required
from apps.core import fixtures
from apps.hr.adapters import (
    get_contract_labor_adapter,
    get_employees_directory_adapter,
    get_factory_payroll_adapter,
    get_hr_dashboard_adapter,
    get_shift_attendance_adapter,
)


@role_required("owner", "admin_desk")
def hr_dashboard(request):
    """Factory workforce, shift headcount, and attendance metrics."""
    metrics = get_hr_dashboard_adapter()
    return render(
        request,
        "hr/dashboard.html",
        {
            "title": "HR & Workforce Management — Kaveri Foods ERP",
            "active_nav": "hr",
            "metrics": metrics,
            "is_preview": metrics.get("is_preview", True),
        },
    )


@role_required("owner", "admin_desk")
def employee_list(request):
    """Searchable roster of permanent and contract employees."""
    employees = get_employees_directory_adapter()
    q = request.GET.get("q", "").strip().lower()
    dept = request.GET.get("department", "").strip()

    if q:
        employees = [
            e for e in employees
            if q in e["name"].lower() or q in e["emp_code"].lower() or q in e["designation"].lower()
        ]
    if dept:
        employees = [e for e in employees if e["department"] == dept]

    is_live = not (employees and employees[0].get("is_preview", False))

    return render(
        request,
        "hr/employee_list.html",
        {
            "title": "Employee Directory — Kaveri Foods ERP",
            "active_nav": "hr",
            "employees": employees,
            "query": q,
            "department": dept,
            "is_preview": not is_live,
        },
    )


@role_required("owner", "admin_desk", "production")
def attendance_register(request):
    """Daily shift roll call and biometric log."""
    records = get_shift_attendance_adapter()
    status_filter = request.GET.get("status", "").strip()
    if status_filter:
        records = [r for r in records if r["status"].lower() == status_filter.lower()]

    is_live = not (records and records[0].get("is_preview", False))

    return render(
        request,
        "hr/attendance.html",
        {
            "title": "Shift Attendance Register — Kaveri Foods ERP",
            "active_nav": "hr",
            "records": records,
            "status_filter": status_filter,
            "is_preview": not is_live,
        },
    )


@role_required("owner", "accountant")
def payroll_list(request):
    """Monthly salary calculations, PF/ESI deductions, and wage sheet."""
    payroll_records = get_factory_payroll_adapter()
    is_live = not (payroll_records and payroll_records[0].get("is_preview", False))

    return render(
        request,
        "hr/payroll_list.html",
        {
            "title": "Wages & Payroll Register — Kaveri Foods ERP",
            "active_nav": "hr",
            "payroll_records": payroll_records,
            "is_preview": not is_live,
        },
    )


@role_required("owner", "admin_desk", "production")
def shift_roster(request):
    """Daily plant shift schedule and operator staffing lines."""
    shifts = fixtures.get_shift_roster_preview()
    return render(
        request,
        "hr/shifts.html",
        {
            "title": "Shift & Roster Schedule — Kaveri Foods ERP",
            "active_nav": "hr",
            "shifts": shifts,
            "is_preview": True,
        },
    )


@role_required("owner", "admin_desk", "production")
def contract_labor_list(request):
    """Contractor agencies and daily wage labor tracking."""
    contractors = get_contract_labor_adapter()
    is_live = not (contractors and contractors[0].get("is_preview", False))

    return render(
        request,
        "hr/labor_list.html",
        {
            "title": "Plant Labor & Contractor Log — Kaveri Foods ERP",
            "active_nav": "hr",
            "contractors": contractors,
            "is_preview": not is_live,
        },
    )
