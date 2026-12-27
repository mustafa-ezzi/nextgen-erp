from rest_framework import serializers

from inventory.models import Customer
from portal.models import CustomerPortalAccess, PortalDocument, PortalNotification
from portal.services import create_portal_access
from projects.models import Project, ProjectDailyUpdate, ProjectPhoto, ProjectStage
from sales.models import SalesQuotation, SalesQuotationLine


class PortalAccessSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source="customer.business_name", read_only=True)
    customer_id = serializers.UUIDField(source="customer.id", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = CustomerPortalAccess
        fields = [
            "id",
            "customer_id",
            "customer_name",
            "email",
            "phone_number",
            "is_active",
            "created_at",
        ]
        read_only_fields = fields


class PortalAccessCreateSerializer(serializers.Serializer):
    customer_id = serializers.UUIDField()
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=6)
    phone_number = serializers.CharField(required=False, allow_blank=True)

    def validate_customer_id(self, value):
        request = self.context["request"]
        tenant_id = getattr(request, "tenant_id", None) or request.user.tenant_id
        customer = Customer.objects.filter(
            id=value,
            tenant_id=tenant_id,
            deleted_at__isnull=True,
        ).first()
        if not customer:
            raise serializers.ValidationError("Customer not found.")
        self.context["customer"] = customer
        return value

    def create(self, validated_data):
        customer = self.context["customer"]
        return create_portal_access(
            customer=customer,
            email=validated_data["email"],
            password=validated_data["password"],
            phone_number=validated_data.get("phone_number") or "",
            created_by=self.context["request"].user,
        )


class PortalOtpRequestSerializer(serializers.Serializer):
    phone_number = serializers.CharField()


class PortalOtpVerifySerializer(serializers.Serializer):
    phone_number = serializers.CharField()
    code = serializers.CharField(min_length=4, max_length=8)


class PortalLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()


class PortalNotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = PortalNotification
        fields = [
            "id",
            "kind",
            "title",
            "body",
            "link_path",
            "read_at",
            "created_at",
        ]
        read_only_fields = fields


class PortalDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = PortalDocument
        fields = [
            "id",
            "customer",
            "project",
            "quotation",
            "title",
            "document_type",
            "file_url",
            "notes",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class PortalDocumentWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = PortalDocument
        fields = [
            "id",
            "customer",
            "project",
            "quotation",
            "title",
            "document_type",
            "file_url",
            "notes",
        ]
        read_only_fields = ["id"]

    def create(self, validated_data):
        document = PortalDocument.objects.create(
            **validated_data,
            tenant_id=validated_data["customer"].tenant_id,
            shared_by=self.context["request"].user,
        )
        from portal.services import notify_client

        notify_client(
            document.customer,
            title=f"New document: {document.title}",
            body=document.notes or "A document was shared with you.",
            link_path="/portal/documents",
            kind=PortalNotification.Kind.DOCUMENT,
        )
        return document


class PortalStageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectStage
        fields = ["id", "name", "sort_order", "status", "progress_percent", "planned_start", "planned_end"]


class PortalPhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectPhoto
        fields = ["id", "image_url", "caption", "created_at"]


class PortalDailyUpdateSerializer(serializers.ModelSerializer):
    photos = PortalPhotoSerializer(many=True, read_only=True)

    class Meta:
        model = ProjectDailyUpdate
        fields = ["id", "date", "work_done", "progress_percent", "remarks", "photos"]


class PortalProjectListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = [
            "id",
            "project_number",
            "name",
            "site_location",
            "status",
            "progress_percent",
            "start_date",
            "end_date",
        ]


class PortalProjectDetailSerializer(PortalProjectListSerializer):
    stages = PortalStageSerializer(many=True, read_only=True)
    daily_updates = PortalDailyUpdateSerializer(many=True, read_only=True)
    photos = PortalPhotoSerializer(many=True, read_only=True)

    class Meta(PortalProjectListSerializer.Meta):
        fields = PortalProjectListSerializer.Meta.fields + [
            "description",
            "stages",
            "daily_updates",
            "photos",
        ]


class PortalQuotationLineSerializer(serializers.ModelSerializer):
    product_name = serializers.SerializerMethodField()

    class Meta:
        model = SalesQuotationLine
        fields = ["description", "product_name", "quantity", "rate", "total_amount"]

    def get_product_name(self, obj):
        if obj.product_id:
            return obj.product.name
        return obj.description or ""


class PortalQuotationSerializer(serializers.ModelSerializer):
    lines = PortalQuotationLineSerializer(many=True, read_only=True)

    class Meta:
        model = SalesQuotation
        fields = [
            "id",
            "quotation_number",
            "revision_number",
            "date",
            "valid_until",
            "status",
            "net_amount",
            "terms",
            "remarks",
            "lines",
        ]