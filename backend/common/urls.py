from django.urls import path

from common.report_views import (
    ApprovalsAuditReportView,
    ConsolidatedPackReportView,
    PayrollSummaryReportView,
    ProcurementPipelineReportView,
    ProjectProfitabilityReportView,
)
from common.go_live_views import GoLiveReadinessView
from common.views import GlobalSearchView

urlpatterns = [
    path("go-live/readiness/", GoLiveReadinessView.as_view(), name="go-live-readiness"),
    path("search/", GlobalSearchView.as_view(), name="global-search"),
    path(
        "reports/project-profitability/",
        ProjectProfitabilityReportView.as_view(),
        name="report-project-profitability",
    ),
    path(
        "reports/procurement-pipeline/",
        ProcurementPipelineReportView.as_view(),
        name="report-procurement-pipeline",
    ),
    path(
        "reports/payroll-summary/",
        PayrollSummaryReportView.as_view(),
        name="report-payroll-summary",
    ),
    path(
        "reports/approvals-audit/",
        ApprovalsAuditReportView.as_view(),
        name="report-approvals-audit",
    ),
    path(
        "reports/consolidated-pack/",
        ConsolidatedPackReportView.as_view(),
        name="report-consolidated-pack",
    ),
]
