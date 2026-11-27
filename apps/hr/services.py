"""
Business Services & Operations for HR, Labor, Plant Workforce & Factory Payroll.
Handles employee records, attendance logging, CSV punch processing, contract labor,
and monthly payroll period locking with statutory policy compliance.
"""

import csv
from decimal import ROUND_HALF_UP, Decimal
import io
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.hr.models import AttendanceLog, ContractLaborAgency, Employee, PayrollRun

MONEY_PRECISION = Decimal("0.01")


def create_contract_labor_agency(
    agency_code: str,
    agency_name: str,
    contact_person: str,
    phone: str,
    default_daily_rate_per_worker: Decimal = Decimal("550.00"),
    gstin: str = "",
    pan: str = "",
    email: str = "",
    kyc_verified: bool = False,
) -> ContractLaborAgency:
    """
    Registers a third-party labor contractor agency.
    """
    agency = ContractLaborAgency.objects.create(
        agency_code=agency_code.strip().upper(),
        agency_name=agency_name.strip(),
        contact_person=contact_person.strip(),
        phone=phone.strip(),
        email=email.strip(),
        gstin=gstin.strip().upper(),
        pan=pan.strip().upper(),
        default_daily_rate_per_worker=default_daily_rate_per_worker,
        kyc_verified=kyc_verified,
    )
    return agency


def create_employee(
    emp_code: str,
    name: str,
    designation: str,
    department: str,
    employment_type: str,
    date_of_joining,
    user=None,
    agency: ContractLaborAgency | None = None,
    basic_salary_inr: Decimal = Decimal("0.00"),
    daily_wage_inr: Decimal = Decimal("0.00"),
    pan: str = "",
    aadhaar_masked: str = "",
    bank_account_number: str = "",
    bank_ifsc: str = "",
    phone: str = "",
    email: str = "",
) -> Employee:
    """
    Registers an employee or contract worker.
    Only administrative/supervisory staff link to a Django user account.
    """
    employee = Employee.objects.create(
        emp_code=emp_code.strip().upper(),
        user=user,
        name=name.strip(),
        designation=designation.strip(),
        department=department,
        employment_type=employment_type,
        agency=agency,
        date_of_joining=date_of_joining,
        basic_salary_inr=basic_salary_inr,
        daily_wage_inr=daily_wage_inr,
        pan=pan.strip().upper(),
        aadhaar_masked=aadhaar_masked.strip(),
        bank_account_number=bank_account_number.strip(),
        bank_ifsc=bank_ifsc.strip().upper(),
        phone=phone.strip(),
        email=email.strip(),
    )
    return employee


def record_daily_attendance(
    employee: Employee,
    date,
    shift: str = "SHIFT_A",
    punch_in=None,
    punch_out=None,
    overtime_hours: Decimal = Decimal("0.00"),
    status: str = "PRESENT",
    is_manual_override: bool = False,
    override_reason: str = "",
    overridden_by=None,
    terminal_device_id: str = "",
) -> AttendanceLog:
    """
    Records or updates daily attendance for an employee.
    Enforces uniqueness per employee per date.
    """
    log, created = AttendanceLog.objects.update_or_create(
        employee=employee,
        date=date,
        defaults={
            "shift": shift,
            "punch_in": punch_in,
            "punch_out": punch_out,
            "overtime_hours": overtime_hours,
            "status": status,
            "is_manual_override": is_manual_override,
            "override_reason": override_reason,
            "overridden_by": overridden_by,
            "terminal_device_id": terminal_device_id,
        },
    )
    return log


def import_attendance_csv(csv_content: str, authorizer) -> tuple[int, int, list[str]]:
    """
    Imports daily attendance from CSV formatted data.
    Expected CSV columns: emp_code, date, shift, punch_in, punch_out, status, overtime_hours
    Returns (success_count, error_count, error_messages).
    """
    reader = csv.DictReader(io.StringIO(csv_content))
    success_count = 0
    error_count = 0
    errors = []

    for row_num, row in enumerate(reader, start=2):
        emp_code = row.get("emp_code", "").strip()
        date_str = row.get("date", "").strip()
        if not emp_code or not date_str:
            error_count += 1
            errors.append(f"Row {row_num}: Missing emp_code or date.")
            continue

        employee = Employee.objects.filter(emp_code=emp_code).first()
        if not employee:
            error_count += 1
            errors.append(f"Row {row_num}: Employee '{emp_code}' not found.")
            continue

        try:
            from datetime import datetime
            att_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            p_in = row.get("punch_in") or None
            p_out = row.get("punch_out") or None
            ot = Decimal(row.get("overtime_hours", "0.00"))
            status = row.get("status", "PRESENT").strip().upper()
            shift = row.get("shift", "SHIFT_A").strip().upper()

            record_daily_attendance(
                employee=employee,
                date=att_date,
                shift=shift,
                punch_in=p_in,
                punch_out=p_out,
                overtime_hours=ot,
                status=status,
                is_manual_override=True,
                override_reason="CSV Batch Import",
                overridden_by=authorizer,
                terminal_device_id="CSV-IMPORT",
            )
            success_count += 1
        except Exception as e:
            error_count += 1
            errors.append(f"Row {row_num}: {str(e)}")

    return success_count, error_count, errors


