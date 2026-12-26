from django.db import transaction
from django.utils import timezone
from rest_framework import filters, status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet, ReadOnlyModelViewSet

from accounts.access_control import PaymentRequestAccessPermission, PaymentVoucherAccessPermission
from accounts.audit import log_action
from accounts.audit_mixin import AuditedModelMixin
from accounts.journal import sync_payment_voucher_journal
from accounts.models import AuditLog, PaymentRequest, PaymentVoucher
from accounts.payment_serializers import (
    PaymentApproveSerializer,
    PaymentRejectSerializer,
    PaymentRequestSerializer,
    PaymentVoucherSerializer,
)
from accounts.roles import can_approve_payments, user_has_full_module_access
from common.tenancy import get_request_tenant_filter
from inventory.pagination import StandardResultsSetPagination


def _next_voucher_number(tenant_id):
    count = PaymentVoucher.objects.filter(tenant_id=tenant_id).count() + 1
    return f"PV-{count:05d}"


class PaymentRequestViewSet(AuditedModelMixin, ModelViewSet):
    audit_entity_type = "payment_request"
    audit_summary_fields = (
        "request_number",
        "payee_name",
        "amount",
        "status",
    )
    serializer_class = PaymentRequestSerializer
    permission_classes = [PaymentRequestAccessPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    ordering_fields = [
        "request_number",
        "date",
        "payee_name",
        "amount",
        "status",
        "created_at",
    ]
    ordering = ["-created_at", "-date"]
    search_fields = [
        "request_number",
        "payee_name",
        "purpose",
        "status",
        "requested_by__email",
        "requested_by__username",
    ]
    http_method_names = ["get", "post", "put", "patch", "delete", "head", "options"]

    def get_queryset(self):
        tenant_filter = get_request_tenant_filter(self.request)
        queryset = (
            PaymentRequest.objects.filter(deleted_at__isnull=True, **tenant_filter)
            .select_related(
                "bank_account",
                "expense_account",
                "requested_by",
                "decided_by",
                "voucher",
            )
        )
        if not user_has_full_module_access(self.request.user):
            queryset = queryset.filter(requested_by=self.request.user)
        status_filter = (self.request.query_params.get("status") or "").strip().upper()
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        return queryset.order_by("-created_at", "-date")

    def _serialize(self, payment_request):
        return self.get_serializer(self.get_queryset().get(id=payment_request.id)).data

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payment_request = serializer.save()
        return Response(
            {
                "data": self._serialize(payment_request),
                "message": "Payment request submitted for approval",
            },
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.status != PaymentRequest.Status.PENDING:
            raise ValidationError("Only pending payment requests can be edited.")
        if (
            not user_has_full_module_access(request.user)
            and instance.requested_by_id != request.user.id
        ):
            raise PermissionDenied("You can only edit your own payment requests.")
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.status != PaymentRequest.Status.PENDING:
            raise ValidationError("Only pending payment requests can be deleted.")
        if (
            not user_has_full_module_access(request.user)
            and instance.requested_by_id != request.user.id
        ):
            raise PermissionDenied("You can only delete your own payment requests.")
        instance.deleted_at = timezone.now()
        instance.save(update_fields=["deleted_at", "updated_at"])
        return Response(
            {"data": None, "message": "Payment request deleted"},
            status=status.HTTP_200_OK,
        )

    def _assert_can_decide(self, request, payment_request):
        if not can_approve_payments(request.user):
            raise PermissionDenied("Only Super Admin or General Manager can approve payments.")
        if payment_request.requested_by_id == request.user.id:
            raise ValidationError("You cannot approve or reject your own payment request.")
        if payment_request.status != PaymentRequest.Status.PENDING:
            raise ValidationError("Only pending payment requests can be decided.")

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        payment_request = self.get_object()
        self._assert_can_decide(request, payment_request)
        payload = PaymentApproveSerializer(data=request.data)
        payload.is_valid(raise_exception=True)

        with transaction.atomic():
            locked = (
                PaymentRequest.objects.select_for_update()
                .select_related("bank_account", "expense_account")
                .get(id=payment_request.id, deleted_at__isnull=True)
            )
            self._assert_can_decide(request, locked)
            bank_account_id = payload.validated_data.get("bank_account_id")
            if bank_account_id:
                serializer = self.get_serializer(
                    locked,
                    data={
                        "tenant_id": locked.tenant_id,
                        "date": locked.date,
                        "payee_name": locked.payee_name,
                        "purpose": locked.purpose,
                        "amount": str(locked.amount),
                        "bank_account_id": str(bank_account_id),
                        "expense_account_id": str(locked.expense_account_id),
                    },
                )
                serializer.is_valid(raise_exception=True)
                locked.bank_account = serializer.validated_data["bank_account"]
            comment = (payload.validated_data.get("comment") or "").strip()
            voucher = PaymentVoucher.objects.create(
                tenant_id=locked.tenant_id,
                voucher_number=_next_voucher_number(locked.tenant_id),
                date=locked.date,
                payee_name=locked.payee_name,
                purpose=locked.purpose,
                amount=locked.amount,
                bank_account=locked.bank_account,
                expense_account=locked.expense_account,
                payment_request=locked,
                issued_by=request.user,
            )
            sync_payment_voucher_journal(voucher)
            locked.status = PaymentRequest.Status.APPROVED
            locked.decided_by = request.user
            locked.decided_at = timezone.now()
            locked.decision_comment = comment
            locked.save(
                update_fields=[
                    "status",
                    "decided_by",
                    "decided_at",
                    "decision_comment",
                    "bank_account",
                    "updated_at",
                ]
            )

        log_action(
            request,
            action=AuditLog.Action.APPROVE,
            entity_type="payment_request",
            entity_id=str(locked.id),
            summary=f"Approved payment request {locked.request_number} as {voucher.voucher_number}",
            metadata={
                "request_number": locked.request_number,
                "voucher_number": voucher.voucher_number,
                "amount": str(locked.amount),
            },
        )
        return Response(
            {
                "data": self._serialize(locked),
                "voucher": PaymentVoucherSerializer(voucher).data,
                "message": f"Payment approved and voucher {voucher.voucher_number} issued",
            }
        )

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        payment_request = self.get_object()
        self._assert_can_decide(request, payment_request)
        payload = PaymentRejectSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        reason = payload.validated_data["reason"]

        with transaction.atomic():
            locked = PaymentRequest.objects.select_for_update().get(
                id=payment_request.id,
                deleted_at__isnull=True,
            )
            self._assert_can_decide(request, locked)
            locked.status = PaymentRequest.Status.REJECTED
            locked.decided_by = request.user
            locked.decided_at = timezone.now()
            locked.decision_comment = reason
            locked.save(
                update_fields=[
                    "status",
                    "decided_by",
                    "decided_at",
                    "decision_comment",
                    "updated_at",
                ]
            )

        log_action(
            request,
            action=AuditLog.Action.REJECT,
            entity_type="payment_request",
            entity_id=str(locked.id),
            summary=f"Rejected payment request {locked.request_number}",
            metadata={"request_number": locked.request_number, "reason": reason},
        )
        return Response(
            {
                "data": self._serialize(locked),
                "message": "Payment request rejected",
            }
        )

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        payment_request = self.get_object()
        if payment_request.status != PaymentRequest.Status.PENDING:
            raise ValidationError("Only pending payment requests can be cancelled.")
        if (
            payment_request.requested_by_id != request.user.id
            and not user_has_full_module_access(request.user)
        ):
            raise PermissionDenied("You can only cancel your own payment requests.")

        payment_request.status = PaymentRequest.Status.CANCELLED
        payment_request.decided_by = request.user
        payment_request.decided_at = timezone.now()
        payment_request.decision_comment = "Cancelled by requester"
        payment_request.save(
            update_fields=[
                "status",
                "decided_by",
                "decided_at",
                "decision_comment",
                "updated_at",
            ]
        )
        log_action(
            request,
            action=AuditLog.Action.CANCEL,
            entity_type="payment_request",
            entity_id=str(payment_request.id),
            summary=f"Cancelled payment request {payment_request.request_number}",
            metadata={"request_number": payment_request.request_number},
        )
        return Response(
            {
                "data": self._serialize(payment_request),
                "message": "Payment request cancelled",
            }
        )


class PaymentVoucherViewSet(ReadOnlyModelViewSet):
    serializer_class = PaymentVoucherSerializer
    permission_classes = [PaymentVoucherAccessPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    ordering_fields = ["voucher_number", "date", "payee_name", "amount", "created_at"]
    ordering = ["-created_at", "-date"]
    search_fields = [
        "voucher_number",
        "payee_name",
        "purpose",
        "payment_request__request_number",
    ]

    def get_queryset(self):
        tenant_filter = get_request_tenant_filter(self.request)
        queryset = PaymentVoucher.objects.filter(
            deleted_at__isnull=True,
            **tenant_filter,
        ).select_related(
            "bank_account",
            "expense_account",
            "issued_by",
            "payment_request",
            "payment_request__requested_by",
        )
        if not user_has_full_module_access(self.request.user):
            queryset = queryset.filter(payment_request__requested_by=self.request.user)
        return queryset.order_by("-created_at", "-date")

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        return Response({"data": self.get_serializer(instance).data})
