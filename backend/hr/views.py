from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from rest_framework import filters, status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from accounts.access_control import HrAccessPermission
from accounts.audit import log_action
from accounts.journal import delete_journal_entry, sync_payroll_journal
from accounts.models import JournalEntry
from accounts.roles import can_approve_leave, user_has_full_module_access
from common.tenancy import get_request_tenant_filter
from hr.models import AttendanceRecord, EmployeeProfile, LeaveRequest, PayrollRun
from hr.serializers import (
    AttendanceRecordSerializer,
    EmployeeProfileSerializer,
    LeaveDecisionSerializer,
    LeaveRequestSerializer,
    PayrollRunSerializer,
    UserLinkOptionSerializer,
)
from hr.services import rebuild_payroll_lines
from inventory.pagination import StandardResultsSetPagination

User = get_user_model()


def _employee_ids_for_user(user):
    profile = (
        EmployeeProfile.objects.filter(
            user=user, deleted_at__isnull=True
        ).values_list("id", flat=True).first()
    )
    return [profile] if profile else []


def _scope_employees(queryset, user):
    if user_has_full_module_access(user):
        return queryset
    own_ids = _employee_ids_for_user(user)
    if own_ids:
        return queryset.filter(id__in=own_ids)
    return queryset


class EmployeeProfileViewSet(ModelViewSet):
    serializer_class = EmployeeProfileSerializer
    permission_classes = [HrAccessPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = [
        "employee_number",
        "full_name",
        "email",
        "department",
        "designation",
        "user__email",
    ]
    ordering_fields = ["full_name", "employee_number", "department", "join_date"]
    ordering = ["full_name"]

    def get_queryset(self):
        tenant_filter = get_request_tenant_filter(self.request)
        queryset = EmployeeProfile.objects.filter(
            deleted_at__isnull=True, **tenant_filter
        ).select_related(
            "user",
            "salary_expense_account",
            "payment_bank_account",
        )
        return _scope_employees(queryset, self.request.user)

    def perform_destroy(self, instance):
        instance.deleted_at = timezone.now()
        instance.save(update_fields=["deleted_at", "updated_at"])

    @action(detail=False, methods=["get"], url_path="link-user-options")
    def link_user_options(self, request):
        tenant_filter = get_request_tenant_filter(request)
        linked_ids = EmployeeProfile.objects.filter(
            deleted_at__isnull=True, user__isnull=False, **tenant_filter
        ).values_list("user_id", flat=True)
        parent_id = request.user.parent_user_id or request.user.id
        queryset = User.objects.filter(parent_user_id=parent_id, is_active=True)
        queryset = queryset.exclude(id__in=linked_ids).order_by("email")
        return Response(UserLinkOptionSerializer(queryset, many=True).data)


class AttendanceRecordViewSet(ModelViewSet):
    serializer_class = AttendanceRecordSerializer
    permission_classes = [HrAccessPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["employee__full_name", "employee__employee_number", "remarks"]
    ordering = ["-date"]
    ordering_fields = ["date", "status"]

    def get_queryset(self):
        tenant_filter = get_request_tenant_filter(self.request)
        queryset = AttendanceRecord.objects.filter(
            deleted_at__isnull=True, **tenant_filter
        ).select_related("employee")
        employee_id = (self.request.query_params.get("employee") or "").strip()
        if employee_id:
            queryset = queryset.filter(employee_id=employee_id)
        month = (self.request.query_params.get("month") or "").strip()
        if month and len(month) == 7:
            year, month_value = month.split("-")
            queryset = queryset.filter(
                date__year=int(year), date__month=int(month_value)
            )
        if not user_has_full_module_access(self.request.user):
            own_ids = _employee_ids_for_user(self.request.user)
            if own_ids:
                queryset = queryset.filter(employee_id__in=own_ids)
        return queryset

    def perform_create(self, serializer):
        employee = serializer.validated_data["employee"]
        if not user_has_full_module_access(self.request.user):
            own_ids = _employee_ids_for_user(self.request.user)
            if employee.id not in own_ids:
                raise PermissionDenied("You can only update your own attendance.")
        serializer.save(tenant_id=employee.tenant_id)


class LeaveRequestViewSet(ModelViewSet):
    serializer_class = LeaveRequestSerializer
    permission_classes = [HrAccessPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["employee__full_name", "reason", "status"]
    ordering = ["-start_date"]
    ordering_fields = ["start_date", "end_date", "status"]

    def get_queryset(self):
        tenant_filter = get_request_tenant_filter(self.request)
        queryset = LeaveRequest.objects.filter(
            deleted_at__isnull=True, **tenant_filter
        ).select_related("employee", "requested_by", "decided_by")
        status_filter = (self.request.query_params.get("status") or "").strip().upper()
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if not user_has_full_module_access(self.request.user):
            own_ids = _employee_ids_for_user(self.request.user)
            if own_ids:
                queryset = queryset.filter(employee_id__in=own_ids)
            else:
                queryset = queryset.filter(requested_by=self.request.user)
        return queryset

    def perform_create(self, serializer):
        employee = serializer.validated_data["employee"]
        if not user_has_full_module_access(self.request.user):
            own_ids = _employee_ids_for_user(self.request.user)
            if employee.id not in own_ids:
                raise PermissionDenied("Leave can only be filed for your own profile.")
        serializer.save(
            tenant_id=employee.tenant_id,
            requested_by=self.request.user,
            status=LeaveRequest.Status.PENDING,
        )

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        if not can_approve_leave(request.user):
            raise PermissionDenied("Only Super Admin or GM can approve leave.")
        leave = self.get_object()
        if leave.status != LeaveRequest.Status.PENDING:
            raise ValidationError("Only pending leave can be approved.")
        payload = LeaveDecisionSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        leave.status = LeaveRequest.Status.APPROVED
        leave.decided_by = request.user
        leave.decision_remarks = payload.validated_data.get("decision_remarks", "")
        leave.save(
            update_fields=["status", "decided_by", "decision_remarks", "updated_at"]
        )
        log_action(
            request,
            entity_type="leave_request",
            entity_id=leave.id,
            action="approve",
            summary=f"Approved leave for {leave.employee.full_name}",
        )
        return Response(LeaveRequestSerializer(leave).data)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        if not can_approve_leave(request.user):
            raise PermissionDenied("Only Super Admin or GM can reject leave.")
        leave = self.get_object()
        if leave.status != LeaveRequest.Status.PENDING:
            raise ValidationError("Only pending leave can be rejected.")
        payload = LeaveDecisionSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        leave.status = LeaveRequest.Status.REJECTED
        leave.decided_by = request.user
        leave.decision_remarks = payload.validated_data.get("decision_remarks", "")
        leave.save(
            update_fields=["status", "decided_by", "decision_remarks", "updated_at"]
        )
        return Response(LeaveRequestSerializer(leave).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        leave = self.get_object()
        if leave.status != LeaveRequest.Status.PENDING:
            raise ValidationError("Only pending leave can be cancelled.")
        if not user_has_full_module_access(request.user) and leave.requested_by_id != request.user.id:
            raise PermissionDenied("You can only cancel your own leave request.")
        leave.status = LeaveRequest.Status.CANCELLED
        leave.save(update_fields=["status", "updated_at"])
        return Response(LeaveRequestSerializer(leave).data)


class PayrollRunViewSet(ModelViewSet):
    serializer_class = PayrollRunSerializer
    permission_classes = [HrAccessPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["payroll_number", "remarks"]
    ordering = ["-payment_date"]
    http_method_names = ["get", "post", "delete", "head", "options"]

    def get_queryset(self):
        tenant_filter = get_request_tenant_filter(self.request)
        return (
            PayrollRun.objects.filter(deleted_at__isnull=True, **tenant_filter)
            .select_related(
                "salary_expense_account",
                "payment_bank_account",
                "posted_by",
            )
            .prefetch_related("lines__employee")
        )

    def destroy(self, request, *args, **kwargs):
        payroll = self.get_object()
        if payroll.status == PayrollRun.Status.POSTED:
            raise ValidationError("Posted payroll cannot be deleted. Reverse via journal.")
        payroll.deleted_at = timezone.now()
        payroll.save(update_fields=["deleted_at", "updated_at"])
        payroll.lines.filter(deleted_at__isnull=True).update(deleted_at=timezone.now())
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"])
    def rebuild(self, request, pk=None):
        payroll = self.get_object()
        if payroll.status != PayrollRun.Status.DRAFT:
            raise ValidationError("Only draft payroll can be rebuilt.")
        rebuild_payroll_lines(payroll)
        payroll.refresh_from_db()
        return Response(PayrollRunSerializer(payroll).data)

    @action(detail=True, methods=["post"])
    def post_payroll(self, request, pk=None):
        if not user_has_full_module_access(request.user):
            raise PermissionDenied("Only Super Admin or GM can post payroll.")
        payroll = self.get_object()
        if payroll.status != PayrollRun.Status.DRAFT:
            raise ValidationError("Payroll is already posted.")
        if not payroll.lines.filter(deleted_at__isnull=True).exists():
            raise ValidationError("Payroll has no lines. Rebuild first.")
        if payroll.total_net <= 0:
            raise ValidationError("Payroll total must be greater than zero.")
        with transaction.atomic():
            payroll.status = PayrollRun.Status.POSTED
            payroll.posted_by = request.user
            payroll.posted_at = timezone.now()
            payroll.save(
                update_fields=["status", "posted_by", "posted_at", "updated_at"]
            )
            sync_payroll_journal(payroll)
            log_action(
                request,
                entity_type="payroll_run",
                entity_id=payroll.id,
                action="post",
                summary=f"Posted payroll {payroll.payroll_number}",
            )
        payroll.refresh_from_db()
        return Response(PayrollRunSerializer(payroll).data)

    @action(detail=True, methods=["post"])
    def unpost(self, request, pk=None):
        if not user_has_full_module_access(request.user):
            raise PermissionDenied("Only Super Admin or GM can unpost payroll.")
        payroll = self.get_object()
        if payroll.status != PayrollRun.Status.POSTED:
            raise ValidationError("Only posted payroll can be unposted.")
        with transaction.atomic():
            delete_journal_entry(
                JournalEntry.SourceType.PAYROLL,
                payroll.id,
                payroll.tenant_id,
            )
            payroll.status = PayrollRun.Status.DRAFT
            payroll.posted_by = None
            payroll.posted_at = None
            payroll.save(
                update_fields=["status", "posted_by", "posted_at", "updated_at"]
            )
        payroll.refresh_from_db()
        return Response(PayrollRunSerializer(payroll).data)