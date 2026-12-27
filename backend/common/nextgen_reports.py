"""NextGen operational reports (Phase 9)."""

from datetime import date
from decimal import Decimal

from django.db.models import Count, Sum

from accounts.models import AuditLog, PaymentRequest
from accounts.roles import user_has_full_module_access
from common.dashboard_operations import build_dashboard_operations
from hr.models import LeaveRequest, PayrollRun
from inventory.models import StockAdjustment
from projects.models import Project
from projects.services import project_costing
from purchase.models import (
    GoodsReceipt,
    PurchaseInvoice,
    PurchaseOrder,
    PurchaseRequest,
    RequestForQuotation,
)
from sales.models import SalesInvoice, SalesQuotation


def _money(value):
    return str(Decimal(str(value or 0)).quantize(Decimal("0.01")))


def project_profitability_report(tenant_id, *, status_filter=""):
    queryset = Project.objects.filter(tenant_id=tenant_id, deleted_at__isnull=True).select_related(
        "customer"
    )
    if status_filter:
        queryset = queryset.filter(status=status_filter)
    rows = []
    totals = {
        "budget_amount": Decimal("0"),
        "actual_cost": Decimal("0"),
        "billed_amount": Decimal("0"),
        "profit": Decimal("0"),
    }
    for project in queryset.order_by("project_number"):
        costing = project_costing(project)
        rows.append(
            {
                "id": str(project.id),
                "project_number": project.project_number,
                "name": project.name,
                "status": project.status,
                "customer_name": getattr(project.customer, "business_name", "") or "",
                "progress_percent": str(project.progress_percent or 0),
                **costing,
            }
        )
        totals["budget_amount"] += Decimal(costing["budget_amount"])
        totals["actual_cost"] += Decimal(costing["actual_cost"])
        totals["billed_amount"] += Decimal(costing["billed_amount"])
        totals["profit"] += Decimal(costing["profit"])
    return {
        "tenant_id": tenant_id,
        "rows": rows,
        "totals": {key: _money(value) for key, value in totals.items()},
        "project_count": len(rows),
    }


def procurement_pipeline_report(tenant_id):
    def status_counts(model, field="status"):
        return {
            row[field]: row["count"]
            for row in model.objects.filter(tenant_id=tenant_id, deleted_at__isnull=True)
            .values(field)
            .annotate(count=Count("id"))
        }

    open_orders = (
        PurchaseOrder.objects.filter(
            tenant_id=tenant_id,
            deleted_at__isnull=True,
            status__in=[PurchaseOrder.Status.ISSUED, PurchaseOrder.Status.PARTIAL],
        )
        .select_related("supplier", "purchase_request")
        .order_by("-date")[:25]
    )
    pipeline_orders = [
        {
            "id": str(order.id),
            "order_number": order.order_number,
            "status": order.status,
            "date": order.date.isoformat(),
            "supplier_name": order.supplier.business_name,
            "request_number": order.purchase_request.request_number,
            "gross_amount": _money(order.gross_amount),
        }
        for order in open_orders
    ]

    return {
        "tenant_id": tenant_id,
        "purchase_requests": status_counts(PurchaseRequest),
        "rfqs": status_counts(RequestForQuotation),
        "purchase_orders": status_counts(PurchaseOrder),
        "goods_receipts": GoodsReceipt.objects.filter(
            tenant_id=tenant_id, deleted_at__isnull=True
        ).count(),
        "open_orders": pipeline_orders,
    }


def payroll_summary_report(tenant_id, *, year=None, month=None):
    queryset = PayrollRun.objects.filter(tenant_id=tenant_id, deleted_at__isnull=True)
    if year:
        queryset = queryset.filter(period_year=int(year))
    if month:
        queryset = queryset.filter(period_month=int(month))
    rows = []
    total_net = Decimal("0")
    for payroll in queryset.prefetch_related("lines").order_by(
        "-period_year", "-period_month", "-created_at"
    ):
        net = payroll.lines.filter(deleted_at__isnull=True).aggregate(
            total=Sum("net_pay")
        )["total"] or Decimal("0")
        total_net += net
        rows.append(
            {
                "id": str(payroll.id),
                "payroll_number": payroll.payroll_number,
                "period_year": payroll.period_year,
                "period_month": payroll.period_month,
                "payment_date": payroll.payment_date.isoformat(),
                "status": payroll.status,
                "employee_count": payroll.lines.filter(deleted_at__isnull=True).count(),
                "net_pay_total": _money(net),
            }
        )
    return {
        "tenant_id": tenant_id,
        "rows": rows,
        "net_pay_total": _money(total_net),
        "run_count": len(rows),
    }


