"""Operations snapshot for the ERP dashboard (Phase 9)."""

from django.db.models import Count

from accounts.models import AuditLog, PaymentRequest
from hr.models import LeaveRequest
from inventory.inventory_ops_services import low_stock_rows
from inventory.models import StockAdjustment
from projects.models import Project
from purchase.models import GoodsReceipt, PurchaseOrder, PurchaseRequest, RequestForQuotation
from sales.models import SalesQuotation


def _count_pending_payment_requests(tenant_id):
    return PaymentRequest.objects.filter(
        tenant_id=tenant_id,
        deleted_at__isnull=True,
        status=PaymentRequest.Status.PENDING,
    ).count()


def _count_pending_purchase_requests(tenant_id):
    return PurchaseRequest.objects.filter(
        tenant_id=tenant_id,
        deleted_at__isnull=True,
        status=PurchaseRequest.Status.PENDING,
    ).count()


def _count_pending_quotations(tenant_id):
    return SalesQuotation.objects.filter(
        tenant_id=tenant_id,
        deleted_at__isnull=True,
        status=SalesQuotation.Status.PENDING_APPROVAL,
    ).count()


def _count_pending_stock_adjustments(tenant_id):
    return StockAdjustment.objects.filter(
        tenant_id=tenant_id,
        deleted_at__isnull=True,
        status=StockAdjustment.Status.PENDING,
    ).count()


def _count_pending_leave(tenant_id):
    return LeaveRequest.objects.filter(
        tenant_id=tenant_id,
        deleted_at__isnull=True,
        status=LeaveRequest.Status.PENDING,
    ).count()


def build_dashboard_operations(user, tenant_id):
    del user  # reserved for future staff-scoped pending queues
    payment_requests = _count_pending_payment_requests(tenant_id)
    purchase_requests = _count_pending_purchase_requests(tenant_id)
    quotations = _count_pending_quotations(tenant_id)
    stock_adjustments = _count_pending_stock_adjustments(tenant_id)
    leave_requests = _count_pending_leave(tenant_id)
    pending_total = (
        payment_requests
        + purchase_requests
        + quotations
        + stock_adjustments
        + leave_requests
    )

    project_counts = (
        Project.objects.filter(tenant_id=tenant_id, deleted_at__isnull=True)
        .values("status")
        .annotate(count=Count("id"))
    )
    by_status = {row["status"]: row["count"] for row in project_counts}
    highlights = list(
        Project.objects.filter(
            tenant_id=tenant_id,
            deleted_at__isnull=True,
            status__in=[Project.Status.ACTIVE, Project.Status.ON_HOLD],
        )
        .select_related("customer")
        .order_by("-updated_at")[:5]
        .values(
            "id",
            "project_number",
            "name",
            "status",
            "progress_percent",
            "customer__business_name",
        )
    )
    project_highlights = [
        {
            "id": str(row["id"]),
            "project_number": row["project_number"],
            "name": row["name"],
            "status": row["status"],
            "progress_percent": str(row["progress_percent"] or 0),
            "customer_name": row["customer__business_name"] or "",
        }
        for row in highlights
    ]

    open_orders = PurchaseOrder.objects.filter(
        tenant_id=tenant_id,
        deleted_at__isnull=True,
        status__in=[PurchaseOrder.Status.ISSUED, PurchaseOrder.Status.PARTIAL],
    ).count()
    rfq_open = RequestForQuotation.objects.filter(
        tenant_id=tenant_id,
        deleted_at__isnull=True,
    ).exclude(status=RequestForQuotation.Status.CLOSED).count()

    low_stock = low_stock_rows([tenant_id])
    recent_audit = list(
        AuditLog.objects.filter(tenant_id=tenant_id, deleted_at__isnull=True)
        .order_by("-created_at")[:8]
        .values("id", "action", "entity_type", "summary", "actor_username", "created_at")
    )
    for row in recent_audit:
        row["id"] = str(row["id"])
        row["created_at"] = row["created_at"].isoformat() if row["created_at"] else ""

    return {
        "pending_approvals": {
            "payment_requests": payment_requests,
            "purchase_requests": purchase_requests,
            "quotations": quotations,
            "stock_adjustments": stock_adjustments,
            "leave_requests": leave_requests,
            "total": pending_total,
        },
        "projects": {
            "active": by_status.get(Project.Status.ACTIVE, 0),
            "on_hold": by_status.get(Project.Status.ON_HOLD, 0),
            "completed": by_status.get(Project.Status.COMPLETED, 0),
            "draft": by_status.get(Project.Status.DRAFT, 0),
            "highlights": project_highlights,
        },
        "procurement": {
            "requests_pending": purchase_requests,
            "open_purchase_orders": open_orders,
            "open_rfqs": rfq_open,
            "receipts_total": GoodsReceipt.objects.filter(
                tenant_id=tenant_id, deleted_at__isnull=True
            ).count(),
        },
        "inventory_alerts": {
            "low_stock_count": len(low_stock),
            "low_stock_preview": low_stock[:5],
        },
        "notifications": {
            "recent_audit": recent_audit,
        },
    }