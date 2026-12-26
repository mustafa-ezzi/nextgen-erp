from rest_framework import serializers

from accounts.roles import can_approve_purchases
from common.tenancy import get_shared_tenant_ids
from inventory.inventory_ops_services import next_document_number
from inventory.models import (
    MaterialIssue,
    MaterialIssueLine,
    Product,
    RawMaterial,
    StockAdjustment,
    StockAdjustmentLine,
    StockTransfer,
    StockTransferLine,
    Warehouse,
)
from inventory.services import quantize_money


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


class InventoryOpsLineSerializer(serializers.ModelSerializer):
    product_id = serializers.UUIDField(required=False, allow_null=True)
    raw_material_id = serializers.UUIDField(required=False, allow_null=True)
    item_name = serializers.SerializerMethodField()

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
        else:
            if not product_id:
                raise serializers.ValidationError({"product_id": "Product is required."})
            if not Product.objects.filter(
                id=product_id, tenant_id__in=tenant_ids, deleted_at__isnull=True
            ).exists():
                raise serializers.ValidationError({"product_id": "Product not found."})
            attrs["raw_material_id"] = None
        attrs["item_type"] = item_type
        return attrs


class StockTransferLineSerializer(InventoryOpsLineSerializer):
    class Meta:
        model = StockTransferLine
        fields = ["id", "item_type", "product_id", "raw_material_id", "item_name", "quantity"]
        read_only_fields = ["id", "item_name"]


class MaterialIssueLineSerializer(InventoryOpsLineSerializer):
    class Meta:
        model = MaterialIssueLine
        fields = ["id", "item_type", "product_id", "raw_material_id", "item_name", "quantity"]
        read_only_fields = ["id", "item_name"]


class StockAdjustmentLineSerializer(InventoryOpsLineSerializer):
    class Meta:
        model = StockAdjustmentLine
        fields = [
            "id",
            "item_type",
            "product_id",
            "raw_material_id",
            "item_name",
            "direction",
            "quantity",
        ]
        read_only_fields = ["id", "item_name"]


class StockTransferSerializer(serializers.ModelSerializer):
    from_warehouse_id = serializers.UUIDField()
    to_warehouse_id = serializers.UUIDField()
    from_warehouse_name = serializers.CharField(source="from_warehouse.name", read_only=True)
    to_warehouse_name = serializers.CharField(source="to_warehouse.name", read_only=True)
    created_by_email = serializers.SerializerMethodField()
    lines = StockTransferLineSerializer(many=True)

    class Meta:
        model = StockTransfer
        fields = [
            "id",
            "tenant_id",
            "transfer_number",
            "date",
            "from_warehouse_id",
            "from_warehouse_name",
            "to_warehouse_id",
            "to_warehouse_name",
            "remarks",
            "created_by_email",
            "lines",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "tenant_id",
            "transfer_number",
            "from_warehouse_name",
            "to_warehouse_name",
            "created_by_email",
            "created_at",
        ]

    def get_created_by_email(self, obj):
        return _user_label(obj.created_by)

    def validate(self, attrs):
        request = self.context["request"]
        tenant_ids = get_shared_tenant_ids(request)
        from_warehouse_id = attrs.get("from_warehouse_id")
        to_warehouse_id = attrs.get("to_warehouse_id")
        if from_warehouse_id == to_warehouse_id:
            raise serializers.ValidationError("Choose two different stores for a transfer.")
        for field_name, warehouse_id in (
            ("from_warehouse_id", from_warehouse_id),
            ("to_warehouse_id", to_warehouse_id),
        ):
            if not Warehouse.objects.filter(
                id=warehouse_id, tenant_id__in=tenant_ids, deleted_at__isnull=True
            ).exists():
                raise serializers.ValidationError({field_name: "Store not found."})
        lines = attrs.get("lines") or []
        if not lines:
            raise serializers.ValidationError({"lines": "Add at least one item."})
        return attrs

    def create(self, validated_data):
        request = self.context["request"]
        lines_data = validated_data.pop("lines")
        tenant_id = request.tenant_id or request.user.tenant_id
        transfer = StockTransfer.objects.create(
            tenant_id=tenant_id,
            transfer_number=next_document_number(
                StockTransfer, tenant_id, "transfer_number", "TRF"
            ),
            created_by=request.user,
            **validated_data,
        )
        for line in lines_data:
            StockTransferLine.objects.create(tenant_id=tenant_id, transfer=transfer, **line)
        return transfer


