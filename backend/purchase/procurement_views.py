from decimal import Decimal

from django.db import transaction
from django.db.models import Prefetch, Q
from django.utils import timezone
from rest_framework import filters, status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet, ReadOnlyModelViewSet

from accounts.access_control import (
    GoodsReceiptAccessPermission,
    PurchaseOrderAccessPermission,
    PurchaseRequestAccessPermission,
    RfqAccessPermission,
)
from accounts.audit import log_action
from accounts.audit_mixin import AuditedModelMixin
from accounts.journal import sync_purchase_invoice_journal
from accounts.models import Dimension
from accounts.roles import can_approve_purchases, user_has_full_module_access
from common.tenancy import get_request_tenant_filter, get_shared_tenant_ids
from inventory.models import Product, ProductStock, RawMaterial, Stock
from inventory.pagination import StandardResultsSetPagination
from inventory.services import get_current_product_average_cost
from purchase.models import (
    GoodsReceipt,
    GoodsReceiptLine,
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseRequest,
    PurchaseRequestLine,
    RequestForQuotation,
    RfqQuote,
    RfqQuoteLine,
)
from purchase.procurement_serializers import (
    GoodsReceiptSerializer,
    PurchaseApproveSerializer,
    PurchaseOrderSerializer,
    PurchaseRejectSerializer,
    PurchaseRequestSerializer,
    RequestForQuotationSerializer,
    RfqQuoteSerializer,
)
from purchase.procurement_services import (
    create_invoice_from_goods_receipt,
    next_document_number,
    refresh_purchase_order_status,
    remaining_quantity_for_order_line,
    sync_goods_receipt_stock,
)
from purchase.serializers import PurchaseInvoiceSerializer
from purchase.services import quantize_money


def _line_prefetch(model, related="lines"):
    return Prefetch(
        related,
        queryset=model.objects.filter(deleted_at__isnull=True).select_related(
            "product",
            "raw_material",
        ),
    )


