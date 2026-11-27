"""
HR, Labor, Plant Workforce & Factory Payroll Models for Kaveri Foods ERP.
Module 11: Employee Directory, Daily Attendance, Shift Rosters, Contract Labor, and Monthly Payroll.
Strictly isolates sensitive wage/banking records and enforces payroll policy constraints.
"""

from decimal import Decimal
from typing import ClassVar

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import models

User = get_user_model()


class ContractLaborAgency(models.Model):
    """
    Registered third-party manpower contractor agency providing daily wage line labor.
    """

    agency_code = models.CharField(
        max_length=32,
        unique=True,
        db_index=True,
        help_text="Unique contractor code (e.g. CTR-01).",
    )
    agency_name = models.CharField(
        max_length=128,
        help_text="Registered agency or business name.",
    )
    contact_person = models.CharField(max_length=64)
    phone = models.CharField(max_length=32)
    email = models.EmailField(blank=True)
    gstin = models.CharField(max_length=15, blank=True, help_text="Agency GSTIN.")
    pan = models.CharField(max_length=10, blank=True, help_text="Agency PAN.")
    default_daily_rate_per_worker = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("550.00"),
        help_text="Agreed daily rate per deployed worker in INR.",
    )
    kyc_verified = models.BooleanField(
        default=False,
        help_text="Statutory KYC verification status under labor regulations.",
    )
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("agency_code",)
        verbose_name = "Contract Labor Agency"
        verbose_name_plural = "Contract Labor Agencies"

    def __str__(self):
        return f"{self.agency_name} [{self.agency_code}]"

    def clean(self):
        self.agency_code = self.agency_code.strip().upper()

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Employee(models.Model):
    """
    Plant Employee and Workforce Master Record.
    Encompasses permanent staff and contract workers.
    Administrative staff link to User; shop floor workers do not require a User account.
    """

    DEPARTMENT_CHOICES: ClassVar[tuple] = (
        ("PRODUCTION", "Production"),
        ("QUALITY", "Quality Assurance"),
        ("PACKAGING", "Packaging"),
        ("LOGISTICS", "Logistics & Warehouse"),
        ("ACCOUNTS", "Accounts & Finance"),
        ("ADMIN", "Administration & HR"),
    )

    EMPLOYMENT_TYPES: ClassVar[tuple] = (
        ("PERMANENT", "Permanent Staff"),
        ("CONTRACT", "Contract Labor"),
        ("CASUAL", "Daily Wage / Casual"),
    )

    emp_code = models.CharField(
        max_length=32,
        unique=True,
        db_index=True,
        help_text="Unique employee code (e.g. KAV-EMP-001).",
    )
    user = models.OneToOneField(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="employee_profile",
        help_text="Optional linked ERP user account (for supervisors/admin/accounts).",
    )
    name = models.CharField(max_length=128, db_index=True)
    designation = models.CharField(max_length=64)
    department = models.CharField(
        max_length=32,
        choices=DEPARTMENT_CHOICES,
        default="PRODUCTION",
    )
    employment_type = models.CharField(
        max_length=20,
        choices=EMPLOYMENT_TYPES,
        default="PERMANENT",
    )
    agency = models.ForeignKey(
        ContractLaborAgency,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="workers",
        help_text="Contractor agency for contract labor.",
    )
    date_of_joining = models.DateField()
    phone = models.CharField(max_length=32, blank=True)
    email = models.EmailField(blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    # Sensitive wage and banking fields (Restricted to Owner & Accountant)
    pan = models.CharField(max_length=10, blank=True, help_text="Employee PAN.")
    aadhaar_masked = models.CharField(
        max_length=16,
        blank=True,
        help_text="Masked Aadhaar (e.g. XXXX-XXXX-1234).",
    )
    bank_account_number = models.CharField(max_length=32, blank=True)
    bank_ifsc = models.CharField(max_length=16, blank=True)
    basic_salary_inr = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Monthly basic salary in INR (for permanent staff).",
    )
    daily_wage_inr = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Daily wage rate in INR (for contract/daily workers).",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("emp_code",)
        verbose_name = "Employee"
        verbose_name_plural = "Employees"

    def __str__(self):
        return f"{self.name} [{self.emp_code}] - {self.designation}"

    def clean(self):
        self.emp_code = self.emp_code.strip().upper()
        if self.employment_type == "CONTRACT" and not self.agency:
            raise ValidationError(
                {"agency": "Contract workers must be mapped to a valid ContractLaborAgency."}
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class AttendanceLog(models.Model):
    """
    Daily Shift Attendance Roll Call & Biometric Punch Log.
    """

    SHIFT_CHOICES: ClassVar[tuple] = (
        ("SHIFT_A", "Shift A (06:00 - 14:00)"),
        ("SHIFT_B", "Shift B (14:00 - 22:00)"),
        ("SHIFT_N", "Shift N (22:00 - 06:00)"),
        ("GENERAL", "General Shift (09:00 - 17:30)"),
    )

    STATUS_CHOICES: ClassVar[tuple] = (
        ("PRESENT", "Present"),
        ("ABSENT", "Absent"),
        ("HALF_DAY", "Half Day"),
        ("LEAVE_CASUAL", "Leave (Casual)"),
        ("LEAVE_MEDICAL", "Leave (Medical)"),
        ("HOLIDAY", "Paid Holiday"),
    )

    employee = models.ForeignKey(
        Employee,
        on_delete=models.PROTECT,
        related_name="attendance_records",
    )
    date = models.DateField(db_index=True)
    shift = models.CharField(
        max_length=16,
        choices=SHIFT_CHOICES,
        default="SHIFT_A",
    )
    punch_in = models.TimeField(null=True, blank=True)
    punch_out = models.TimeField(null=True, blank=True)
    overtime_hours = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Approved overtime duration in hours.",
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PRESENT",
    )
    is_manual_override = models.BooleanField(
        default=False,
        help_text="Flag set when supervisor manually records or adjusts roll call.",
    )
    override_reason = models.CharField(max_length=255, blank=True)
    overridden_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="attendance_overrides",
    )
    terminal_device_id = models.CharField(
        max_length=64,
        blank=True,
        help_text="Biometric terminal device identifier or CSV batch identifier.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-date", "employee__name")
        verbose_name = "Attendance Log"
        verbose_name_plural = "Attendance Logs"
        constraints = [
            models.UniqueConstraint(
                fields=["employee", "date"],
                name="unique_employee_daily_attendance",
            )
        ]

    def __str__(self):
        return f"{self.employee.name} - {self.date} [{self.status}]"


