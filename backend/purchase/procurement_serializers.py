from decimal import Decimal

from django.db import transaction
from rest_framework import serializers

from accounts.roles import can_approve_purchases
from common.tenancy import get_shared_tenant_ids, shared_master_exists
from inventory.models import Product, RawMaterial, Supplier, Warehouse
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
from purchase.procurement_services import (
    next_document_number,
    remaining_quantity_for_order_line,
)
from purchase.serializers import SupplierMiniSerializer, WarehouseMiniSerializer
from purchase.services import quantize_money


def _user_label(user):
    if not user:
        return ""
    return (user.email or user.username or "").strip()


def _item_name(line):
    if getattr(line, "raw_material_id", None) and line.raw_material:
        return line.raw_material.name
    if getattr(line, "product_id", None) and line.product:
        return line.product.name
    return ""


class PurchaseRequestLineSerializer(serializers.ModelSerializer):
    product_id = serializers.UUIDField(required=False, allow_null=True)
    raw_material_id = serializers.UUIDField(required=False, allow_null=True)
    item_name = serializers.SerializerMethodField()

    class Meta:
        model = PurchaseRequestLine
        fields = [
            "id",
            "item_type",
            "product_id",
            "raw_material_id",
            "item_name",
            "quantity",
            "remarks",
        ]
        read_only_fields = ["id", "item_name"]

    def get_item_name(self, obj):
        return _item_name(obj)

    def validate_quantity(self, value):
        quantity = quantize_money(value)
        if quantity <= 0:
            raise serializers.ValidationError("Quantity must be greater than 0.")
        return quantity

    def validate(self, attrs):
        item_type = attrs.get("item_type") or "RAW_MATERIAL"
        product_id = attrs.get("product_id")
        raw_material_id = attrs.get("raw_material_id")
        request = self.context["request"]
        tenant_ids = get_shared_tenant_ids(request)
        if item_type == "RAW_MATERIAL":
            if not raw_material_id:
                raise serializers.ValidationError({"raw_material_id": "Raw material is required."})
            if not RawMaterial.objects.filter(
                id=raw_material_id, tenant_id__in=tenant_ids, deleted_at__isnull=True
            ).exists():
                raise serializers.ValidationError({"raw_material_id": "Raw material not found."})
            attrs["product_id"] = None
        elif item_type == "FINISHED_GOOD":
            product = Product.objects.filter(
                id=product_id, tenant_id__in=tenant_ids, deleted_at__isnull=True
            ).first()
            if not product:
                raise serializers.ValidationError({"product_id": "Finished good is required."})
            if product.product_type not in {"FINISHED_GOOD", "READY_MADE"}:
                raise serializers.ValidationError(
                    {"product_id": "Only direct finished goods can be requested."}
                )
            attrs["raw_material_id"] = None
        else:
            raise serializers.ValidationError({"item_type": "Invalid item type."})
        return attrs


