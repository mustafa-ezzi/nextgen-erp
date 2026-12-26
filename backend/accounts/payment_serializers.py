from decimal import Decimal

from django.db import transaction
from rest_framework import serializers

from accounts.dimensions import get_user_active_dimension_codes
from accounts.journal import quantize_money
from accounts.models import Account, Dimension, PaymentRequest, PaymentVoucher
from accounts.serializers import AccountMiniSerializer


def _user_label(user):
    if not user:
        return ""
    return (user.email or user.username or "").strip()


class PaymentRequestSerializer(serializers.ModelSerializer):
    bank_account = AccountMiniSerializer(read_only=True)
    expense_account = AccountMiniSerializer(read_only=True)
    bank_account_id = serializers.UUIDField(write_only=True)
    expense_account_id = serializers.UUIDField(write_only=True)
    tenant_id = serializers.CharField(required=False, allow_blank=True)
    dimension_name = serializers.SerializerMethodField()
    requested_by_name = serializers.SerializerMethodField()
    decided_by_name = serializers.SerializerMethodField()
    voucher_id = serializers.SerializerMethodField()
    voucher_number = serializers.SerializerMethodField()
    can_approve = serializers.SerializerMethodField()

    class Meta:
        model = PaymentRequest
        fields = [
            "id",
            "request_number",
            "tenant_id",
            "dimension_name",
            "date",
            "payee_name",
            "purpose",
            "amount",
            "bank_account",
            "expense_account",
            "bank_account_id",
            "expense_account_id",
            "requested_by",
            "requested_by_name",
            "status",
            "decided_by",
            "decided_by_name",
            "decided_at",
            "decision_comment",
            "voucher_id",
            "voucher_number",
            "can_approve",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "request_number",
            "requested_by",
            "requested_by_name",
            "status",
            "decided_by",
            "decided_by_name",
            "decided_at",
            "decision_comment",
            "voucher_id",
            "voucher_number",
            "can_approve",
            "created_at",
            "updated_at",
            "dimension_name",
        ]

    def get_dimension_name(self, obj):
        dimension = Dimension.objects.filter(code=obj.tenant_id).first()
        return dimension.name if dimension else obj.tenant_id

    def get_requested_by_name(self, obj):
        return _user_label(obj.requested_by)

    def get_decided_by_name(self, obj):
        return _user_label(obj.decided_by)

    def get_voucher_id(self, obj):
        voucher = getattr(obj, "voucher", None)
        if voucher and voucher.deleted_at is None:
            return str(voucher.id)
        return ""

    def get_voucher_number(self, obj):
        voucher = getattr(obj, "voucher", None)
        if voucher and voucher.deleted_at is None:
            return voucher.voucher_number
        return ""

    def get_can_approve(self, obj):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            return False
        from accounts.roles import can_approve_payments

        if not can_approve_payments(user):
            return False
        if obj.status != PaymentRequest.Status.PENDING:
            return False
        return str(obj.requested_by_id) != str(user.id)

    def _allowed_dimension_codes(self):
        request = self.context["request"]
        tenant_ids = list(get_user_active_dimension_codes(request.user))
        current = getattr(request, "tenant_id", "") or request.user.tenant_id
        if current and current not in tenant_ids:
            tenant_ids.append(current)
        return tenant_ids

    def _validate_bank_account(self, bank_account_id, tenant_id):
        account = Account.objects.filter(
            id=bank_account_id,
            deleted_at__isnull=True,
        ).first()
        if account is None:
            raise serializers.ValidationError({"bank_account_id": "Bank account not found."})
        if account.tenant_id not in self._allowed_dimension_codes():
            raise serializers.ValidationError(
                {"bank_account_id": "Bank account is outside your allowed divisions."}
            )
        if account.tenant_id != tenant_id:
            raise serializers.ValidationError(
                {"bank_account_id": "Bank account must belong to the selected division."}
            )
        if not account.is_active or not account.is_postable:
            raise serializers.ValidationError(
                {"bank_account_id": "Bank account must be active and postable."}
            )
        if account.account_group != Account.AccountGroup.ASSET:
            raise serializers.ValidationError(
                {"bank_account_id": "Select a cash or bank account."}
            )
        if account.account_type not in {Account.AccountType.BANK, Account.AccountType.CASH}:
            raise serializers.ValidationError(
                {"bank_account_id": "Select a cash or bank account."}
            )
        return account

    def _validate_expense_account(self, expense_account_id):
        account = Account.objects.filter(
            id=expense_account_id,
            deleted_at__isnull=True,
        ).first()
        if account is None:
            raise serializers.ValidationError(
                {"expense_account_id": "Expense account not found."}
            )
        if account.tenant_id not in self._allowed_dimension_codes():
            raise serializers.ValidationError(
                {"expense_account_id": "Expense account is outside your allowed divisions."}
            )
        if not account.is_active or not account.is_postable:
            raise serializers.ValidationError(
                {"expense_account_id": "Expense account must be active and postable."}
            )
        if account.account_group != Account.AccountGroup.EXPENSE:
            raise serializers.ValidationError(
                {"expense_account_id": "Select an expense account."}
            )
        return account

    def validate_amount(self, value):
        amount = quantize_money(value)
        if amount <= 0:
            raise serializers.ValidationError("Amount must be greater than 0.")
        return amount

    def validate_payee_name(self, value):
        payee = (value or "").strip()
        if not payee:
            raise serializers.ValidationError("Payee is required.")
        return payee

    def validate_purpose(self, value):
        purpose = (value or "").strip()
        if not purpose:
            raise serializers.ValidationError("Purpose is required.")
        return purpose

    def validate(self, attrs):
        request = self.context["request"]
        tenant_id = str(
            attrs.get("tenant_id")
            or getattr(self.instance, "tenant_id", "")
            or getattr(request, "tenant_id", "")
            or request.user.tenant_id
            or ""
        ).strip()
        allowed = self._allowed_dimension_codes()
        view_ids = getattr(request, "tenant_ids", None) or []
        if tenant_id not in allowed:
            raise serializers.ValidationError(
                {"tenant_id": "You cannot create a payment request for this division."}
            )
        if view_ids and tenant_id not in view_ids:
            raise serializers.ValidationError(
                {"tenant_id": "Switch to this division before creating the request."}
            )
        attrs["tenant_id"] = tenant_id

        bank_account_id = attrs.pop("bank_account_id", None)
        expense_account_id = attrs.pop("expense_account_id", None)
        if self.instance is None or bank_account_id:
            if not bank_account_id and self.instance is None:
                raise serializers.ValidationError({"bank_account_id": "Bank account is required."})
            if bank_account_id:
                attrs["bank_account"] = self._validate_bank_account(bank_account_id, tenant_id)
        if self.instance is None or expense_account_id:
            if not expense_account_id and self.instance is None:
                raise serializers.ValidationError(
                    {"expense_account_id": "Expense account is required."}
                )
            if expense_account_id:
                attrs["expense_account"] = self._validate_expense_account(expense_account_id)
        return attrs

    def _generate_request_number(self, tenant_id):
        count = PaymentRequest.objects.filter(tenant_id=tenant_id).count() + 1
        return f"PR-{count:05d}"

    @transaction.atomic
    def create(self, validated_data):
        tenant_id = validated_data["tenant_id"]
        request = self.context["request"]
        return PaymentRequest.objects.create(
            request_number=self._generate_request_number(tenant_id),
            requested_by=request.user,
            status=PaymentRequest.Status.PENDING,
            **validated_data,
        )

    @transaction.atomic
    def update(self, instance, validated_data):
        if instance.status != PaymentRequest.Status.PENDING:
            raise serializers.ValidationError(
                "Only pending payment requests can be edited."
            )
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()
        return instance


