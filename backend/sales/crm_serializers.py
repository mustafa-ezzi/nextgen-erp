from decimal import Decimal

from django.db import transaction
from django.utils.timezone import now
from rest_framework import serializers

from accounts.roles import can_approve_quotations
from common.tenancy import get_shared_tenant_ids, shared_master_exists
from inventory.models import Customer, Product, Salesman, Warehouse
from sales.crm_services import (
    EDITABLE_QUOTATION_STATUSES,
    enquiry_party_name,
    next_prefixed_number,
    quotation_party_name,
    recalculate_quotation_totals,
)
from sales.models import (
    SalesEnquiry,
    SalesQuotation,
    SalesQuotationLine,
    SalesQuotationNote,
)
from sales.serializers import CustomerMiniSerializer, SalesmanMiniSerializer
from sales.services import quantize_money


def _user_label(user):
    if not user:
        return ""
    return (user.email or user.username or "").strip()


def _tenant_id(request):
    return getattr(request, "tenant_id", None) or request.user.tenant_id


class WarehouseMiniSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()


class SalesEnquirySerializer(serializers.ModelSerializer):
    customer = CustomerMiniSerializer(read_only=True)
    customer_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    created_by_email = serializers.SerializerMethodField()
    party_name = serializers.SerializerMethodField()

    class Meta:
        model = SalesEnquiry
        fields = [
            "id",
            "enquiry_number",
            "date",
            "title",
            "customer",
            "customer_id",
            "prospect_name",
            "prospect_business_name",
            "prospect_phone",
            "prospect_email",
            "prospect_address",
            "source",
            "remarks",
            "status",
            "created_by_email",
            "party_name",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "enquiry_number",
            "status",
            "created_by_email",
            "party_name",
            "created_at",
            "updated_at",
        ]

    def get_created_by_email(self, obj):
        return _user_label(obj.created_by)

    def get_party_name(self, obj):
        return enquiry_party_name(obj)

    def validate_customer_id(self, value):
        if not value:
            return None
        if not shared_master_exists(Customer, self.context["request"], value):
            raise serializers.ValidationError("Customer not found")
        return value

    def validate(self, attrs):
        customer_id = attrs.get("customer_id", getattr(self.instance, "customer_id", None))
        prospect_name = (
            attrs.get("prospect_name", getattr(self.instance, "prospect_name", "")) or ""
        ).strip()
        prospect_business = (
            attrs.get(
                "prospect_business_name",
                getattr(self.instance, "prospect_business_name", ""),
            )
            or ""
        ).strip()
        if not customer_id and not prospect_name and not prospect_business:
            raise serializers.ValidationError(
                "Select a customer or enter the prospect name."
            )
        title = (attrs.get("title", getattr(self.instance, "title", "")) or "").strip()
        if not title:
            raise serializers.ValidationError({"title": "Title is required."})
        attrs["title"] = title
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        request = self.context["request"]
        tenant_id = _tenant_id(request)
        customer_id = validated_data.pop("customer_id", None)
        enquiry = SalesEnquiry.objects.create(
            tenant_id=tenant_id,
            enquiry_number=next_prefixed_number(
                SalesEnquiry, tenant_id, "enquiry_number", "ENQ"
            ),
            customer_id=customer_id,
            created_by=request.user,
            **validated_data,
        )
        return enquiry

    @transaction.atomic
    def update(self, instance, validated_data):
        if instance.status not in {SalesEnquiry.Status.OPEN, SalesEnquiry.Status.QUOTED}:
            raise serializers.ValidationError("Only open or quoted enquiries can be edited.")
        customer_id = validated_data.pop("customer_id", serializers.empty)
        if customer_id is not serializers.empty:
            instance.customer_id = customer_id
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()
        return instance


