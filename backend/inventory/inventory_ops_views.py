from uuid import UUID

from django.db import transaction
from django.db.models import Prefetch
from django.utils import timezone
from rest_framework import filters, status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet

from accounts.access_control import InventoryOpsAccessPermission
from accounts.audit import log_action
from accounts.reporting import build_item_ledger_report
from accounts.roles import can_approve_purchases, user_has_full_module_access
from common.tenancy import get_request_tenant_filter, get_request_tenant_ids
from inventory.inventory_ops_serializers import (
    InventoryDecisionSerializer,
    MaterialIssueSerializer,
    StockAdjustmentSerializer,
    StockTransferSerializer,
)
from inventory.inventory_ops_services import (
    assert_lines_available,
    current_warehouse_quantity,
    low_stock_rows,
    sync_document_stock,
)
from inventory.models import (
    MaterialIssue,
    MaterialIssueLine,
    StockAdjustment,
    StockAdjustmentLine,
    StockTransfer,
    StockTransferLine,
)
from inventory.pagination import StandardResultsSetPagination


def _line_prefetch(model, related="lines"):
    return Prefetch(
        related,
        queryset=model.objects.filter(deleted_at__isnull=True).select_related(
            "product",
            "raw_material",
        ),
    )


class StockTransferViewSet(ModelViewSet):
    serializer_class = StockTransferSerializer
    permission_classes = [InventoryOpsAccessPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter]
    search_fields = ["transfer_number", "remarks", "from_warehouse__name", "to_warehouse__name"]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        queryset = (
            StockTransfer.objects.filter(
                deleted_at__isnull=True,
                **get_request_tenant_filter(self.request),
            )
            .select_related("from_warehouse", "to_warehouse", "created_by")
            .prefetch_related(_line_prefetch(StockTransferLine))
        )
        return queryset.order_by("-date", "-created_at")

    def _serialize(self, transfer):
        instance = (
            StockTransfer.objects.select_related("from_warehouse", "to_warehouse", "created_by")
            .prefetch_related(_line_prefetch(StockTransferLine))
            .get(id=transfer.id)
        )
        return self.get_serializer(instance).data

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            transfer = serializer.save()
            lines = list(
                transfer.lines.filter(deleted_at__isnull=True).select_related(
                    "product", "raw_material"
                )
            )
            assert_lines_available(transfer.tenant_id, transfer.from_warehouse_id, lines)
            sync_document_stock(
                transfer.tenant_id,
                [transfer.from_warehouse_id, transfer.to_warehouse_id],
                lines,
            )
        log_action(
            request,
            action="CREATE",
            entity_type="stock_transfer",
            entity_id=str(transfer.id),
            summary=f"Posted stock transfer {transfer.transfer_number}",
        )
        return Response(
            {
                "data": self._serialize(transfer),
                "message": f"Stock transfer {transfer.transfer_number} posted",
            },
            status=status.HTTP_201_CREATED,
        )


class MaterialIssueViewSet(ModelViewSet):
    serializer_class = MaterialIssueSerializer
    permission_classes = [InventoryOpsAccessPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter]
    search_fields = ["issue_number", "project_name", "remarks", "warehouse__name"]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        return (
            MaterialIssue.objects.filter(
                deleted_at__isnull=True,
                **get_request_tenant_filter(self.request),
            )
            .select_related("warehouse", "created_by", "project")
            .prefetch_related(_line_prefetch(MaterialIssueLine))
            .order_by("-date", "-created_at")
        )

    def _serialize(self, issue):
        instance = (
            MaterialIssue.objects.select_related("warehouse", "created_by", "project")
            .prefetch_related(_line_prefetch(MaterialIssueLine))
            .get(id=issue.id)
        )
        return self.get_serializer(instance).data

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            issue = serializer.save()
            lines = list(
                issue.lines.filter(deleted_at__isnull=True).select_related(
                    "product", "raw_material"
                )
            )
            assert_lines_available(issue.tenant_id, issue.warehouse_id, lines)
            sync_document_stock(issue.tenant_id, [issue.warehouse_id], lines)
        log_action(
            request,
            action="CREATE",
            entity_type="material_issue",
            entity_id=str(issue.id),
            summary=f"Posted material issue {issue.issue_number}",
        )
        return Response(
            {
                "data": self._serialize(issue),
                "message": f"Material issue {issue.issue_number} posted to {issue.project_name}",
            },
            status=status.HTTP_201_CREATED,
        )


