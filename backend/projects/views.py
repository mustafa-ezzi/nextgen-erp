from django.contrib.auth import get_user_model
from django.db.models import Prefetch, Q
from django.utils import timezone
from rest_framework import filters, status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet

from accounts.access_control import ProjectAccessPermission, filter_parties_for_user
from accounts.audit import log_action
from accounts.roles import user_has_full_module_access
from common.tenancy import get_request_tenant_filter, get_shared_tenant_ids
from inventory.models import Customer
from inventory.pagination import StandardResultsSetPagination
from projects.models import (
    Project,
    ProjectBudgetLine,
    ProjectDailyUpdate,
    ProjectExpense,
    ProjectPhoto,
    ProjectStage,
    ProjectTeamMember,
)
from projects.r2 import upload_project_photo
from projects.serializers import (
    ProjectBudgetLineSerializer,
    ProjectDailyUpdateSerializer,
    ProjectExpenseSerializer,
    ProjectListSerializer,
    ProjectPhotoSerializer,
    ProjectSerializer,
    ProjectStageSerializer,
    ProjectTeamMemberSerializer,
)
from projects.services import project_costing

User = get_user_model()


def _active_prefetch(model, related):
    return Prefetch(related, queryset=model.objects.filter(deleted_at__isnull=True))


class ProjectViewSet(ModelViewSet):
    permission_classes = [ProjectAccessPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter]
    search_fields = ["project_number", "name", "site_location", "customer__name"]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_serializer_class(self):
        if self.action == "list":
            return ProjectListSerializer
        return ProjectSerializer

    def get_queryset(self):
        queryset = (
            Project.objects.filter(
                deleted_at__isnull=True,
                **get_request_tenant_filter(self.request),
            )
            .select_related("customer", "project_manager", "created_by")
            .prefetch_related(
                Prefetch(
                    "team_members",
                    queryset=ProjectTeamMember.objects.filter(
                        deleted_at__isnull=True
                    ).select_related("user"),
                ),
                _active_prefetch(ProjectBudgetLine, "budget_lines"),
                _active_prefetch(ProjectStage, "stages"),
                Prefetch(
                    "expenses",
                    queryset=ProjectExpense.objects.filter(
                        deleted_at__isnull=True
                    ).select_related("created_by"),
                ),
                Prefetch(
                    "daily_updates",
                    queryset=ProjectDailyUpdate.objects.filter(
                        deleted_at__isnull=True
                    ).select_related("created_by"),
                ),
                Prefetch(
                    "photos",
                    queryset=ProjectPhoto.objects.filter(
                        deleted_at__isnull=True
                    ).select_related("uploaded_by"),
                ),
            )
        )
        user = self.request.user
        perms = set(getattr(user, "ui_permissions", None) or [])
        action = getattr(self, "action", "") or ""
        related_lookup = action == "options" and any(
            key in perms
            for key in ("inventory_ops", "procurement", "sales_invoices", "warehouses")
        )
        if not user_has_full_module_access(user) and not related_lookup:
            queryset = queryset.filter(
                Q(created_by=user)
                | Q(project_manager=user)
                | Q(team_members__user=user, team_members__deleted_at__isnull=True)
            ).distinct()
        status_filter = (self.request.query_params.get("status") or "").strip()
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        return queryset.order_by("-created_at")

    def _serialize(self, project):
        instance = self.get_queryset().get(id=project.id)
        return ProjectSerializer(instance, context={"request": self.request}).data

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        project = serializer.save()
        log_action(
            request,
            action="project.create",
            entity_type="project",
            entity_id=project.id,
            summary=f"Created project {project.project_number}",
        )
        return Response(
            {
                "data": self._serialize(project),
                "message": f"Project {project.project_number} created",
            },
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        project = self.get_object()
        serializer = self.get_serializer(project, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        project = serializer.save()
        log_action(
            request,
            action="project.update",
            entity_type="project",
            entity_id=project.id,
            summary=f"Updated project {project.project_number}",
        )
        return Response(
            {
                "data": self._serialize(project),
                "message": f"Project {project.project_number} updated",
            }
        )

    def retrieve(self, request, *args, **kwargs):
        project = self.get_object()
        return Response({"data": self._serialize(project)})

    def destroy(self, request, *args, **kwargs):
        project = self.get_object()
        project.deleted_at = timezone.now()
        project.save(update_fields=["deleted_at", "updated_at"])
        log_action(
            request,
            action="project.delete",
            entity_type="project",
            entity_id=project.id,
            summary=f"Deleted project {project.project_number}",
        )
        return Response({"message": f"Project {project.project_number} deleted"})

    @action(detail=False, methods=["get"])
    def options(self, request):
        rows = [
            {
                "id": str(project.id),
                "name": project.name,
                "project_number": project.project_number,
                "status": project.status,
                "tenant_id": project.tenant_id,
            }
            for project in self.get_queryset()
        ]
        return Response(rows)

    @action(detail=True, methods=["get"])
    def profitability(self, request, pk=None):
        project = self.get_object()
        return Response({"data": project_costing(project)})

    @action(detail=True, methods=["post"])
    def expenses(self, request, pk=None):
        project = self.get_object()
        serializer = ProjectExpenseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        expense = ProjectExpense.objects.create(
            tenant_id=project.tenant_id,
            project=project,
            created_by=request.user,
            **serializer.validated_data,
        )
        return Response(
            {
                "data": ProjectExpenseSerializer(expense).data,
                "message": "Project expense saved",
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], url_path="updates")
    def daily_updates(self, request, pk=None):
        project = self.get_object()
        serializer = ProjectDailyUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        update = ProjectDailyUpdate.objects.create(
            tenant_id=project.tenant_id,
            project=project,
            created_by=request.user,
            **serializer.validated_data,
        )
        if update.progress_percent is not None:
            project.progress_percent = update.progress_percent
            project.save(update_fields=["progress_percent", "updated_at"])
        return Response(
            {
                "data": ProjectDailyUpdateSerializer(update).data,
                "message": "Daily update saved",
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"])
    def photos(self, request, pk=None):
        project = self.get_object()
        uploaded = request.FILES.get("file")
        image_url = upload_project_photo(uploaded, project.tenant_id, project.id)
        daily_update_id = request.data.get("daily_update_id") or None
        daily_update = None
        if daily_update_id:
            daily_update = ProjectDailyUpdate.objects.filter(
                id=daily_update_id,
                project=project,
                deleted_at__isnull=True,
            ).first()
            if not daily_update:
                raise ValidationError({"daily_update_id": "Daily update not found."})
        photo = ProjectPhoto.objects.create(
            tenant_id=project.tenant_id,
            project=project,
            daily_update=daily_update,
            image_url=image_url,
            caption=(request.data.get("caption") or "").strip(),
            uploaded_by=request.user,
        )
        return Response(
            {
                "data": ProjectPhotoSerializer(photo).data,
                "message": "Photo uploaded",
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], url_path="stages")
    def add_stage(self, request, pk=None):
        project = self.get_object()
        serializer = ProjectStageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        stage = ProjectStage.objects.create(
            tenant_id=project.tenant_id,
            project=project,
            **serializer.validated_data,
        )
        return Response(
            {"data": ProjectStageSerializer(stage).data, "message": "Stage saved"},
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], url_path="budget-lines")
    def add_budget_line(self, request, pk=None):
        project = self.get_object()
        serializer = ProjectBudgetLineSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        line = ProjectBudgetLine.objects.create(
            tenant_id=project.tenant_id,
            project=project,
            **serializer.validated_data,
        )
        return Response(
            {
                "data": ProjectBudgetLineSerializer(line).data,
                "message": "Budget line saved",
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], url_path="team")
    def add_team_member(self, request, pk=None):
        project = self.get_object()
        serializer = ProjectTeamMemberSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        member, _created = ProjectTeamMember.objects.get_or_create(
            tenant_id=project.tenant_id,
            project=project,
            user_id=serializer.validated_data["user_id"],
            deleted_at=None,
            defaults={"role_label": serializer.validated_data.get("role_label") or ""},
        )
        if not _created:
            member.role_label = serializer.validated_data.get("role_label") or member.role_label
            member.save(update_fields=["role_label", "updated_at"])
        return Response(
            {
                "data": ProjectTeamMemberSerializer(member).data,
                "message": "Team member saved",
            },
            status=status.HTTP_201_CREATED,
        )


class ProjectLookupView(APIView):
    permission_classes = [ProjectAccessPermission]

    def get(self, request):
        kind = (request.query_params.get("kind") or "").strip()
        if kind == "customers":
            tenant_ids = get_shared_tenant_ids(request)
            queryset = Customer.objects.filter(
                tenant_id__in=tenant_ids, deleted_at__isnull=True
            )
            queryset = filter_parties_for_user(queryset, request.user)
            rows = [
                {
                    "id": str(customer.id),
                    "name": customer.business_name or customer.name,
                }
                for customer in queryset.order_by("name")
            ]
            return Response(rows)
        if kind == "users":
            tenant_ids = get_shared_tenant_ids(request)
            users = (
                User.objects.filter(
                    is_active=True,
                    allowed_dimensions__code__in=tenant_ids,
                )
                .distinct()
                .order_by("email")
            )
            rows = [
                {"id": user.id, "email": user.email or user.username, "name": user.username}
                for user in users
            ]
            return Response(rows)
        raise ValidationError({"kind": "Valid values are customers, users."})