class PurchaseRequestViewSet(AuditedModelMixin, ModelViewSet):
    audit_entity_type = "purchase_request"
    audit_summary_fields = ("request_number", "purpose", "status")
    serializer_class = PurchaseRequestSerializer
    permission_classes = [PurchaseRequestAccessPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["request_number", "purpose", "status", "requested_by__email"]
    ordering = ["-created_at", "-date"]

    def get_queryset(self):
        queryset = (
            PurchaseRequest.objects.filter(
                deleted_at__isnull=True,
                **get_request_tenant_filter(self.request),
            )
            .select_related("warehouse", "requested_by", "decided_by", "project")
            .prefetch_related(_line_prefetch(PurchaseRequestLine))
        )
        if not user_has_full_module_access(self.request.user):
            queryset = queryset.filter(requested_by=self.request.user)
        status_filter = (self.request.query_params.get("status") or "").strip().upper()
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        return queryset.order_by("-created_at", "-date")

    def _serialize(self, purchase_request):
        instance = (
            PurchaseRequest.objects.select_related("warehouse", "requested_by", "decided_by", "project")
            .prefetch_related(_line_prefetch(PurchaseRequestLine))
            .get(id=purchase_request.id)
        )
        return self.get_serializer(instance).data

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        purchase_request = serializer.save()
        return Response(
            {
                "data": self._serialize(purchase_request),
                "message": "Purchase request submitted for approval",
            },
            status=status.HTTP_201_CREATED,
        )

    def _assert_can_decide(self, request, purchase_request):
        if not can_approve_purchases(request.user):
            raise PermissionDenied("Only Super Admin or General Manager can approve purchases.")
        if purchase_request.requested_by_id == request.user.id:
            raise ValidationError("You cannot approve or reject your own purchase request.")
        if purchase_request.status != PurchaseRequest.Status.PENDING:
            raise ValidationError("Only pending purchase requests can be decided.")

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        purchase_request = self.get_object()
        self._assert_can_decide(request, purchase_request)
        payload = PurchaseApproveSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        purchase_request.status = PurchaseRequest.Status.APPROVED
        purchase_request.decided_by = request.user
        purchase_request.decided_at = timezone.now()
        purchase_request.decision_comment = (payload.validated_data.get("comment") or "").strip()
        purchase_request.save(
            update_fields=["status", "decided_by", "decided_at", "decision_comment", "updated_at"]
        )
        log_action(
            request,
            action="APPROVE",
            entity_type="purchase_request",
            entity_id=str(purchase_request.id),
            summary=f"Approved purchase request {purchase_request.request_number}",
            metadata={"request_number": purchase_request.request_number},
        )
        return Response(
            {
                "data": self._serialize(purchase_request),
                "message": "Purchase request approved",
            }
        )

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        purchase_request = self.get_object()
        self._assert_can_decide(request, purchase_request)
        payload = PurchaseRejectSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        purchase_request.status = PurchaseRequest.Status.REJECTED
        purchase_request.decided_by = request.user
        purchase_request.decided_at = timezone.now()
        purchase_request.decision_comment = payload.validated_data["reason"]
        purchase_request.save(
            update_fields=["status", "decided_by", "decided_at", "decision_comment", "updated_at"]
        )
        log_action(
            request,
            action="REJECT",
            entity_type="purchase_request",
            entity_id=str(purchase_request.id),
            summary=f"Rejected purchase request {purchase_request.request_number}",
            metadata={"request_number": purchase_request.request_number},
        )
        return Response(
            {
                "data": self._serialize(purchase_request),
                "message": "Purchase request rejected",
            }
        )

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        purchase_request = self.get_object()
        if purchase_request.status != PurchaseRequest.Status.PENDING:
            raise ValidationError("Only pending purchase requests can be cancelled.")
        if (
            purchase_request.requested_by_id != request.user.id
            and not user_has_full_module_access(request.user)
        ):
            raise PermissionDenied("You can only cancel your own purchase requests.")
        purchase_request.status = PurchaseRequest.Status.CANCELLED
        purchase_request.decided_by = request.user
        purchase_request.decided_at = timezone.now()
        purchase_request.decision_comment = "Cancelled by requester"
        purchase_request.save(
            update_fields=["status", "decided_by", "decided_at", "decision_comment", "updated_at"]
        )
        log_action(
            request,
            action="CANCEL",
            entity_type="purchase_request",
            entity_id=str(purchase_request.id),
            summary=f"Cancelled purchase request {purchase_request.request_number}",
            metadata={"request_number": purchase_request.request_number},
        )
        return Response(
            {
                "data": self._serialize(purchase_request),
                "message": "Purchase request cancelled",
            }
        )

    @action(detail=False, methods=["get"], url_path="product-options")
    def product_options(self, request):
        tenant_ids = get_shared_tenant_ids(request)
        warehouse_id = request.query_params.get("warehouse_id")
        search = request.query_params.get("search", "").strip()
        dimension_names = {
            row["code"]: row["name"]
            for row in Dimension.objects.filter(code__in=tenant_ids).values("code", "name")
        }
        items = []
        product_queryset = Product.objects.filter(
            tenant_id__in=tenant_ids,
            deleted_at__isnull=True,
            product_type__in=["FINISHED_GOOD", "READY_MADE"],
        ).select_related("unit", "brand", "category")
        if search:
            product_queryset = product_queryset.filter(name__icontains=search)
        for product in product_queryset:
            quantity = Decimal("0.00")
            if warehouse_id:
                stock = ProductStock.objects.filter(
                    tenant_id=product.tenant_id,
                    warehouse_id=warehouse_id,
                    product_id=product.id,
                    deleted_at__isnull=True,
                ).first()
                quantity = stock.quantity if stock else Decimal("0.00")
            items.append(
                {
                    "id": str(product.id),
                    "item_type": "FINISHED_GOOD",
                    "name": product.name,
                    "brand_name": product.brand.name if product.brand else "",
                    "category_name": product.category.name if product.category else "",
                    "dimension_code": product.tenant_id,
                    "dimension_name": dimension_names.get(product.tenant_id, product.tenant_id),
                    "quantity": str(quantity),
                    "unit": product.unit.name if product.unit else None,
                    "average_cost": str(
                        get_current_product_average_cost(product.tenant_id, product.id)
                    ),
                }
            )
        raw_queryset = RawMaterial.objects.filter(
            tenant_id__in=tenant_ids,
            deleted_at__isnull=True,
        ).select_related("purchase_unit", "brand", "category")
        if search:
            raw_queryset = raw_queryset.filter(
                Q(name__icontains=search)
                | Q(brand__name__icontains=search)
                | Q(category__name__icontains=search)
            )
        for raw_material in raw_queryset:
            quantity = Decimal("0.00")
            if warehouse_id:
                stock = Stock.objects.filter(
                    tenant_id=raw_material.tenant_id,
                    warehouse_id=warehouse_id,
                    raw_material_id=raw_material.id,
                    deleted_at__isnull=True,
                ).first()
                quantity = stock.quantity if stock else Decimal("0.00")
            items.append(
                {
                    "id": str(raw_material.id),
                    "item_type": "RAW_MATERIAL",
                    "name": raw_material.name,
                    "brand_name": raw_material.brand.name if raw_material.brand else "",
                    "category_name": raw_material.category.name if raw_material.category else "",
                    "dimension_code": raw_material.tenant_id,
                    "dimension_name": dimension_names.get(
                        raw_material.tenant_id, raw_material.tenant_id
                    ),
                    "quantity": str(quantity),
                    "unit": raw_material.purchase_unit.name if raw_material.purchase_unit else None,
                }
            )
        return Response({"data": items})


class RequestForQuotationViewSet(AuditedModelMixin, ModelViewSet):
    audit_entity_type = "rfq"
    audit_summary_fields = ("rfq_number", "status")
    serializer_class = RequestForQuotationSerializer
    permission_classes = [RfqAccessPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter]
    search_fields = ["rfq_number", "purchase_request__request_number", "status"]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        return (
            RequestForQuotation.objects.filter(
                deleted_at__isnull=True,
                **get_request_tenant_filter(self.request),
            )
            .select_related("purchase_request", "created_by")
            .prefetch_related(
                Prefetch(
                    "quotes",
                    queryset=RfqQuote.objects.filter(deleted_at__isnull=True)
                    .select_related("supplier")
                    .prefetch_related(
                        Prefetch(
                            "lines",
                            queryset=RfqQuoteLine.objects.filter(deleted_at__isnull=True).select_related(
                                "request_line",
                                "request_line__product",
                                "request_line__raw_material",
                            ),
                        )
                    ),
                )
            )
            .order_by("-created_at", "-date")
        )

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        purchase_request = PurchaseRequest.objects.filter(
            id=serializer.validated_data["purchase_request_id"],
            deleted_at__isnull=True,
            **get_request_tenant_filter(request),
        ).first()
        if purchase_request is None:
            raise ValidationError("Approved purchase request not found.")
        if purchase_request.status != PurchaseRequest.Status.APPROVED:
            raise ValidationError("RFQ can only be created from an approved purchase request.")
        rfq = RequestForQuotation.objects.create(
            tenant_id=purchase_request.tenant_id,
            rfq_number=next_document_number(
                RequestForQuotation, purchase_request.tenant_id, "rfq_number", "RFQ"
            ),
            date=serializer.validated_data.get("date") or purchase_request.date,
            purchase_request=purchase_request,
            remarks=serializer.validated_data.get("remarks") or "",
            created_by=request.user,
        )
        return Response(
            {
                "data": self.get_serializer(self.get_queryset().get(id=rfq.id)).data,
                "message": "RFQ created",
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"])
    def quotes(self, request, pk=None):
        rfq = self.get_object()
        if rfq.status != RequestForQuotation.Status.OPEN:
            raise ValidationError("Quotes can only be added to an open RFQ.")
        serializer = RfqQuoteSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        supplier_id = serializer.validated_data["supplier_id"]
        request_lines = {
            str(line.id): line
            for line in rfq.purchase_request.lines.filter(deleted_at__isnull=True)
        }
        incoming_lines = serializer.validated_data.get("lines") or []
        if len(incoming_lines) != len(request_lines):
            raise ValidationError("Quote must include a rate for every requested item.")
        with transaction.atomic():
            quote = RfqQuote.objects.create(
                tenant_id=rfq.tenant_id,
                rfq=rfq,
                supplier_id=supplier_id,
                remarks=serializer.validated_data.get("remarks") or "",
            )
            for line_data in incoming_lines:
                request_line = request_lines.get(str(line_data["request_line_id"]))
                if request_line is None:
                    raise ValidationError("Quote line does not match the purchase request.")
                rate = quantize_money(line_data["rate"])
                RfqQuoteLine.objects.create(
                    tenant_id=rfq.tenant_id,
                    quote=quote,
                    request_line=request_line,
                    rate=rate,
                    amount=quantize_money(rate * request_line.quantity),
                )
        return Response(
            {
                "data": self.get_serializer(self.get_queryset().get(id=rfq.id)).data,
                "message": "Supplier quote saved",
            }
        )


class PurchaseOrderViewSet(AuditedModelMixin, ModelViewSet):
    audit_entity_type = "purchase_order"
    audit_summary_fields = ("order_number", "status")
    serializer_class = PurchaseOrderSerializer
    permission_classes = [PurchaseOrderAccessPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter]
    search_fields = ["order_number", "supplier__business_name", "purchase_request__request_number"]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        queryset = (
            PurchaseOrder.objects.filter(
                deleted_at__isnull=True,
                **get_request_tenant_filter(self.request),
            )
            .select_related(
                "supplier",
                "warehouse",
                "purchase_request",
                "issued_by",
                "rfq",
                "quote",
            )
            .prefetch_related(_line_prefetch(PurchaseOrderLine))
        )
        status_filter = (self.request.query_params.get("status") or "").strip().upper()
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        return queryset.order_by("-created_at", "-date")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        purchase_request = PurchaseRequest.objects.filter(
            id=serializer.validated_data["purchase_request_id"],
            deleted_at__isnull=True,
            **get_request_tenant_filter(request),
        ).prefetch_related("lines").first()
        if purchase_request is None:
            raise ValidationError("Approved purchase request not found.")
        if purchase_request.status != PurchaseRequest.Status.APPROVED:
            raise ValidationError("Purchase order requires an approved purchase request.")
        if purchase_request.purchase_orders.filter(deleted_at__isnull=True).exclude(
            status=PurchaseOrder.Status.CANCELLED
        ).exists():
            raise ValidationError("A purchase order already exists for this request.")

        quote = None
        rfq = None
        quote_id = serializer.validated_data.get("quote_id")
        if quote_id:
            quote = (
                RfqQuote.objects.filter(
                    id=quote_id,
                    deleted_at__isnull=True,
                    rfq__purchase_request=purchase_request,
                    rfq__deleted_at__isnull=True,
                )
                .select_related("rfq", "supplier")
                .prefetch_related("lines")
                .first()
            )
            if quote is None:
                raise ValidationError("Selected RFQ quote was not found.")
            rfq = quote.rfq
            supplier_id = quote.supplier_id
            rates = {
                str(line.request_line_id): line.rate
                for line in quote.lines.filter(deleted_at__isnull=True)
            }
        else:
            supplier_id = serializer.validated_data.get("supplier_id")
            if not supplier_id:
                raise ValidationError("Supplier is required.")
            rates = {}
            for row in serializer.validated_data.get("line_rates") or []:
                request_line_id = str(row.get("request_line_id") or "")
                rates[request_line_id] = quantize_money(row.get("rate") or 0)

        warehouse_id = serializer.validated_data.get("warehouse_id") or purchase_request.warehouse_id
        request_lines = list(purchase_request.lines.filter(deleted_at__isnull=True))
        if not request_lines:
            raise ValidationError("Purchase request has no items.")

        with transaction.atomic():
            purchase_order = PurchaseOrder.objects.create(
                tenant_id=purchase_request.tenant_id,
                order_number=next_document_number(
                    PurchaseOrder, purchase_request.tenant_id, "order_number", "PO"
                ),
                date=serializer.validated_data.get("date") or purchase_request.date,
                purchase_request=purchase_request,
                rfq=rfq,
                quote=quote,
                supplier_id=supplier_id,
                warehouse_id=warehouse_id,
                remarks=serializer.validated_data.get("remarks") or "",
                issued_by=request.user,
            )
            gross = Decimal("0")
            for request_line in request_lines:
                rate = rates.get(str(request_line.id))
                if rate is None:
                    raise ValidationError("Every purchase request item needs a rate.")
                amount = quantize_money(rate * request_line.quantity)
                PurchaseOrderLine.objects.create(
                    tenant_id=purchase_order.tenant_id,
                    purchase_order=purchase_order,
                    request_line=request_line,
                    item_type=request_line.item_type,
                    product_id=request_line.product_id,
                    raw_material_id=request_line.raw_material_id,
                    quantity=request_line.quantity,
                    rate=rate,
                    amount=amount,
                )
                gross += amount
            purchase_order.gross_amount = quantize_money(gross)
            purchase_order.save(update_fields=["gross_amount", "updated_at"])
            if quote:
                quote.is_selected = True
                quote.save(update_fields=["is_selected", "updated_at"])
                rfq.status = RequestForQuotation.Status.CLOSED
                rfq.save(update_fields=["status", "updated_at"])

        return Response(
            {
                "data": self.get_serializer(self.get_queryset().get(id=purchase_order.id)).data,
                "message": f"Purchase order {purchase_order.order_number} issued",
            },
            status=status.HTTP_201_CREATED,
        )


class GoodsReceiptViewSet(AuditedModelMixin, ModelViewSet):
    audit_entity_type = "goods_receipt"
    audit_summary_fields = ("receipt_number",)
    serializer_class = GoodsReceiptSerializer
    permission_classes = [GoodsReceiptAccessPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter]
    search_fields = [
        "receipt_number",
        "purchase_order__order_number",
        "purchase_order__supplier__business_name",
    ]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        return (
            GoodsReceipt.objects.filter(
                deleted_at__isnull=True,
                **get_request_tenant_filter(self.request),
            )
            .select_related(
                "purchase_order",
                "purchase_order__supplier",
                "warehouse",
                "received_by",
                "purchase_invoice",
            )
            .prefetch_related(_line_prefetch(GoodsReceiptLine))
            .order_by("-created_at", "-date")
        )

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        purchase_order = (
            PurchaseOrder.objects.filter(
                id=serializer.validated_data["purchase_order_id"],
                deleted_at__isnull=True,
                **get_request_tenant_filter(request),
            )
            .select_related("supplier", "warehouse")
            .prefetch_related("lines")
            .first()
        )
        if purchase_order is None:
            raise ValidationError("Purchase order not found.")
        if purchase_order.status == PurchaseOrder.Status.CANCELLED:
            raise ValidationError("Cancelled purchase orders cannot be received.")
        if purchase_order.status == PurchaseOrder.Status.RECEIVED:
            raise ValidationError("This purchase order is already fully received.")

        warehouse_id = serializer.validated_data.get("warehouse_id") or purchase_order.warehouse_id
        order_lines = {
            str(line.id): line
            for line in purchase_order.lines.filter(deleted_at__isnull=True)
        }
        incoming_lines = serializer.validated_data.get("lines") or []
        if not incoming_lines:
            raise ValidationError("At least one receipt line is required.")

        with transaction.atomic():
            goods_receipt = GoodsReceipt.objects.create(
                tenant_id=purchase_order.tenant_id,
                receipt_number=next_document_number(
                    GoodsReceipt, purchase_order.tenant_id, "receipt_number", "GRN"
                ),
                date=serializer.validated_data.get("date") or purchase_order.date,
                purchase_order=purchase_order,
                warehouse_id=warehouse_id,
                remarks=serializer.validated_data.get("remarks") or "",
                received_by=request.user,
            )
            accepted_any = False
            for line_data in incoming_lines:
                order_line = order_lines.get(str(line_data["purchase_order_line_id"]))
                if order_line is None:
                    raise ValidationError("Receipt line does not match the purchase order.")
                received = quantize_money(line_data.get("received_quantity") or 0)
                accepted = quantize_money(line_data.get("accepted_quantity") or 0)
                rejected = quantize_money(line_data.get("rejected_quantity") or 0)
                if received <= 0:
                    raise ValidationError("Received quantity must be greater than 0.")
                if accepted < 0 or rejected < 0:
                    raise ValidationError("Accepted and rejected quantities cannot be negative.")
                if quantize_money(accepted + rejected) != received:
                    raise ValidationError("Accepted plus rejected quantity must equal received quantity.")
                remaining = remaining_quantity_for_order_line(order_line)
                if accepted > remaining:
                    raise ValidationError("Accepted quantity cannot exceed the remaining order quantity.")
                if accepted > 0:
                    accepted_any = True
                GoodsReceiptLine.objects.create(
                    tenant_id=goods_receipt.tenant_id,
                    goods_receipt=goods_receipt,
                    purchase_order_line=order_line,
                    item_type=order_line.item_type,
                    product_id=order_line.product_id,
                    raw_material_id=order_line.raw_material_id,
                    received_quantity=received,
                    accepted_quantity=accepted,
                    rejected_quantity=rejected,
                    rate=order_line.rate,
                    amount=quantize_money(accepted * order_line.rate),
                )
            if not accepted_any and not any(
                quantize_money(line.get("rejected_quantity") or 0) > 0 for line in incoming_lines
            ):
                raise ValidationError("Receive at least one accepted or rejected quantity.")

            sync_goods_receipt_stock(goods_receipt)
            invoice = create_invoice_from_goods_receipt(goods_receipt, request)
            if invoice:
                sync_purchase_invoice_journal(invoice)
            refresh_purchase_order_status(purchase_order)

        payload = {
            "data": self.get_serializer(self.get_queryset().get(id=goods_receipt.id)).data,
            "message": f"Goods receipt {goods_receipt.receipt_number} posted",
        }
        if invoice:
            payload["invoice"] = PurchaseInvoiceSerializer(invoice).data
            payload["message"] = (
                f"Goods receipt {goods_receipt.receipt_number} posted and supplier bill "
                f"{invoice.invoice_number} created"
            )
        return Response(payload, status=status.HTTP_201_CREATED)
