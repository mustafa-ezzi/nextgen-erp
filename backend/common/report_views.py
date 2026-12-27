from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.access_control import make_report_permission
from accounts.roles import user_has_full_module_access
from common.nextgen_reports import (
    approvals_audit_report,
    consolidated_pack_report,
    payroll_summary_report,
    procurement_pipeline_report,
    project_profitability_report,
)
from common.tenancy import get_shared_tenant_ids


class ProjectProfitabilityReportView(APIView):
    def get_permissions(self):
        return [make_report_permission("reports_project_profitability")()]

    def get(self, request):
        tenant_id = getattr(request, "tenant_id", None) or request.user.tenant_id
        status_filter = (request.query_params.get("status") or "").strip().upper()
        payload = project_profitability_report(tenant_id, status_filter=status_filter)
        return Response({"data": payload})


class ProcurementPipelineReportView(APIView):
    def get_permissions(self):
        return [make_report_permission("reports_procurement_pipeline")()]

    def get(self, request):
        tenant_id = getattr(request, "tenant_id", None) or request.user.tenant_id
        return Response({"data": procurement_pipeline_report(tenant_id)})


class PayrollSummaryReportView(APIView):
    def get_permissions(self):
        return [make_report_permission("reports_payroll_summary")()]

    def get(self, request):
        tenant_id = getattr(request, "tenant_id", None) or request.user.tenant_id
        year = request.query_params.get("year") or ""
        month = request.query_params.get("month") or ""
        return Response(
            {
                "data": payroll_summary_report(
                    tenant_id,
                    year=year or None,
                    month=month or None,
                )
            }
        )


class ApprovalsAuditReportView(APIView):
    def get_permissions(self):
        return [make_report_permission("reports_approvals_audit")()]

    def get(self, request):
        tenant_id = getattr(request, "tenant_id", None) or request.user.tenant_id
        limit_raw = request.query_params.get("limit") or "50"
        try:
            limit = max(1, min(200, int(limit_raw)))
        except ValueError:
            raise ValidationError({"limit": "Limit must be a number."})
        return Response({"data": approvals_audit_report(tenant_id, limit=limit)})


class ConsolidatedPackReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not user_has_full_module_access(request.user):
            raise PermissionDenied("Consolidated pack is for Super Admin or General Manager.")
        scope = (request.query_params.get("tenant_scope") or "all").strip().lower()
        allowed = get_shared_tenant_ids(request)
        if scope in {"", "all", "both"}:
            tenant_ids = list(allowed)
        else:
            codes = [part.strip() for part in scope.split(",") if part.strip()]
            tenant_ids = [code for code in codes if code in allowed]
        if not tenant_ids:
            raise ValidationError({"tenant_scope": "No divisions available for this user."})
        try:
            payload = consolidated_pack_report(request.user, tenant_ids)
        except PermissionError as exc:
            raise PermissionDenied(str(exc)) from exc
        return Response({"data": payload})