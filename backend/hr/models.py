from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Q

from common.models import BaseModel


class EmployeeProfile(BaseModel):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        ON_LEAVE = "ON_LEAVE", "On leave"
        EXITED = "EXITED", "Exited"

    employee_number = models.CharField(max_length=50)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employee_profile",
    )
    full_name = models.CharField(max_length=255)
    email = models.EmailField(blank=True, default="")
    phone_number = models.CharField(max_length=50, blank=True, default="")
    department = models.CharField(max_length=120, blank=True, default="")
    designation = models.CharField(max_length=120, blank=True, default="")
    join_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.ACTIVE
    )
    monthly_base_salary = models.DecimalField(
        max_digits=14, decimal_places=4, default=Decimal("0.0000")
    )
    default_allowance = models.DecimalField(
        max_digits=14, decimal_places=4, default=Decimal("0.0000")
    )
    default_deduction = models.DecimalField(
        max_digits=14, decimal_places=4, default=Decimal("0.0000")
    )
    bank_name = models.CharField(max_length=120, blank=True, default="")
    bank_account_number = models.CharField(max_length=80, blank=True, default="")
    salary_expense_account = models.ForeignKey(
        "accounts.Account",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="hr_salary_expense_employees",
    )
    payment_bank_account = models.ForeignKey(
        "accounts.Account",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="hr_payment_bank_employees",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_employee_profiles",
    )

    class Meta:
        ordering = ["full_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "employee_number"],
                condition=Q(deleted_at__isnull=True),
                name="unique_active_employee_number_per_tenant",
            ),
            models.UniqueConstraint(
                fields=["tenant_id", "user"],
                condition=Q(deleted_at__isnull=True, user__isnull=False),
                name="unique_active_employee_user_per_tenant",
            ),
        ]

    def __str__(self):
        return f"{self.employee_number} {self.full_name}"


class AttendanceRecord(BaseModel):
    class Status(models.TextChoices):
        PRESENT = "PRESENT", "Present"
        WORK_FROM_HOME = "WORK_FROM_HOME", "Work from home"
        ABSENT = "ABSENT", "Absent"
        HALF_DAY = "HALF_DAY", "Half day"
        ON_LEAVE = "ON_LEAVE", "On leave"

    employee = models.ForeignKey(
        EmployeeProfile,
        on_delete=models.CASCADE,
        related_name="attendance_records",
    )
    date = models.DateField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PRESENT
    )
    remarks = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        ordering = ["-date", "employee__full_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["employee", "date"],
                condition=Q(deleted_at__isnull=True),
                name="unique_active_attendance_per_employee_date",
            )
        ]


class LeaveRequest(BaseModel):
    class LeaveType(models.TextChoices):
        ANNUAL = "ANNUAL", "Annual"
        SICK = "SICK", "Sick"
        UNPAID = "UNPAID", "Unpaid"
        OTHER = "OTHER", "Other"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        CANCELLED = "CANCELLED", "Cancelled"

    employee = models.ForeignKey(
        EmployeeProfile,
        on_delete=models.CASCADE,
        related_name="leave_requests",
    )
    leave_type = models.CharField(
        max_length=20, choices=LeaveType.choices, default=LeaveType.ANNUAL
    )
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="leave_requests_submitted",
    )
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="leave_requests_decided",
    )
    decision_remarks = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-start_date", "-created_at"]


class PayrollRun(BaseModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        POSTED = "POSTED", "Posted"

    payroll_number = models.CharField(max_length=50)
    period_year = models.PositiveSmallIntegerField()
    period_month = models.PositiveSmallIntegerField()
    payment_date = models.DateField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.DRAFT
    )
    salary_expense_account = models.ForeignKey(
        "accounts.Account",
        on_delete=models.PROTECT,
        related_name="payroll_runs_expense",
    )
    payment_bank_account = models.ForeignKey(
        "accounts.Account",
        on_delete=models.PROTECT,
        related_name="payroll_runs_bank",
    )
    total_gross = models.DecimalField(
        max_digits=14, decimal_places=4, default=Decimal("0.0000")
    )
    total_deductions = models.DecimalField(
        max_digits=14, decimal_places=4, default=Decimal("0.0000")
    )
    total_net = models.DecimalField(
        max_digits=14, decimal_places=4, default=Decimal("0.0000")
    )
    remarks = models.TextField(blank=True, default="")
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="payrolls_posted",
    )
    posted_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="payrolls_created",
    )

    class Meta:
        ordering = ["-payment_date", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "payroll_number"],
                condition=Q(deleted_at__isnull=True),
                name="unique_active_payroll_number_per_tenant",
            ),
            models.UniqueConstraint(
                fields=["tenant_id", "period_year", "period_month"],
                condition=Q(deleted_at__isnull=True),
                name="unique_active_payroll_period_per_tenant",
            ),
        ]


class PayrollLine(BaseModel):
    payroll_run = models.ForeignKey(
        PayrollRun,
        on_delete=models.CASCADE,
        related_name="lines",
    )
    employee = models.ForeignKey(
        EmployeeProfile,
        on_delete=models.PROTECT,
        related_name="payroll_lines",
    )
    paid_days = models.DecimalField(
        max_digits=6, decimal_places=2, default=Decimal("0.00")
    )
    basic_salary = models.DecimalField(
        max_digits=14, decimal_places=4, default=Decimal("0.0000")
    )
    allowances = models.DecimalField(
        max_digits=14, decimal_places=4, default=Decimal("0.0000")
    )
    deductions = models.DecimalField(
        max_digits=14, decimal_places=4, default=Decimal("0.0000")
    )
    net_pay = models.DecimalField(
        max_digits=14, decimal_places=4, default=Decimal("0.0000")
    )
    slip_remarks = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        ordering = ["employee__full_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["payroll_run", "employee"],
                condition=Q(deleted_at__isnull=True),
                name="unique_active_payroll_line_per_employee",
            )
        ]