class SalesQuotationLineSerializer(serializers.ModelSerializer):
    product_id = serializers.UUIDField(required=False, allow_null=True)
    product_name = serializers.SerializerMethodField()

    class Meta:
        model = SalesQuotationLine
        fields = [
            "id",
            "product_id",
            "product_name",
            "description",
            "quantity",
            "rate",
            "amount",
            "discount",
            "total_amount",
        ]
        read_only_fields = ["id", "product_name", "amount", "total_amount"]

    def get_product_name(self, obj):
        if obj.product_id and obj.product:
            return obj.product.name
        return obj.description or ""

    def validate_product_id(self, value):
        if not value:
            return None
        tenant_ids = get_shared_tenant_ids(self.context["request"])
        if not Product.objects.filter(
            id=value,
            tenant_id__in=tenant_ids,
            deleted_at__isnull=True,
        ).exists():
            raise serializers.ValidationError("Product not found")
        return value

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError("Quantity must be greater than 0")
        return quantize_money(value)

    def validate_rate(self, value):
        if value < 0:
            raise serializers.ValidationError("Rate cannot be negative")
        return quantize_money(value)

    def validate_discount(self, value):
        if value < 0:
            raise serializers.ValidationError("Discount cannot be negative")
        return quantize_money(value)

    def validate(self, attrs):
        product_id = attrs.get("product_id")
        description = (attrs.get("description") or "").strip()
        if not product_id and not description:
            raise serializers.ValidationError("Each line needs a product or description.")
        quantity = quantize_money(attrs.get("quantity", 0))
        rate = quantize_money(attrs.get("rate", 0))
        discount = quantize_money(attrs.get("discount", 0))
        amount = quantize_money(quantity * rate)
        if discount > amount:
            raise serializers.ValidationError({"discount": "Discount cannot exceed line amount."})
        attrs["description"] = description
        attrs["amount"] = amount
        attrs["total_amount"] = quantize_money(amount - discount)
        return attrs


class SalesQuotationNoteSerializer(serializers.ModelSerializer):
    created_by_email = serializers.SerializerMethodField()

    class Meta:
        model = SalesQuotationNote
        fields = ["id", "note", "offered_amount", "created_by_email", "created_at"]
        read_only_fields = ["id", "created_by_email", "created_at"]

    def get_created_by_email(self, obj):
        return _user_label(obj.created_by)