class StockAdjustmentViewSet(ModelViewSet):
    serializer_class = StockAdjustmentSerializer
    permission_classes = [InventoryOpsAccessPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter]
    search_fields = ["adjustment_number", "reason", "status", "warehouse__name"]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        queryset = (
            StockAdjustment.objects.filter(
                deleted_at__isnull=True,
                **get_request_tenant_filter(self.request),
            )
            .select_related("warehouse", "created_by", "decided_by")
            .prefetch_related(_line_prefetch(StockAdjustmentLine))
        )
        if not user_has_full_module_access(self.request.user):
            queryset = queryset.filter(created_by=self.request.user)
        status_filter = (self.request.query_params.get("status") or "").strip().upper()
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        return queryset.order_by("-date", "-created_at")

    def _serialize(self, adjustment):
        instance = (
            StockAdjustment.objects.select_related("warehouse", "created_by", "decided_by")
            .prefetch_related(_line_prefetch(StockAdjustmentLine))
            .get(id=adjustment.id)
        )
        return self.get_serializer(instance).data

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        adjustment = serializer.save()
        log_action(
            request,
            action="CREATE",
            entity_type="stock_adjustment",
            entity_id=str(adjustment.id),
            summary=f"Submitted stock adjustment {adjustment.adjustment_number}",
        )
        return Response(
            {
                "data": self._serialize(adjustment),
                "message": f"Stock adjustment {adjustment.adjustment_number} submitted for approval",
            },
            status=status.HTTP_201_CREATED,
        )

    def _assert_can_decide(self, request, adjustment):
        if not can_approve_purchases(request.user):
            raise PermissionDenied(
                "Only Super Admin or General Manager can approve stock adjustments."
            )
        if adjustment.created_by_id == request.user.id:
            raise ValidationError("You cannot approve or reject your own stock adjustment.")
        if adjustment.status != StockAdjustment.Status.PENDING:
            raise ValidationError("Only pending stock adjustments can be decided.")

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        adjustment = self.get_object()
        self._assert_can_decide(request, adjustment)
        payload = InventoryDecisionSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        lines = list(
            adjustment.lines.filter(deleted_at__isnull=True).select_related(
                "product", "raw_material"
            )
        )
        decrease_lines = [
            line
            for line in lines
            if line.direction == StockAdjustmentLine.Direction.DECREASE
        ]
        with transaction.atomic():
            if decrease_lines:
                assert_lines_available(
                    adjustment.tenant_id, adjustment.warehouse_id, decrease_lines
                )
            adjustment.status = StockAdjustment.Status.APPROVED
            adjustment.decided_by = request.user
            adjustment.decided_at = timezone.now()
            adjustment.decision_comment = (payload.validated_data.get("comment") or "").strip()
            adjustment.save(
                update_fields=[
                    "status",
                    "decided_by",
                    "decided_at",
                    "decision_comment",
                    "updated_at",
                ]
            )
            sync_document_stock(adjustment.tenant_id, [adjustment.warehouse_id], lines)
        log_action(
            request,
            action="APPROVE",
            entity_type="stock_adjustment",
            entity_id=str(adjustment.id),
            summary=f"Approved stock adjustment {adjustment.adjustment_number}",
        )
        return Response(
            {
                "data": self._serialize(adjustment),
                "message": f"Stock adjustment {adjustment.adjustment_number} approved",
            }
        )

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        adjustment = self.get_object()
        self._assert_can_decide(request, adjustment)
        payload = InventoryDecisionSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        adjustment.status = StockAdjustment.Status.REJECTED
        adjustment.decided_by = request.user
        adjustment.decided_at = timezone.now()
        adjustment.decision_comment = (payload.validated_data.get("comment") or "").strip()
        adjustment.save(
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
            action="REJECT",
            entity_type="stock_adjustment",
            entity_id=str(adjustment.id),
            summary=f"Rejected stock adjustment {adjustment.adjustment_number}",
        )
        return Response(
            {
                "data": self._serialize(adjustment),
                "message": f"Stock adjustment {adjustment.adjustment_number} rejected",
            }
        )

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        adjustment = self.get_object()
        if adjustment.status != StockAdjustment.Status.PENDING:
            raise ValidationError("Only pending stock adjustments can be cancelled.")
        if (
            adjustment.created_by_id != request.user.id
            and not user_has_full_module_access(request.user)
        ):
            raise PermissionDenied("You can only cancel your own stock adjustment.")
        adjustment.status = StockAdjustment.Status.CANCELLED
        adjustment.save(update_fields=["status", "updated_at"])
        return Response(
            {
                "data": self._serialize(adjustment),
                "message": f"Stock adjustment {adjustment.adjustment_number} cancelled",
            }
        )


class LowStockView(APIView):
    permission_classes = [InventoryOpsAccessPermission]

    def get(self, request):
        rows = low_stock_rows(get_request_tenant_ids(request))
        return Response({"data": rows, "total": len(rows)})


class StockOnHandView(APIView):
    permission_classes = [InventoryOpsAccessPermission]

    def get(self, request):
        warehouse_id = request.query_params.get("warehouse_id")
        item_type = (request.query_params.get("item_type") or "").strip().upper()
        item_id = request.query_params.get("item_id")
        if item_type not in {"RAW_MATERIAL", "FINISHED_GOOD"}:
            raise ValidationError({"item_type": "Valid values are RAW_MATERIAL, FINISHED_GOOD."})
        try:
            warehouse_uuid = UUID(str(warehouse_id))
            item_uuid = UUID(str(item_id))
        except (TypeError, ValueError):
            raise ValidationError("Warehouse and item are required.")
        tenant_id = getattr(request, "tenant_id", None) or request.user.tenant_id
        quantity = current_warehouse_quantity(tenant_id, warehouse_uuid, item_type, item_uuid)
        return Response({"data": {"quantity": str(quantity)}})


class StockHistoryView(APIView):
    permission_classes = [InventoryOpsAccessPermission]

    def get(self, request):
        item_type = (request.query_params.get("item_type") or "").strip().lower()
        item_id_raw = request.query_params.get("item_id")
        warehouse_id = request.query_params.get("warehouse_id") or None
        if item_type not in {"finished_goods", "raw_materials"}:
            raise ValidationError(
                {"item_type": "Valid values are finished_goods, raw_materials."}
            )
        try:
            item_id = UUID(str(item_id_raw))
        except (TypeError, ValueError):
            raise ValidationError({"item_id": "A valid item is required."})
        payload = build_item_ledger_report(
            tenant_ids=get_request_tenant_ids(request),
            item_type=item_type,
            item_id=item_id,
            warehouse_id=warehouse_id,
        )
        if not payload:
            raise ValidationError({"item_id": "Item was not found."})
        return Response({"data": payload})