class PurchaseRequestSerializer(serializers.ModelSerializer):
    warehouse = WarehouseMiniSerializer(read_only=True)
    warehouse_id = serializers.UUIDField(write_only=True)
    project_id = serializers.UUIDField(required=False, allow_null=True)
    project_name = serializers.SerializerMethodField()
    tenant_id = serializers.CharField(required=False, allow_blank=True)
    lines = PurchaseRequestLineSerializer(many=True)
    requested_by_name = serializers.SerializerMethodField()
    decided_by_name = serializers.SerializerMethodField()
    can_approve = serializers.SerializerMethodField()

    class Meta:
        model = PurchaseRequest
        fields = [
            "id",
            "request_number",
            "tenant_id",
            "date",
            "needed_by",
            "warehouse",
            "warehouse_id",
            "project_id",
            "project_name",
            "purpose",
            "requested_by",
            "requested_by_name",
            "status",
            "decided_by",
            "decided_by_name",
            "decided_at",
            "decision_comment",
            "can_approve",
            "lines",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "request_number",
            "requested_by",
            "status",
            "decided_by",
            "decided_at",
            "decision_comment",
            "created_at",
            "updated_at",
        ]

    def get_project_name(self, obj):
        return obj.project.name if obj.project_id and obj.project else ""

    def get_requested_by_name(self, obj):
        return _user_label(obj.requested_by)

    def get_decided_by_name(self, obj):
        return _user_label(obj.decided_by)

    def get_can_approve(self, obj):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            return False
        if not can_approve_purchases(user):
            return False
        if obj.status != PurchaseRequest.Status.PENDING:
            return False
        return str(obj.requested_by_id) != str(user.id)

    def validate_warehouse_id(self, value):
        if not shared_master_exists(Warehouse, self.context["request"], value):
            raise serializers.ValidationError("Warehouse not found.")
        return value

    def validate_purpose(self, value):
        purpose = (value or "").strip()
        if not purpose:
            raise serializers.ValidationError("Purpose is required.")
        return purpose

    def validate_lines(self, value):
        if not value:
            raise serializers.ValidationError("At least one item is required.")
        return value

    def validate(self, attrs):
        request = self.context["request"]
        tenant_id = str(
            attrs.get("tenant_id")
            or getattr(self.instance, "tenant_id", "")
            or getattr(request, "tenant_id", "")
            or request.user.tenant_id
            or ""
        ).strip()
        view_ids = getattr(request, "tenant_ids", None) or []
        if view_ids and tenant_id not in view_ids:
            raise serializers.ValidationError(
                {"tenant_id": "Switch to this division before creating the request."}
            )
        attrs["tenant_id"] = tenant_id
        warehouse = Warehouse.objects.filter(id=attrs.get("warehouse_id") or getattr(self.instance, "warehouse_id", None)).first()
        if warehouse and warehouse.tenant_id != tenant_id:
            raise serializers.ValidationError(
                {"warehouse_id": "Warehouse must belong to the selected division."}
            )
        project_id = attrs.get("project_id", getattr(self.instance, "project_id", None))
        if project_id:
            from projects.models import Project

            if not Project.objects.filter(
                id=project_id, tenant_id=tenant_id, deleted_at__isnull=True
            ).exists():
                raise serializers.ValidationError({"project_id": "Project not found."})
        return attrs

    def _create_lines(self, purchase_request, lines_data):
        for line_data in lines_data:
            PurchaseRequestLine.objects.create(
                tenant_id=purchase_request.tenant_id,
                purchase_request=purchase_request,
                item_type=line_data["item_type"],
                product_id=line_data.get("product_id"),
                raw_material_id=line_data.get("raw_material_id"),
                quantity=line_data["quantity"],
                remarks=line_data.get("remarks") or "",
            )

    @transaction.atomic
    def create(self, validated_data):
        lines_data = validated_data.pop("lines")
        warehouse_id = validated_data.pop("warehouse_id")
        tenant_id = validated_data.pop("tenant_id")
        request = self.context["request"]
        purchase_request = PurchaseRequest.objects.create(
            tenant_id=tenant_id,
            request_number=next_document_number(PurchaseRequest, tenant_id, "request_number", "PREQ"),
            warehouse_id=warehouse_id,
            requested_by=request.user,
            status=PurchaseRequest.Status.PENDING,
            **validated_data,
        )
        self._create_lines(purchase_request, lines_data)
        return purchase_request

    @transaction.atomic
    def update(self, instance, validated_data):
        if instance.status != PurchaseRequest.Status.PENDING:
            raise serializers.ValidationError("Only pending purchase requests can be edited.")
        lines_data = validated_data.pop("lines", None)
        warehouse_id = validated_data.pop("warehouse_id", instance.warehouse_id)
        validated_data.pop("tenant_id", None)
        instance.warehouse_id = warehouse_id
        for field in ("date", "needed_by", "purpose", "project_id"):
            if field in validated_data:
                setattr(instance, field, validated_data[field])
        instance.save()
        if lines_data is not None:
            instance.lines.filter(deleted_at__isnull=True).delete()
            self._create_lines(instance, lines_data)
        return instance


class PurchaseRejectSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500)

    def validate_reason(self, value):
        reason = (value or "").strip()
        if not reason:
            raise serializers.ValidationError("A rejection reason is required.")
        return reason


class PurchaseApproveSerializer(serializers.Serializer):
    comment = serializers.CharField(required=False, allow_blank=True, max_length=500)


class RfqQuoteLineSerializer(serializers.ModelSerializer):
    request_line_id = serializers.UUIDField()
    item_name = serializers.SerializerMethodField()
    quantity = serializers.SerializerMethodField()

    class Meta:
        model = RfqQuoteLine
        fields = ["id", "request_line_id", "item_name", "quantity", "rate", "amount"]
        read_only_fields = ["id", "item_name", "quantity", "amount"]

    def get_item_name(self, obj):
        return _item_name(obj.request_line)

    def get_quantity(self, obj):
        return str(obj.request_line.quantity)

    def validate_rate(self, value):
        rate = quantize_money(value)
        if rate < 0:
            raise serializers.ValidationError("Rate cannot be negative.")
        return rate


class RfqQuoteSerializer(serializers.ModelSerializer):
    supplier = SupplierMiniSerializer(read_only=True)
    supplier_id = serializers.UUIDField(write_only=True)
    lines = RfqQuoteLineSerializer(many=True)
    total_amount = serializers.SerializerMethodField()

    class Meta:
        model = RfqQuote
        fields = [
            "id",
            "supplier",
            "supplier_id",
            "remarks",
            "is_selected",
            "lines",
            "total_amount",
        ]
        read_only_fields = ["id", "is_selected", "total_amount"]

    def get_total_amount(self, obj):
        total = sum((line.amount for line in obj.lines.filter(deleted_at__isnull=True)), Decimal("0"))
        return str(quantize_money(total))


class RequestForQuotationSerializer(serializers.ModelSerializer):
    purchase_request_id = serializers.UUIDField(write_only=True)
    request_number = serializers.SerializerMethodField()
    quotes = RfqQuoteSerializer(many=True, read_only=True)
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = RequestForQuotation
        fields = [
            "id",
            "rfq_number",
            "tenant_id",
            "date",
            "purchase_request",
            "purchase_request_id",
            "request_number",
            "remarks",
            "status",
            "created_by",
            "created_by_name",
            "quotes",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "rfq_number",
            "tenant_id",
            "purchase_request",
            "status",
            "created_by",
            "created_at",
        ]

    def get_request_number(self, obj):
        return obj.purchase_request.request_number

    def get_created_by_name(self, obj):
        return _user_label(obj.created_by)