class PayrollRun(models.Model):
    """
    Monthly Factory Wage Register & Period Locking.
    Guarantees period locking and duplicate payroll prevention.
    Unconfirmed statutory formulas are flagged with is_policy_blocked=True.
    """

    STATUS_CHOICES: ClassVar[tuple] = (
        ("DRAFT", "Draft"),
        ("APPROVED", "Approved"),
        ("DISBURSED", "Disbursed"),
        ("LOCKED", "Period Locked"),
    )

    payroll_period = models.DateField(
        db_index=True,
        help_text="First calendar day of the payroll month (e.g. 2026-11-01).",
    )
    employee = models.ForeignKey(
        Employee,
        on_delete=models.PROTECT,
        related_name="payroll_runs",
    )
    days_in_month = models.PositiveSmallIntegerField(default=30)
    days_payable = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        help_text="Total payable days (Present + Paid Leaves + Holidays).",
    )
    basic_wages = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Base payable wage for the period.",
    )
    hra_allowance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    overtime_wages = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    gross_wages = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Total earnings before deductions.",
    )
    pf_deduction = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Employee PF deduction (policy pending confirmation).",
    )
    esi_deduction = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Employee ESI deduction (policy pending confirmation).",
    )
    tds_deduction = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Income tax / Professional tax deduction.",
    )
    net_payable = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Final disbursement amount.",
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="DRAFT",
        db_index=True,
    )
    is_policy_blocked = models.BooleanField(
        default=True,
        help_text="True while statutory and overtime rate policies remain unconfirmed.",
    )
    approved_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="approved_payrolls",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    disbursed_at = models.DateTimeField(null=True, blank=True)
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-payroll_period", "employee__name")
        verbose_name = "Payroll Run"
        verbose_name_plural = "Payroll Runs"
        constraints = [
            models.UniqueConstraint(
                fields=["payroll_period", "employee"],
                name="unique_employee_monthly_payroll",
            )
        ]

    def __str__(self):
        return f"{self.employee.name} - {self.payroll_period.strftime('%b %Y')} [{self.status}]"

    def clean(self):
        if self.status in ("DISBURSED", "LOCKED") and not self.approved_by:
            raise ValidationError(
                {"approved_by": "Payroll cannot be marked Disbursed or Locked without approval."}
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