class SalesQuotationSerializer(serializers.ModelSerializer):
    enquiry = serializers.SerializerMethodField()
    enquiry_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    customer = CustomerMiniSerializer(read_only=True)
    customer_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    warehouse = WarehouseMiniSerializer(read_only=True)
    warehouse_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    salesman = SalesmanMiniSerializer(read_only=True)
    salesman_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    lines = SalesQuotationLineSerializer(many=True)
    notes = SalesQuotationNoteSerializer(many=True, read_only=True)
    created_by_email = serializers.SerializerMethodField()
    decided_by_email = serializers.SerializerMethodField()
    party_name = serializers.SerializerMethodField()
    can_approve = serializers.SerializerMethodField()
    project_number = serializers.SerializerMethodField()
    sales_order_number = serializers.SerializerMethodField()

    class Meta:
        model = SalesQuotation
        fields = [
            "id",
            "quotation_number",
            "revision_number",
            "date",
            "valid_until",
            "enquiry",
            "enquiry_id",
            "customer",
            "customer_id",
            "warehouse",
            "warehouse_id",
            "salesman",
            "salesman_id",
            "project",
            "project_number",
            "sales_order",
            "sales_order_number",
            "remarks",
            "terms",
            "quotation_discount",
            "gross_amount",
            "net_amount",
            "status",
            "created_by_email",
            "decided_by_email",
            "decision_comment",
            "party_name",
            "can_approve",
            "lines",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "quotation_number",
            "revision_number",
            "project",
            "project_number",
            "sales_order",
            "sales_order_number",
            "gross_amount",
            "net_amount",
            "status",
            "created_by_email",
            "decided_by_email",
            "decision_comment",
            "party_name",
            "can_approve",
            "notes",
            "created_at",
            "updated_at",
        ]

    def get_enquiry(self, obj):
        if not obj.enquiry_id:
            return None
        return {
            "id": str(obj.enquiry.id),
            "enquiry_number": obj.enquiry.enquiry_number,
            "title": obj.enquiry.title,
        }

    def get_created_by_email(self, obj):
        return _user_label(obj.created_by)

    def get_decided_by_email(self, obj):
        return _user_label(obj.decided_by)

    def get_party_name(self, obj):
        return quotation_party_name(obj)

    def get_can_approve(self, obj):
        request = self.context.get("request")
        if not request:
            return False
        return (
            can_approve_quotations(request.user)
            and obj.created_by_id != request.user.id
            and obj.status
            in {
                SalesQuotation.Status.PENDING_APPROVAL,
                SalesQuotation.Status.NEGOTIATING,
            }
        )

    def get_project_number(self, obj):
        return obj.project.project_number if obj.project_id and obj.project else ""

    def get_sales_order_number(self, obj):
        return obj.sales_order.order_number if obj.sales_order_id and obj.sales_order else ""

    def validate_customer_id(self, value):
        if not value:
            return None
        if not shared_master_exists(Customer, self.context["request"], value):
            raise serializers.ValidationError("Customer not found")
        return value

    def validate_warehouse_id(self, value):
        if not value:
            return None
        if not shared_master_exists(Warehouse, self.context["request"], value):
            raise serializers.ValidationError("Warehouse not found")
        return value

    def validate_salesman_id(self, value):
        if not value:
            return None
        if not shared_master_exists(Salesman, self.context["request"], value):
            raise serializers.ValidationError("Salesman not found")
        return value

    def validate_enquiry_id(self, value):
        if not value:
            return None
        request = self.context["request"]
        queryset = SalesEnquiry.objects.filter(
            id=value,
            deleted_at__isnull=True,
            tenant_id__in=get_shared_tenant_ids(request),
        )
        if not queryset.exists():
            raise serializers.ValidationError("Enquiry not found")
        return value

    def validate_quotation_discount(self, value):
        if value < 0:
            raise serializers.ValidationError("Discount cannot be negative")
        return quantize_money(value)

    def validate_lines(self, value):
        if not value:
            raise serializers.ValidationError("At least one quotation line is required.")
        return value

    def _save_lines(self, quotation, lines_data):
        for line_data in lines_data:
            SalesQuotationLine.objects.create(
                tenant_id=quotation.tenant_id,
                quotation=quotation,
                product_id=line_data.get("product_id"),
                description=line_data.get("description") or "",
                quantity=line_data["quantity"],
                rate=line_data["rate"],
                amount=line_data["amount"],
                discount=line_data["discount"],
                total_amount=line_data["total_amount"],
            )

    @transaction.atomic
    def create(self, validated_data):
        request = self.context["request"]
        tenant_id = _tenant_id(request)
        lines_data = validated_data.pop("lines", [])
        enquiry_id = validated_data.pop("enquiry_id", None)
        customer_id = validated_data.pop("customer_id", None)
        warehouse_id = validated_data.pop("warehouse_id", None)
        salesman_id = validated_data.pop("salesman_id", None)

        enquiry = None
        if enquiry_id:
            enquiry = SalesEnquiry.objects.get(id=enquiry_id)
            if not customer_id:
                customer_id = enquiry.customer_id

        quotation = SalesQuotation.objects.create(
            tenant_id=tenant_id,
            quotation_number=next_prefixed_number(
                SalesQuotation, tenant_id, "quotation_number", "QT"
            ),
            revision_number=1,
            enquiry=enquiry,
            customer_id=customer_id,
            warehouse_id=warehouse_id,
            salesman_id=salesman_id,
            created_by=request.user,
            **validated_data,
        )
        self._save_lines(quotation, lines_data)
        recalculate_quotation_totals(quotation)
        if enquiry and enquiry.status == SalesEnquiry.Status.OPEN:
            enquiry.status = SalesEnquiry.Status.QUOTED
            enquiry.save(update_fields=["status", "updated_at"])
        return quotation

    @transaction.atomic
    def update(self, instance, validated_data):
        if instance.status not in EDITABLE_QUOTATION_STATUSES:
            raise serializers.ValidationError("This quotation cannot be edited in its current status.")
        lines_data = validated_data.pop("lines", None)
        enquiry_id = validated_data.pop("enquiry_id", serializers.empty)
        customer_id = validated_data.pop("customer_id", serializers.empty)
        warehouse_id = validated_data.pop("warehouse_id", serializers.empty)
        salesman_id = validated_data.pop("salesman_id", serializers.empty)
        if enquiry_id is not serializers.empty:
            instance.enquiry_id = enquiry_id
        if customer_id is not serializers.empty:
            instance.customer_id = customer_id
        if warehouse_id is not serializers.empty:
            instance.warehouse_id = warehouse_id
        if salesman_id is not serializers.empty:
            instance.salesman_id = salesman_id
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()
        if lines_data is not None:
            instance.lines.filter(deleted_at__isnull=True).update(deleted_at=now())
            self._save_lines(instance, lines_data)
        recalculate_quotation_totals(instance)
        return instance


class QuotationDecisionSerializer(serializers.Serializer):
    comment = serializers.CharField(required=False, allow_blank=True, default="")
    reason = serializers.CharField(required=False, allow_blank=True, default="")


class QuotationNoteWriteSerializer(serializers.Serializer):
    note = serializers.CharField()
    offered_amount = serializers.DecimalField(
        max_digits=14, decimal_places=4, required=False, allow_null=True
    )

    def validate_note(self, value):
        note = (value or "").strip()
        if not note:
            raise serializers.ValidationError("Note is required.")
        return note

    def validate_offered_amount(self, value):
        if value is None:
            return None
        if value < 0:
            raise serializers.ValidationError("Offered amount cannot be negative.")
        return quantize_money(value)


class QuotationConvertSerializer(serializers.Serializer):
    warehouse_id = serializers.UUIDField(required=False, allow_null=True)