class PurchaseOrderLineSerializer(serializers.ModelSerializer):
    request_line_id = serializers.UUIDField(required=False, allow_null=True)
    item_name = serializers.SerializerMethodField()
    remaining_quantity = serializers.SerializerMethodField()
    accepted_quantity = serializers.SerializerMethodField()

    class Meta:
        model = PurchaseOrderLine
        fields = [
            "id",
            "request_line_id",
            "item_type",
            "product",
            "raw_material",
            "item_name",
            "quantity",
            "rate",
            "amount",
            "accepted_quantity",
            "remaining_quantity",
        ]
        read_only_fields = fields

    def get_item_name(self, obj):
        return _item_name(obj)

    def get_accepted_quantity(self, obj):
        remaining = remaining_quantity_for_order_line(obj)
        return str(quantize_money(obj.quantity) - remaining)

    def get_remaining_quantity(self, obj):
        return str(remaining_quantity_for_order_line(obj))


class PurchaseOrderSerializer(serializers.ModelSerializer):
    purchase_request_id = serializers.UUIDField(write_only=True)
    quote_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    supplier_id = serializers.UUIDField(write_only=True, required=False)
    warehouse_id = serializers.UUIDField(write_only=True, required=False)
    supplier = SupplierMiniSerializer(read_only=True)
    warehouse = WarehouseMiniSerializer(read_only=True)
    request_number = serializers.SerializerMethodField()
    issued_by_name = serializers.SerializerMethodField()
    lines = PurchaseOrderLineSerializer(many=True, required=False)
    line_rates = serializers.ListField(child=serializers.DictField(), write_only=True, required=False)

    class Meta:
        model = PurchaseOrder
        fields = [
            "id",
            "order_number",
            "tenant_id",
            "date",
            "purchase_request",
            "purchase_request_id",
            "rfq",
            "quote",
            "quote_id",
            "supplier",
            "supplier_id",
            "warehouse",
            "warehouse_id",
            "request_number",
            "remarks",
            "gross_amount",
            "status",
            "issued_by",
            "issued_by_name",
            "lines",
            "line_rates",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "order_number",
            "tenant_id",
            "purchase_request",
            "rfq",
            "quote",
            "status",
            "issued_by",
            "gross_amount",
            "created_at",
        ]

    def get_request_number(self, obj):
        return obj.purchase_request.request_number

    def get_issued_by_name(self, obj):
        return _user_label(obj.issued_by)


class GoodsReceiptLineSerializer(serializers.ModelSerializer):
    purchase_order_line_id = serializers.UUIDField()
    item_name = serializers.SerializerMethodField()

    class Meta:
        model = GoodsReceiptLine
        fields = [
            "id",
            "purchase_order_line_id",
            "item_type",
            "item_name",
            "received_quantity",
            "accepted_quantity",
            "rejected_quantity",
            "rate",
            "amount",
        ]
        read_only_fields = ["id", "item_type", "item_name", "rate", "amount"]

    def get_item_name(self, obj):
        return _item_name(obj)


class GoodsReceiptSerializer(serializers.ModelSerializer):
    purchase_order_id = serializers.UUIDField(write_only=True)
    warehouse_id = serializers.UUIDField(write_only=True, required=False)
    warehouse = WarehouseMiniSerializer(read_only=True)
    order_number = serializers.SerializerMethodField()
    supplier_name = serializers.SerializerMethodField()
    received_by_name = serializers.SerializerMethodField()
    invoice_id = serializers.SerializerMethodField()
    invoice_number = serializers.SerializerMethodField()
    lines = GoodsReceiptLineSerializer(many=True)

    class Meta:
        model = GoodsReceipt
        fields = [
            "id",
            "receipt_number",
            "tenant_id",
            "date",
            "purchase_order",
            "purchase_order_id",
            "order_number",
            "supplier_name",
            "warehouse",
            "warehouse_id",
            "remarks",
            "received_by",
            "received_by_name",
            "invoice_id",
            "invoice_number",
            "lines",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "receipt_number",
            "tenant_id",
            "purchase_order",
            "received_by",
            "created_at",
        ]

    def get_order_number(self, obj):
        return obj.purchase_order.order_number

    def get_supplier_name(self, obj):
        return obj.purchase_order.supplier.business_name

    def get_received_by_name(self, obj):
        return _user_label(obj.received_by)

    def get_invoice_id(self, obj):
        invoice = getattr(obj, "purchase_invoice", None)
        if invoice and invoice.deleted_at is None:
            return str(invoice.id)
        return ""

    def get_invoice_number(self, obj):
        invoice = getattr(obj, "purchase_invoice", None)
        if invoice and invoice.deleted_at is None:
            return invoice.invoice_number
        return ""