class PaymentVoucherSerializer(serializers.ModelSerializer):
    bank_account = AccountMiniSerializer(read_only=True)
    expense_account = AccountMiniSerializer(read_only=True)
    dimension_name = serializers.SerializerMethodField()
    request_number = serializers.SerializerMethodField()
    issued_by_name = serializers.SerializerMethodField()
    requested_by_name = serializers.SerializerMethodField()

    class Meta:
        model = PaymentVoucher
        fields = [
            "id",
            "voucher_number",
            "tenant_id",
            "dimension_name",
            "date",
            "payee_name",
            "purpose",
            "amount",
            "bank_account",
            "expense_account",
            "payment_request",
            "request_number",
            "issued_by",
            "issued_by_name",
            "requested_by_name",
            "created_at",
        ]
        read_only_fields = fields

    def get_dimension_name(self, obj):
        dimension = Dimension.objects.filter(code=obj.tenant_id).first()
        return dimension.name if dimension else obj.tenant_id

    def get_request_number(self, obj):
        return obj.payment_request.request_number if obj.payment_request_id else ""

    def get_issued_by_name(self, obj):
        return _user_label(obj.issued_by)

    def get_requested_by_name(self, obj):
        request = getattr(obj, "payment_request", None)
        return _user_label(getattr(request, "requested_by", None))


class PaymentApproveSerializer(serializers.Serializer):
    bank_account_id = serializers.UUIDField(required=False)
    comment = serializers.CharField(required=False, allow_blank=True, max_length=500)


class PaymentRejectSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500)

    def validate_reason(self, value):
        reason = (value or "").strip()
        if not reason:
            raise serializers.ValidationError("A rejection reason is required.")
        return reason
