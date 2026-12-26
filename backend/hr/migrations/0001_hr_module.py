import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("accounts", "0029_payment_requests"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="EmployeeProfile",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("tenant_id", models.CharField(max_length=50)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("deleted_at", models.DateTimeField(blank=True, null=True)),
                ("employee_number", models.CharField(max_length=50)),
                ("full_name", models.CharField(max_length=255)),
                ("email", models.EmailField(blank=True, default="", max_length=254)),
                ("phone_number", models.CharField(blank=True, default="", max_length=50)),
                ("department", models.CharField(blank=True, default="", max_length=120)),
                ("designation", models.CharField(blank=True, default="", max_length=120)),
                ("join_date", models.DateField(blank=True, null=True)),
                ("status", models.CharField(choices=[("ACTIVE", "Active"), ("ON_LEAVE", "On leave"), ("EXITED", "Exited")], default="ACTIVE", max_length=20)),
                ("monthly_base_salary", models.DecimalField(decimal_places=4, default=0, max_digits=14)),
                ("default_allowance", models.DecimalField(decimal_places=4, default=0, max_digits=14)),
                ("default_deduction", models.DecimalField(decimal_places=4, default=0, max_digits=14)),
                ("bank_name", models.CharField(blank=True, default="", max_length=120)),
                ("bank_account_number", models.CharField(blank=True, default="", max_length=80)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="created_employee_profiles", to=settings.AUTH_USER_MODEL)),
                ("payment_bank_account", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="hr_payment_bank_employees", to="accounts.account")),
                ("salary_expense_account", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="hr_salary_expense_employees", to="accounts.account")),
                ("user", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="employee_profile", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["full_name"]},
        ),
        migrations.CreateModel(
            name="PayrollRun",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("tenant_id", models.CharField(max_length=50)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("deleted_at", models.DateTimeField(blank=True, null=True)),
                ("payroll_number", models.CharField(max_length=50)),
                ("period_year", models.PositiveSmallIntegerField()),
                ("period_month", models.PositiveSmallIntegerField()),
                ("payment_date", models.DateField()),
                ("status", models.CharField(choices=[("DRAFT", "Draft"), ("POSTED", "Posted")], default="DRAFT", max_length=20)),
                ("total_gross", models.DecimalField(decimal_places=4, default=0, max_digits=14)),
                ("total_deductions", models.DecimalField(decimal_places=4, default=0, max_digits=14)),
                ("total_net", models.DecimalField(decimal_places=4, default=0, max_digits=14)),
                ("remarks", models.TextField(blank=True, default="")),
                ("posted_at", models.DateTimeField(blank=True, null=True)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="payrolls_created", to=settings.AUTH_USER_MODEL)),
                ("payment_bank_account", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="payroll_runs_bank", to="accounts.account")),
                ("posted_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="payrolls_posted", to=settings.AUTH_USER_MODEL)),
                ("salary_expense_account", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="payroll_runs_expense", to="accounts.account")),
            ],
            options={"ordering": ["-payment_date", "-created_at"]},
        ),
        migrations.CreateModel(
            name="LeaveRequest",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("tenant_id", models.CharField(max_length=50)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("deleted_at", models.DateTimeField(blank=True, null=True)),
                ("leave_type", models.CharField(choices=[("ANNUAL", "Annual"), ("SICK", "Sick"), ("UNPAID", "Unpaid"), ("OTHER", "Other")], default="ANNUAL", max_length=20)),
                ("start_date", models.DateField()),
                ("end_date", models.DateField()),
                ("reason", models.TextField(blank=True, default="")),
                ("status", models.CharField(choices=[("PENDING", "Pending"), ("APPROVED", "Approved"), ("REJECTED", "Rejected"), ("CANCELLED", "Cancelled")], default="PENDING", max_length=20)),
                ("decision_remarks", models.TextField(blank=True, default="")),
                ("decided_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="leave_requests_decided", to=settings.AUTH_USER_MODEL)),
                ("employee", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="leave_requests", to="hr.employeeprofile")),
                ("requested_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="leave_requests_submitted", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-start_date", "-created_at"]},
        ),
        migrations.CreateModel(
            name="AttendanceRecord",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("tenant_id", models.CharField(max_length=50)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("deleted_at", models.DateTimeField(blank=True, null=True)),
                ("date", models.DateField()),
                ("status", models.CharField(choices=[("PRESENT", "Present"), ("ABSENT", "Absent"), ("HALF_DAY", "Half day"), ("ON_LEAVE", "On leave")], default="PRESENT", max_length=20)),
                ("remarks", models.CharField(blank=True, default="", max_length=255)),
                ("employee", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="attendance_records", to="hr.employeeprofile")),
            ],
            options={"ordering": ["-date", "employee__full_name"]},
        ),
        migrations.CreateModel(
            name="PayrollLine",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("tenant_id", models.CharField(max_length=50)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("deleted_at", models.DateTimeField(blank=True, null=True)),
                ("paid_days", models.DecimalField(decimal_places=2, default=0, max_digits=6)),
                ("basic_salary", models.DecimalField(decimal_places=4, default=0, max_digits=14)),
                ("allowances", models.DecimalField(decimal_places=4, default=0, max_digits=14)),
                ("deductions", models.DecimalField(decimal_places=4, default=0, max_digits=14)),
                ("net_pay", models.DecimalField(decimal_places=4, default=0, max_digits=14)),
                ("slip_remarks", models.CharField(blank=True, default="", max_length=255)),
                ("employee", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="payroll_lines", to="hr.employeeprofile")),
                ("payroll_run", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="lines", to="hr.payrollrun")),
            ],
            options={"ordering": ["employee__full_name"]},
        ),
        migrations.AddConstraint(
            model_name="employeeprofile",
            constraint=models.UniqueConstraint(condition=models.Q(("deleted_at__isnull", True)), fields=("tenant_id", "employee_number"), name="unique_active_employee_number_per_tenant"),
        ),
        migrations.AddConstraint(
            model_name="employeeprofile",
            constraint=models.UniqueConstraint(condition=models.Q(("deleted_at__isnull", True), ("user__isnull", False)), fields=("tenant_id", "user"), name="unique_active_employee_user_per_tenant"),
        ),
        migrations.AddConstraint(
            model_name="payrollrun",
            constraint=models.UniqueConstraint(condition=models.Q(("deleted_at__isnull", True)), fields=("tenant_id", "payroll_number"), name="unique_active_payroll_number_per_tenant"),
        ),
        migrations.AddConstraint(
            model_name="payrollrun",
            constraint=models.UniqueConstraint(condition=models.Q(("deleted_at__isnull", True)), fields=("tenant_id", "period_year", "period_month"), name="unique_active_payroll_period_per_tenant"),
        ),
        migrations.AddConstraint(
            model_name="attendancerecord",
            constraint=models.UniqueConstraint(condition=models.Q(("deleted_at__isnull", True)), fields=("employee", "date"), name="unique_active_attendance_per_employee_date"),
        ),
        migrations.AddConstraint(
            model_name="payrollline",
            constraint=models.UniqueConstraint(condition=models.Q(("deleted_at__isnull", True)), fields=("payroll_run", "employee"), name="unique_active_payroll_line_per_employee"),
        ),
    ]