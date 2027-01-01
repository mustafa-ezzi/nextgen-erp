import calendar
from datetime import date, timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from hr.models import (
    AttendanceRecord,
    EmployeeProfile,
    LeaveRequest,
    PayrollLine,
    PayrollRun,
)

MONEY_QUANT = Decimal("0.0001")


def quantize_money(value):
    return Decimal(value or 0).quantize(MONEY_QUANT)


def next_document_number(model, tenant_id, field_name, prefix):
    existing = (
        model.objects.filter(tenant_id=tenant_id, **{f"{field_name}__startswith": prefix})
        .values_list(field_name, flat=True)
    )
    max_seq = 0
    for number in existing:
        try:
            seq = int(str(number).split("-")[-1])
        except (TypeError, ValueError):
            continue
        max_seq = max(max_seq, seq)
    return f"{prefix}-{max_seq + 1:05d}"


def _dates_in_month(year, month):
    last_day = calendar.monthrange(year, month)[1]
    return [date(year, month, day) for day in range(1, last_day + 1)]


def _day_on_approved_paid_leave(employee, day_value):
    return LeaveRequest.objects.filter(
        employee=employee,
        deleted_at__isnull=True,
        status=LeaveRequest.Status.APPROVED,
        leave_type__in=[
            LeaveRequest.LeaveType.ANNUAL,
            LeaveRequest.LeaveType.SICK,
            LeaveRequest.LeaveType.OTHER,
        ],
        start_date__lte=day_value,
        end_date__gte=day_value,
    ).exists()


def _attendance_paid_units(employee, year, month):
    month_days = _dates_in_month(year, month)
    records = {
        row.date: row.status
        for row in AttendanceRecord.objects.filter(
            employee=employee,
            deleted_at__isnull=True,
            date__year=year,
            date__month=month,
        )
    }
    paid = Decimal("0")
    for day_value in month_days:
        status = records.get(day_value)
        if status == AttendanceRecord.Status.ABSENT:
            continue
        if status == AttendanceRecord.Status.HALF_DAY:
            paid += Decimal("0.5")
            continue
        if status in {
            AttendanceRecord.Status.PRESENT,
            AttendanceRecord.Status.WORK_FROM_HOME,
            AttendanceRecord.Status.ON_LEAVE,
        }:
            paid += Decimal("1")
            continue
        if _day_on_approved_paid_leave(employee, day_value):
            paid += Decimal("1")
        else:
            paid += Decimal("1")
    return min(paid, Decimal(len(month_days)))


def build_payroll_line(employee, payroll_run):
    days_in_month = Decimal(len(_dates_in_month(payroll_run.period_year, payroll_run.period_month)))
    paid_days = _attendance_paid_units(
        employee, payroll_run.period_year, payroll_run.period_month
    )
    ratio = (paid_days / days_in_month) if days_in_month else Decimal("0")
    basic = quantize_money(Decimal(employee.monthly_base_salary) * ratio)
    allowances = quantize_money(Decimal(employee.default_allowance) * ratio)
    deductions = quantize_money(Decimal(employee.default_deduction))
    net_pay = quantize_money(basic + allowances - deductions)
    if net_pay < 0:
        net_pay = Decimal("0.0000")
    return {
        "paid_days": paid_days,
        "basic_salary": basic,
        "allowances": allowances,
        "deductions": deductions,
        "net_pay": net_pay,
    }


@transaction.atomic
def rebuild_payroll_lines(payroll_run):
    if payroll_run.status != PayrollRun.Status.DRAFT:
        raise ValueError("Only draft payrolls can be rebuilt")
    payroll_run.lines.filter(deleted_at__isnull=True).update(deleted_at=timezone.now())
    employees = EmployeeProfile.objects.filter(
        tenant_id=payroll_run.tenant_id,
        deleted_at__isnull=True,
        status=EmployeeProfile.Status.ACTIVE,
    )
    total_gross = Decimal("0")
    total_deductions = Decimal("0")
    total_net = Decimal("0")
    for employee in employees:
        values = build_payroll_line(employee, payroll_run)
        PayrollLine.objects.create(
            tenant_id=payroll_run.tenant_id,
            payroll_run=payroll_run,
            employee=employee,
            **values,
        )
        total_gross += values["basic_salary"] + values["allowances"]
        total_deductions += values["deductions"]
        total_net += values["net_pay"]
    payroll_run.total_gross = quantize_money(total_gross)
    payroll_run.total_deductions = quantize_money(total_deductions)
    payroll_run.total_net = quantize_money(total_net)
    payroll_run.save(
        update_fields=[
            "total_gross",
            "total_deductions",
            "total_net",
            "updated_at",
        ]
    )
    return payroll_run