class MaterialIssueSerializer(serializers.ModelSerializer):
    warehouse_id = serializers.UUIDField()
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    project_id = serializers.UUIDField(required=False, allow_null=True)
    created_by_email = serializers.SerializerMethodField()
    lines = MaterialIssueLineSerializer(many=True)

    class Meta:
        model = MaterialIssue
        fields = [
            "id",
            "tenant_id",
            "issue_number",
            "date",
            "warehouse_id",
            "warehouse_name",
            "project_id",
            "project_name",
            "remarks",
            "created_by_email",
            "lines",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "tenant_id",
            "issue_number",
            "warehouse_name",
            "created_by_email",
            "created_at",
        ]
        extra_kwargs = {"project_name": {"required": False, "allow_blank": True}}

    def get_created_by_email(self, obj):
        return _user_label(obj.created_by)

    def validate_project_name(self, value):
        return (value or "").strip()

    def validate(self, attrs):
        request = self.context["request"]
        tenant_ids = get_shared_tenant_ids(request)
        warehouse_id = attrs.get("warehouse_id")
        warehouse = Warehouse.objects.filter(
            id=warehouse_id, tenant_id__in=tenant_ids, deleted_at__isnull=True
        ).first()
        if not warehouse:
            raise serializers.ValidationError({"warehouse_id": "Store not found."})
        project_id = attrs.get("project_id") or getattr(warehouse, "project_id", None)
        if project_id:
            from projects.models import Project

            project = Project.objects.filter(
                id=project_id, tenant_id__in=tenant_ids, deleted_at__isnull=True
            ).first()
            if not project:
                raise serializers.ValidationError({"project_id": "Project not found."})
            attrs["project_id"] = project.id
            attrs["project_name"] = project.name
        elif warehouse.store_type == Warehouse.StoreType.PROJECT and not attrs.get("project_name"):
            attrs["project_name"] = warehouse.project_name
        if not attrs.get("project_name"):
            raise serializers.ValidationError({"project_name": "Project is required."})
        lines = attrs.get("lines") or []
        if not lines:
            raise serializers.ValidationError({"lines": "Add at least one item."})
        return attrs

    def create(self, validated_data):
        request = self.context["request"]
        lines_data = validated_data.pop("lines")
        tenant_id = request.tenant_id or request.user.tenant_id
        issue = MaterialIssue.objects.create(
            tenant_id=tenant_id,
            issue_number=next_document_number(MaterialIssue, tenant_id, "issue_number", "ISS"),
            created_by=request.user,
            **validated_data,
        )
        for line in lines_data:
            MaterialIssueLine.objects.create(tenant_id=tenant_id, issue=issue, **line)
        return issue


class StockAdjustmentSerializer(serializers.ModelSerializer):
    warehouse_id = serializers.UUIDField()
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    created_by_email = serializers.SerializerMethodField()
    decided_by_email = serializers.SerializerMethodField()
    can_decide = serializers.SerializerMethodField()
    lines = StockAdjustmentLineSerializer(many=True)

    class Meta:
        model = StockAdjustment
        fields = [
            "id",
            "tenant_id",
            "adjustment_number",
            "date",
            "warehouse_id",
            "warehouse_name",
            "reason",
            "status",
            "created_by_email",
            "decided_by_email",
            "decided_at",
            "decision_comment",
            "can_decide",
            "lines",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "tenant_id",
            "adjustment_number",
            "warehouse_name",
            "status",
            "created_by_email",
            "decided_by_email",
            "decided_at",
            "decision_comment",
            "can_decide",
            "created_at",
        ]

    def get_created_by_email(self, obj):
        return _user_label(obj.created_by)

    def get_decided_by_email(self, obj):
        return _user_label(obj.decided_by)

    def get_can_decide(self, obj):
        request = self.context.get("request")
        if not request:
            return False
        user = request.user
        return (
            can_approve_purchases(user)
            and obj.status == StockAdjustment.Status.PENDING
            and obj.created_by_id != user.id
        )

    def validate_reason(self, value):
        reason = (value or "").strip()
        if not reason:
            raise serializers.ValidationError("Reason is required.")
        return reason

    def validate(self, attrs):
        request = self.context["request"]
        tenant_ids = get_shared_tenant_ids(request)
        warehouse_id = attrs.get("warehouse_id")
        if not Warehouse.objects.filter(
            id=warehouse_id, tenant_id__in=tenant_ids, deleted_at__isnull=True
        ).exists():
            raise serializers.ValidationError({"warehouse_id": "Store not found."})
        lines = attrs.get("lines") or []
        if not lines:
            raise serializers.ValidationError({"lines": "Add at least one item."})
        return attrs

    def create(self, validated_data):
        request = self.context["request"]
        lines_data = validated_data.pop("lines")
        tenant_id = request.tenant_id or request.user.tenant_id
        adjustment = StockAdjustment.objects.create(
            tenant_id=tenant_id,
            adjustment_number=next_document_number(
                StockAdjustment, tenant_id, "adjustment_number", "ADJ"
            ),
            created_by=request.user,
            status=StockAdjustment.Status.PENDING,
            **validated_data,
        )
        for line in lines_data:
            StockAdjustmentLine.objects.create(
                tenant_id=tenant_id, adjustment=adjustment, **line
            )
        return adjustment


class InventoryDecisionSerializer(serializers.Serializer):
    comment = serializers.CharField(required=False, allow_blank=True)
