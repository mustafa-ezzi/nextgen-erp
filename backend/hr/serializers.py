from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework import serializers

from accounts.serializers import AccountMiniSerializer
from hr.models import (
    AttendanceRecord,
    EmployeeProfile,
    LeaveRequest,
    PayrollLine,
    PayrollRun,
)
from hr.services import next_document_number, rebuild_payroll_lines

User = get_user_model()


class UserMiniSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email", "first_name", "last_name", "username")


class EmployeeProfileSerializer(serializers.ModelSerializer):
    user = UserMiniSerializer(read_only=True)
    user_id = serializers.PrimaryKeyRelatedField(
        source="user",
        queryset=User.objects.all(),
        allow_null=True,
        required=False,
        write_only=True,
    )
    salary_expense_account = AccountMiniSerializer(read_only=True)
    payment_bank_account = AccountMiniSerializer(read_only=True)
    salary_expense_account_id = serializers.UUIDField(
        write_only=True, allow_null=True, required=False
    )
    payment_bank_account_id = serializers.UUIDField(
        write_only=True, allow_null=True, required=False
    )

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if instance.salary_expense_account:
            data["salary_expense_account"] = AccountMiniSerializer(
                instance.salary_expense_account
            ).data
        if instance.payment_bank_account:
            data["payment_bank_account"] = AccountMiniSerializer(
                instance.payment_bank_account
            ).data
        return data

    class Meta:
        model = EmployeeProfile
        fields = (
            "id",
            "tenant_id",
            "employee_number",
            "user",
            "user_id",
            "full_name",
            "email",
            "phone_number",
            "department",
            "designation",
            "join_date",
            "status",
            "monthly_base_salary",
            "default_allowance",
            "default_deduction",
            "bank_name",
            "bank_account_number",
            "salary_expense_account",
            "salary_expense_account_id",
            "payment_bank_account",
            "payment_bank_account_id",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("employee_number", "tenant_id")

    def _resolve_account(self, account_id):
        if not account_id:
            return None
        from accounts.models import Account

        return Account.objects.filter(id=account_id, deleted_at__isnull=True).first()

    def create(self, validated_data):
        request = self.context["request"]
        tenant_id = validated_data.get("tenant_id") or request.user.tenant_id
        expense_id = validated_data.pop("salary_expense_account_id", None)
        bank_id = validated_data.pop("payment_bank_account_id", None)
        validated_data["tenant_id"] = tenant_id
        validated_data["created_by"] = request.user
        validated_data["employee_number"] = next_document_number(
            EmployeeProfile, tenant_id, "employee_number", "EMP"
        )
        validated_data["salary_expense_account"] = self._resolve_account(expense_id)
        validated_data["payment_bank_account"] = self._resolve_account(bank_id)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        if "salary_expense_account_id" in validated_data:
            expense_id = validated_data.pop("salary_expense_account_id")
            instance.salary_expense_account = self._resolve_account(expense_id)
        if "payment_bank_account_id" in validated_data:
            bank_id = validated_data.pop("payment_bank_account_id")
            instance.payment_bank_account = self._resolve_account(bank_id)
        return super().update(instance, validated_data)


class AttendanceRecordSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_number = serializers.CharField(
        source="employee.employee_number", read_only=True
    )

    class Meta:
        model = AttendanceRecord
        fields = (
            "id",
            "tenant_id",
            "employee",
            "employee_name",
            "employee_number",
            "date",
            "status",
            "remarks",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("tenant_id",)


class LeaveRequestSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    requested_by_email = serializers.EmailField(
        source="requested_by.email", read_only=True
    )
    decided_by_email = serializers.EmailField(
        source="decided_by.email", read_only=True, allow_null=True
    )

    class Meta:
        model = LeaveRequest
        fields = (
            "id",
            "tenant_id",
            "employee",
            "employee_name",
            "leave_type",
            "start_date",
            "end_date",
            "reason",
            "status",
            "requested_by",
            "requested_by_email",
            "decided_by",
            "decided_by_email",
            "decision_remarks",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "tenant_id",
            "status",
            "requested_by",
            "decided_by",
            "decision_remarks",
        )


class PayrollLineSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_number = serializers.CharField(
        source="employee.employee_number", read_only=True
    )
    department = serializers.CharField(source="employee.department", read_only=True)
    designation = serializers.CharField(
        source="employee.designation", read_only=True
    )
    bank_name = serializers.CharField(source="employee.bank_name", read_only=True)
    bank_account_number = serializers.CharField(
        source="employee.bank_account_number", read_only=True
    )

    class Meta:
        model = PayrollLine
        fields = (
            "id",
            "employee",
            "employee_name",
            "employee_number",
            "department",
            "designation",
            "bank_name",
            "bank_account_number",
            "paid_days",
            "basic_salary",
            "allowances",
            "deductions",
            "net_pay",
            "slip_remarks",
        )


class PayrollRunSerializer(serializers.ModelSerializer):
    lines = PayrollLineSerializer(many=True, read_only=True)
    salary_expense_account = AccountMiniSerializer(read_only=True)
    payment_bank_account = AccountMiniSerializer(read_only=True)
    salary_expense_account_id = serializers.UUIDField(write_only=True)
    payment_bank_account_id = serializers.UUIDField(write_only=True)
    posted_by_email = serializers.EmailField(
        source="posted_by.email", read_only=True, allow_null=True
    )

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["salary_expense_account"] = AccountMiniSerializer(
            instance.salary_expense_account
        ).data
        data["payment_bank_account"] = AccountMiniSerializer(
            instance.payment_bank_account
        ).data
        return data

    class Meta:
        model = PayrollRun
        fields = (
            "id",
            "tenant_id",
            "payroll_number",
            "period_year",
            "period_month",
            "payment_date",
            "status",
            "salary_expense_account",
            "salary_expense_account_id",
            "payment_bank_account",
            "payment_bank_account_id",
            "total_gross",
            "total_deductions",
            "total_net",
            "remarks",
            "posted_by",
            "posted_by_email",
            "posted_at",
            "lines",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "payroll_number",
            "tenant_id",
            "status",
            "total_gross",
            "total_deductions",
            "total_net",
            "posted_by",
            "posted_at",
            "lines",
        )

    def _load_account(self, account_id):
        from accounts.models import Account

        return Account.objects.filter(id=account_id, deleted_at__isnull=True).first()

    def create(self, validated_data):
        request = self.context["request"]
        tenant_id = validated_data.get("tenant_id") or request.user.tenant_id
        expense_id = validated_data.pop("salary_expense_account_id")
        bank_id = validated_data.pop("payment_bank_account_id")
        expense_account = self._load_account(expense_id)
        bank_account = self._load_account(bank_id)
        if not expense_account or not bank_account:
            raise serializers.ValidationError("Salary expense and bank accounts are required.")
        payroll = PayrollRun.objects.create(
            tenant_id=tenant_id,
            payroll_number=next_document_number(
                PayrollRun, tenant_id, "payroll_number", "PAY"
            ),
            salary_expense_account=expense_account,
            payment_bank_account=bank_account,
            created_by=request.user,
            **validated_data,
        )
        rebuild_payroll_lines(payroll)
        payroll.refresh_from_db()
        return payroll


class PayrollRebuildSerializer(serializers.Serializer):
    pass


class LeaveDecisionSerializer(serializers.Serializer):
    decision_remarks = serializers.CharField(required=False, allow_blank=True, default="")


class UserLinkOptionSerializer(serializers.ModelSerializer):
    label = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("id", "email", "label")

    def get_label(self, user):
        name = (user.get_full_name() or "").strip()
        return f"{name} ({user.email})" if name else user.email