def approvals_audit_report(tenant_id, *, limit=50):
    pending = {
        "payment_requests": PaymentRequest.objects.filter(
            tenant_id=tenant_id,
            deleted_at__isnull=True,
            status=PaymentRequest.Status.PENDING,
        ).count(),
        "purchase_requests": PurchaseRequest.objects.filter(
            tenant_id=tenant_id,
            deleted_at__isnull=True,
            status=PurchaseRequest.Status.PENDING,
        ).count(),
        "quotations": SalesQuotation.objects.filter(
            tenant_id=tenant_id,
            deleted_at__isnull=True,
            status=SalesQuotation.Status.PENDING_APPROVAL,
        ).count(),
        "stock_adjustments": StockAdjustment.objects.filter(
            tenant_id=tenant_id,
            deleted_at__isnull=True,
            status=StockAdjustment.Status.PENDING,
        ).count(),
        "leave_requests": LeaveRequest.objects.filter(
            tenant_id=tenant_id,
            deleted_at__isnull=True,
            status=LeaveRequest.Status.PENDING,
        ).count(),
    }
    pending["total"] = sum(pending.values())

    audit_rows = list(
        AuditLog.objects.filter(tenant_id=tenant_id, deleted_at__isnull=True)
        .order_by("-created_at")[:limit]
        .values(
            "id",
            "action",
            "entity_type",
            "entity_id",
            "summary",
            "actor_username",
            "created_at",
        )
    )
    for row in audit_rows:
        row["id"] = str(row["id"])
        row["created_at"] = row["created_at"].isoformat() if row["created_at"] else ""

    return {
        "tenant_id": tenant_id,
        "pending_approvals": pending,
        "audit_log": audit_rows,
    }


def _financial_snapshot(tenant_id):
    sales = (
        SalesInvoice.objects.filter(tenant_id=tenant_id, deleted_at__isnull=True).aggregate(
            total=Sum("net_amount")
        )["total"]
        or 0
    )
    purchases = (
        PurchaseInvoice.objects.filter(tenant_id=tenant_id, deleted_at__isnull=True).aggregate(
            total=Sum("net_amount")
        )["total"]
        or 0
    )
    return {
        "sales_total": _money(sales),
        "purchase_total": _money(purchases),
    }


def consolidated_pack_report(user, tenant_ids):
    if not user_has_full_module_access(user):
        raise PermissionError("Consolidated pack requires Super Admin or General Manager.")

    divisions = []
    totals = {
        "sales_total": Decimal("0"),
        "purchase_total": Decimal("0"),
        "projects_active": 0,
        "pending_approvals": 0,
        "low_stock_count": 0,
    }
    for tenant_id in tenant_ids:
        operations = build_dashboard_operations(user, tenant_id)
        financial = _financial_snapshot(tenant_id)
        profitability = project_profitability_report(tenant_id)
        divisions.append(
            {
                "tenant_id": tenant_id,
                "operations": operations,
                "financial_snapshot": financial,
                "project_profitability": profitability,
            }
        )
        totals["sales_total"] += Decimal(financial["sales_total"])
        totals["purchase_total"] += Decimal(financial["purchase_total"])
        totals["projects_active"] += operations["projects"]["active"]
        totals["pending_approvals"] += operations["pending_approvals"]["total"]
        totals["low_stock_count"] += operations["inventory_alerts"]["low_stock_count"]

    return {
        "generated_at": date.today().isoformat(),
        "division_count": len(divisions),
        "hierarchy_note": "Separate ledgers per division; totals are indicative sums.",
        "totals": {
            "sales_total": _money(totals["sales_total"]),
            "purchase_total": _money(totals["purchase_total"]),
            "projects_active": totals["projects_active"],
            "pending_approvals": totals["pending_approvals"],
            "low_stock_count": totals["low_stock_count"],
        },
        "divisions": divisions,
    }