@transaction.atomic
def calculate_monthly_payroll(
    employee: Employee,
    payroll_period,  # First date of month, e.g. date(2026, 11, 1)
    user,
    days_in_month: int = 30,
    hra_allowance: Decimal = Decimal("0.00"),
    overtime_wages: Decimal = Decimal("0.00"),
    pf_override: Decimal | None = None,
    esi_override: Decimal | None = None,
    tds_override: Decimal | None = None,
    remarks: str = "",
) -> PayrollRun:
    """
    Calculates monthly wages based on recorded attendance.
    Enforces duplicate prevention and period locking.
    Flags is_policy_blocked=True to clearly document pending statutory formula confirmation.
    """
    from datetime import date
    if not isinstance(payroll_period, date):
        from datetime import datetime
        payroll_period = datetime.strptime(str(payroll_period), "%Y-%m-%d").date()

    period_start = payroll_period.replace(day=1)

    # Check for existing locked run
    existing = PayrollRun.objects.filter(payroll_period=period_start, employee=employee).first()
    if existing and existing.status in ("APPROVED", "DISBURSED", "LOCKED"):
        raise ValidationError(
            f"Payroll for {employee.name} for period {period_start.strftime('%b %Y')} is already {existing.status} and locked."
        )

    # Compute payable days from AttendanceLog
    import calendar
    _, total_days = calendar.monthrange(period_start.year, period_start.month)
    period_end = period_start.replace(day=total_days)

    att_records = AttendanceLog.objects.filter(
        employee=employee,
        date__gte=period_start,
        date__lte=period_end,
    )

    present_count = att_records.filter(status="PRESENT").count()
    half_day_count = att_records.filter(status="HALF_DAY").count()
    leave_count = att_records.filter(status__in=("LEAVE_CASUAL", "LEAVE_MEDICAL", "HOLIDAY")).count()

    days_payable = Decimal(str(present_count + leave_count)) + (Decimal("0.5") * Decimal(str(half_day_count)))
    if days_payable == Decimal("0.0"):
        days_payable = Decimal(str(min(26, days_in_month)))  # Standard full month default if attendance not logged yet

    # Base wage calculation
    if employee.employment_type == "PERMANENT":
        monthly_base = employee.basic_salary_inr or Decimal("25000.00")
        basic_wages = (monthly_base * (days_payable / Decimal(str(days_in_month)))).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP)
    else:
        daily_rate = employee.daily_wage_inr or Decimal("650.00")
        basic_wages = (daily_rate * days_payable).quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP)

    gross_wages = basic_wages + hra_allowance + overtime_wages

    # Statutory deductions (Policy unconfirmed - flagged as is_policy_blocked)
    # Default estimated allowances based on preview fixtures if not overridden
    pf_deduction = pf_override if pf_override is not None else Decimal("0.00")
    esi_deduction = esi_override if esi_override is not None else Decimal("0.00")
    tds_deduction = tds_override if tds_override is not None else Decimal("0.00")

    net_payable = gross_wages - (pf_deduction + esi_deduction + tds_deduction)

    payroll_run, _ = PayrollRun.objects.update_or_create(
        payroll_period=period_start,
        employee=employee,
        defaults={
            "days_in_month": total_days,
            "days_payable": days_payable,
            "basic_wages": basic_wages,
            "hra_allowance": hra_allowance,
            "overtime_wages": overtime_wages,
            "gross_wages": gross_wages,
            "pf_deduction": pf_deduction,
            "esi_deduction": esi_deduction,
            "tds_deduction": tds_deduction,
            "net_payable": net_payable,
            "status": "DRAFT",
            "is_policy_blocked": True,
            "remarks": remarks or "Statutory PF/ESI formulas marked BLOCKED pending formal factory policy confirmation.",
        },
    )

    return payroll_run


@transaction.atomic
def approve_payroll_run(payroll_run: PayrollRun, user) -> PayrollRun:
    """
    Approves a draft payroll run (Owner / Accountant only).
    """
    run_locked = PayrollRun.objects.select_for_update().get(pk=payroll_run.pk)
    if run_locked.status in ("DISBURSED", "LOCKED"):
        return run_locked

    run_locked.status = "APPROVED"
    run_locked.approved_by = user
    run_locked.approved_at = timezone.now()
    run_locked.save()
    return run_locked


@transaction.atomic
def disburse_payroll_run(payroll_run: PayrollRun, user) -> PayrollRun:
    """
    Disburses and permanently locks an approved payroll run.
    """
    run_locked = PayrollRun.objects.select_for_update().get(pk=payroll_run.pk)
    if run_locked.status == "DRAFT":
        raise ValidationError("Cannot disburse unapproved draft payroll.")

    run_locked.status = "DISBURSED"
    run_locked.disbursed_at = timezone.now()
    run_locked.save()
    return run_locked
