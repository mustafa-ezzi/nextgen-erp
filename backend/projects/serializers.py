from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework import serializers

from accounts.roles import resolve_company_role
from common.tenancy import get_shared_tenant_ids
from inventory.models import Customer
from inventory.services import quantize_money
from projects.models import (
    Project,
    ProjectBudgetLine,
    ProjectDailyUpdate,
    ProjectExpense,
    ProjectPhoto,
    ProjectStage,
    ProjectTeamMember,
)
from projects.services import next_project_number, project_costing

User = get_user_model()


def _user_label(user):
    if not user:
        return ""
    return (user.email or user.username or "").strip()


def _tenant_id(request):
    return getattr(request, "tenant_id", None) or request.user.tenant_id


class ProjectTeamMemberSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField()
    user_email = serializers.SerializerMethodField()
    user_role = serializers.SerializerMethodField()

    class Meta:
        model = ProjectTeamMember
        fields = ["id", "user_id", "user_email", "user_role", "role_label"]
        read_only_fields = ["id", "user_email", "user_role"]

    def get_user_email(self, obj):
        return _user_label(obj.user)

    def get_user_role(self, obj):
        return resolve_company_role(obj.user)


class ProjectBudgetLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectBudgetLine
        fields = ["id", "category", "description", "amount"]
        read_only_fields = ["id"]

    def validate_amount(self, value):
        amount = quantize_money(value)
        if amount < 0:
            raise serializers.ValidationError("Amount cannot be negative.")
        return amount

    def validate_description(self, value):
        description = (value or "").strip()
        if not description:
            raise serializers.ValidationError("Description is required.")
        return description


class ProjectStageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectStage
        fields = [
            "id",
            "name",
            "sort_order",
            "status",
            "progress_percent",
            "planned_start",
            "planned_end",
        ]
        read_only_fields = ["id"]

    def validate_name(self, value):
        name = (value or "").strip()
        if not name:
            raise serializers.ValidationError("Stage name is required.")
        return name


class ProjectExpenseSerializer(serializers.ModelSerializer):
    created_by_email = serializers.SerializerMethodField()

    class Meta:
        model = ProjectExpense
        fields = [
            "id",
            "date",
            "category",
            "description",
            "amount",
            "created_by_email",
            "created_at",
        ]
        read_only_fields = ["id", "created_by_email", "created_at"]

    def get_created_by_email(self, obj):
        return _user_label(obj.created_by)

    def validate_amount(self, value):
        amount = quantize_money(value)
        if amount <= 0:
            raise serializers.ValidationError("Amount must be greater than 0.")
        return amount

    def validate_description(self, value):
        description = (value or "").strip()
        if not description:
            raise serializers.ValidationError("Description is required.")
        return description


class ProjectDailyUpdateSerializer(serializers.ModelSerializer):
    created_by_email = serializers.SerializerMethodField()

    class Meta:
        model = ProjectDailyUpdate
        fields = [
            "id",
            "date",
            "work_done",
            "progress_percent",
            "remarks",
            "created_by_email",
            "created_at",
        ]
        read_only_fields = ["id", "created_by_email", "created_at"]

    def get_created_by_email(self, obj):
        return _user_label(obj.created_by)

    def validate_work_done(self, value):
        work_done = (value or "").strip()
        if not work_done:
            raise serializers.ValidationError("Work done is required.")
        return work_done


class ProjectPhotoSerializer(serializers.ModelSerializer):
    uploaded_by_email = serializers.SerializerMethodField()
    daily_update_id = serializers.UUIDField(required=False, allow_null=True)

    class Meta:
        model = ProjectPhoto
        fields = [
            "id",
            "image_url",
            "caption",
            "daily_update_id",
            "uploaded_by_email",
            "created_at",
        ]
        read_only_fields = ["id", "image_url", "uploaded_by_email", "created_at"]

    def get_uploaded_by_email(self, obj):
        return _user_label(obj.uploaded_by)


class ProjectListSerializer(serializers.ModelSerializer):
    customer_id = serializers.UUIDField(required=False, allow_null=True)
    customer_name = serializers.SerializerMethodField()
    project_manager_id = serializers.IntegerField(required=False, allow_null=True)
    project_manager_email = serializers.SerializerMethodField()
    actual_cost = serializers.SerializerMethodField()
    billed_amount = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = [
            "id",
            "tenant_id",
            "project_number",
            "name",
            "customer_id",
            "customer_name",
            "site_location",
            "project_manager_id",
            "project_manager_email",
            "start_date",
            "end_date",
            "status",
            "progress_percent",
            "budget_amount",
            "estimated_cost",
            "contract_value",
            "actual_cost",
            "billed_amount",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "tenant_id",
            "project_number",
            "customer_name",
            "project_manager_email",
            "actual_cost",
            "billed_amount",
            "created_at",
        ]

    def get_customer_name(self, obj):
        if not obj.customer_id or not obj.customer:
            return ""
        return obj.customer.business_name or obj.customer.name or ""

    def get_project_manager_email(self, obj):
        return _user_label(obj.project_manager)

    def get_actual_cost(self, obj):
        return project_costing(obj)["actual_cost"]

    def get_billed_amount(self, obj):
        return project_costing(obj)["billed_amount"]


class ProjectSerializer(ProjectListSerializer):
    description = serializers.CharField(required=False, allow_blank=True)
    team_members = ProjectTeamMemberSerializer(many=True, required=False)
    budget_lines = ProjectBudgetLineSerializer(many=True, required=False)
    stages = ProjectStageSerializer(many=True, required=False)
    expenses = serializers.SerializerMethodField()
    daily_updates = serializers.SerializerMethodField()
    photos = serializers.SerializerMethodField()
    costing = serializers.SerializerMethodField()
    created_by_email = serializers.SerializerMethodField()

    class Meta(ProjectListSerializer.Meta):
        fields = ProjectListSerializer.Meta.fields + [
            "description",
            "team_members",
            "budget_lines",
            "stages",
            "expenses",
            "daily_updates",
            "photos",
            "costing",
            "created_by_email",
        ]
        read_only_fields = ProjectListSerializer.Meta.read_only_fields + [
            "expenses",
            "daily_updates",
            "photos",
            "costing",
            "created_by_email",
        ]

    def get_created_by_email(self, obj):
        return _user_label(obj.created_by)

    def get_expenses(self, obj):
        rows = obj.expenses.filter(deleted_at__isnull=True)
        return ProjectExpenseSerializer(rows, many=True).data

    def get_daily_updates(self, obj):
        rows = obj.daily_updates.filter(deleted_at__isnull=True)
        return ProjectDailyUpdateSerializer(rows, many=True).data

    def get_photos(self, obj):
        rows = obj.photos.filter(deleted_at__isnull=True)
        return ProjectPhotoSerializer(rows, many=True).data

    def get_costing(self, obj):
        return project_costing(obj)

    def validate_name(self, value):
        name = (value or "").strip()
        if not name:
            raise serializers.ValidationError("Project name is required.")
        return name

    def validate_progress_percent(self, value):
        progress = Decimal(str(value or 0))
        if progress < 0 or progress > 100:
            raise serializers.ValidationError("Progress must be between 0 and 100.")
        return progress

    def validate(self, attrs):
        request = self.context["request"]
        tenant_ids = get_shared_tenant_ids(request)
        customer_id = attrs.get("customer_id", getattr(self.instance, "customer_id", None))
        if customer_id and not Customer.objects.filter(
            id=customer_id, tenant_id__in=tenant_ids, deleted_at__isnull=True
        ).exists():
            raise serializers.ValidationError({"customer_id": "Customer not found."})
        manager_id = attrs.get(
            "project_manager_id", getattr(self.instance, "project_manager_id", None)
        )
        if manager_id and not User.objects.filter(id=manager_id, is_active=True).exists():
            raise serializers.ValidationError(
                {"project_manager_id": "Project manager not found."}
            )
        start_date = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end_date = attrs.get("end_date", getattr(self.instance, "end_date", None))
        if start_date and end_date and end_date < start_date:
            raise serializers.ValidationError(
                {"end_date": "End date cannot be before the start date."}
            )
        return attrs

    def _save_nested(self, project, team_members, budget_lines, stages):
        if team_members is not None:
            project.team_members.filter(deleted_at__isnull=True).delete()
            seen = set()
            for row in team_members:
                user_id = row.get("user_id")
                if not user_id or user_id in seen:
                    continue
                if not User.objects.filter(id=user_id, is_active=True).exists():
                    raise serializers.ValidationError(
                        {"team_members": "One or more team members were not found."}
                    )
                seen.add(user_id)
                ProjectTeamMember.objects.create(
                    tenant_id=project.tenant_id,
                    project=project,
                    user_id=user_id,
                    role_label=(row.get("role_label") or "").strip(),
                )
        if budget_lines is not None:
            project.budget_lines.filter(deleted_at__isnull=True).delete()
            for row in budget_lines:
                ProjectBudgetLine.objects.create(
                    tenant_id=project.tenant_id,
                    project=project,
                    category=row.get("category") or "OTHER",
                    description=row.get("description") or "",
                    amount=row.get("amount") or 0,
                )
        if stages is not None:
            project.stages.filter(deleted_at__isnull=True).delete()
            for index, row in enumerate(stages):
                ProjectStage.objects.create(
                    tenant_id=project.tenant_id,
                    project=project,
                    name=row.get("name") or "",
                    sort_order=row.get("sort_order", index),
                    status=row.get("status") or "PENDING",
                    progress_percent=row.get("progress_percent") or 0,
                    planned_start=row.get("planned_start"),
                    planned_end=row.get("planned_end"),
                )

    def create(self, validated_data):
        request = self.context["request"]
        tenant_id = _tenant_id(request)
        team_members = validated_data.pop("team_members", [])
        budget_lines = validated_data.pop("budget_lines", [])
        stages = validated_data.pop("stages", [])
        project = Project.objects.create(
            tenant_id=tenant_id,
            project_number=next_project_number(tenant_id),
            created_by=request.user,
            **validated_data,
        )
        self._save_nested(project, team_members, budget_lines, stages)
        return project

    def update(self, instance, validated_data):
        team_members = validated_data.pop("team_members", None)
        budget_lines = validated_data.pop("budget_lines", None)
        stages = validated_data.pop("stages", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()
        self._save_nested(instance, team_members, budget_lines, stages)
        return instance
