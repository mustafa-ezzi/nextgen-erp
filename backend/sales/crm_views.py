from django.db import transaction
from django.db.models import Prefetch
from django.utils.timezone import now
from rest_framework import filters, status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from accounts.access_control import SalesCrmAccessPermission
from accounts.audit import log_action
from accounts.audit_mixin import AuditedModelMixin
from accounts.roles import can_approve_quotations, user_has_full_module_access
from common.tenancy import get_request_tenant_filter
from inventory.pagination import StandardResultsSetPagination
from sales.crm_serializers import (
    QuotationConvertSerializer,
    QuotationDecisionSerializer,
    QuotationNoteWriteSerializer,
    SalesEnquirySerializer,
    SalesQuotationSerializer,
)
from sales.crm_services import (
    convert_quotation_to_order,
    create_project_from_quotation,
    decide_quotation,
    mark_quotation_submitted,
)
from sales.models import (
    SalesEnquiry,
    SalesQuotation,
    SalesQuotationLine,
    SalesQuotationNote,
)


def _quotation_queryset(request):
    queryset = (
        SalesQuotation.objects.filter(
            deleted_at__isnull=True,
            **get_request_tenant_filter(request),
        )
        .select_related(
            "enquiry",
            "customer",
            "warehouse",
            "salesman",
            "project",
            "sales_order",
            "created_by",
            "decided_by",
        )
        .prefetch_related(
            Prefetch(
                "lines",
                queryset=SalesQuotationLine.objects.filter(
                    deleted_at__isnull=True
                ).select_related("product"),
            ),
            Prefetch(
                "notes",
                queryset=SalesQuotationNote.objects.filter(
                    deleted_at__isnull=True
                ).select_related("created_by"),
            ),
        )
    )
    if not user_has_full_module_access(request.user):
        queryset = queryset.filter(created_by=request.user)
    return queryset


class SalesEnquiryViewSet(AuditedModelMixin, ModelViewSet):
    audit_entity_type = "sales_enquiry"
    audit_summary_fields = ("enquiry_number", "title", "status")
    serializer_class = SalesEnquirySerializer
    permission_classes = [SalesCrmAccessPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = [
        "enquiry_number",
        "title",
        "prospect_name",
        "prospect_business_name",
        "customer__business_name",
        "status",
    ]
    ordering = ["-created_at", "-date"]

    def get_queryset(self):
        queryset = SalesEnquiry.objects.filter(
            deleted_at__isnull=True,
            **get_request_tenant_filter(self.request),
        ).select_related("customer", "created_by")
        if not user_has_full_module_access(self.request.user):
            queryset = queryset.filter(created_by=self.request.user)
        status_filter = (self.request.query_params.get("status") or "").strip().upper()
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        return queryset.order_by("-created_at", "-date")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        enquiry = serializer.save()
        return Response(
            {
                "data": self.get_serializer(enquiry).data,
                "message": "Enquiry created",
            },
            status=status.HTTP_201_CREATED,
        )

    def perform_destroy(self, instance):
        if instance.status not in {SalesEnquiry.Status.OPEN, SalesEnquiry.Status.CANCELLED}:
            raise ValidationError("Only open enquiries can be deleted.")
        instance.deleted_at = now()
        instance.save(update_fields=["deleted_at", "updated_at"])

    @action(detail=True, methods=["post"])
    def lose(self, request, pk=None):
        enquiry = self.get_object()
        if enquiry.status in {SalesEnquiry.Status.WON, SalesEnquiry.Status.CANCELLED}:
            raise ValidationError("This enquiry cannot be marked lost.")
        enquiry.status = SalesEnquiry.Status.LOST
        enquiry.save(update_fields=["status", "updated_at"])
        log_action(
            request,
            action="UPDATE",
            entity_type="sales_enquiry",
            entity_id=str(enquiry.id),
            summary=f"Marked enquiry {enquiry.enquiry_number} as lost",
        )
        return Response({"data": self.get_serializer(enquiry).data, "message": "Enquiry marked lost"})

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        enquiry = self.get_object()
        if enquiry.status == SalesEnquiry.Status.WON:
            raise ValidationError("A won enquiry cannot be cancelled.")
        enquiry.status = SalesEnquiry.Status.CANCELLED
        enquiry.save(update_fields=["status", "updated_at"])
        return Response(
            {"data": self.get_serializer(enquiry).data, "message": "Enquiry cancelled"}
        )


class SalesQuotationViewSet(AuditedModelMixin, ModelViewSet):
    audit_entity_type = "sales_quotation"
    audit_summary_fields = ("quotation_number", "status")
    serializer_class = SalesQuotationSerializer
    permission_classes = [SalesCrmAccessPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = [
        "quotation_number",
        "customer__business_name",
        "enquiry__enquiry_number",
        "enquiry__title",
        "status",
        "remarks",
    ]
    ordering = ["-created_at", "-date"]

    def get_queryset(self):
        queryset = _quotation_queryset(self.request)
        status_filter = (self.request.query_params.get("status") or "").strip().upper()
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        elif (self.request.query_params.get("include_superseded") or "").lower() not in {
            "1",
            "true",
            "yes",
        }:
            queryset = queryset.exclude(status=SalesQuotation.Status.SUPERSEDED)
        enquiry_id = (self.request.query_params.get("enquiry_id") or "").strip()
        if enquiry_id:
            queryset = queryset.filter(enquiry_id=enquiry_id)
        return queryset.order_by("-created_at", "-date")

    def _serialize(self, quotation):
        instance = _quotation_queryset(self.request).get(id=quotation.id)
        return self.get_serializer(instance).data

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        quotation = serializer.save()
        return Response(
            {
                "data": self._serialize(quotation),
                "message": "Quotation created",
            },
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        quotation = serializer.save()
        return Response(
            {
                "data": self._serialize(quotation),
                "message": "Quotation updated",
            }
        )

    def perform_destroy(self, instance):
        if instance.status not in {
            SalesQuotation.Status.DRAFT,
            SalesQuotation.Status.REJECTED,
        }:
            raise ValidationError("Only draft or rejected quotations can be deleted.")
        instance.deleted_at = now()
        instance.save(update_fields=["deleted_at", "updated_at"])

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        quotation = self.get_object()
        mark_quotation_submitted(quotation)
        log_action(
            request,
            action="UPDATE",
            entity_type="sales_quotation",
            entity_id=str(quotation.id),
            summary=f"Submitted quotation {quotation.quotation_number} for approval",
        )
        return Response(
            {"data": self._serialize(quotation), "message": "Quotation submitted for approval"}
        )

    @action(detail=True, methods=["post"])
    def negotiate(self, request, pk=None):
        quotation = self.get_object()
        if quotation.status in {
            SalesQuotation.Status.APPROVED,
            SalesQuotation.Status.CONVERTED,
            SalesQuotation.Status.SUPERSEDED,
        }:
            raise ValidationError("This quotation can no longer be negotiated.")
        payload = QuotationNoteWriteSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        SalesQuotationNote.objects.create(
            tenant_id=quotation.tenant_id,
            quotation=quotation,
            note=payload.validated_data["note"],
            offered_amount=payload.validated_data.get("offered_amount"),
            created_by=request.user,
        )
        if quotation.status != SalesQuotation.Status.NEGOTIATING:
            quotation.status = SalesQuotation.Status.NEGOTIATING
            quotation.save(update_fields=["status", "updated_at"])
        return Response(
            {"data": self._serialize(quotation), "message": "Negotiation note added"}
        )

    @action(detail=True, methods=["post"])
    def revise(self, request, pk=None):
        quotation = self.get_object()
        if quotation.status in {
            SalesQuotation.Status.CONVERTED,
            SalesQuotation.Status.SUPERSEDED,
        }:
            raise ValidationError("This quotation cannot be revised.")
        with transaction.atomic():
            quotation.status = SalesQuotation.Status.SUPERSEDED
            quotation.save(update_fields=["status", "updated_at"])
            revised = SalesQuotation.objects.create(
                tenant_id=quotation.tenant_id,
                quotation_number=quotation.quotation_number,
                revision_number=quotation.revision_number + 1,
                date=quotation.date,
                valid_until=quotation.valid_until,
                enquiry=quotation.enquiry,
                customer=quotation.customer,
                warehouse=quotation.warehouse,
                salesman=quotation.salesman,
                remarks=quotation.remarks,
                terms=quotation.terms,
                quotation_discount=quotation.quotation_discount,
                gross_amount=quotation.gross_amount,
                net_amount=quotation.net_amount,
                created_by=request.user,
            )
            for line in quotation.lines.filter(deleted_at__isnull=True):
                SalesQuotationLine.objects.create(
                    tenant_id=quotation.tenant_id,
                    quotation=revised,
                    product=line.product,
                    description=line.description,
                    quantity=line.quantity,
                    rate=line.rate,
                    amount=line.amount,
                    discount=line.discount,
                    total_amount=line.total_amount,
                )
        return Response(
            {
                "data": self._serialize(revised),
                "message": f"Created revision {revised.revision_number}",
            },
            status=status.HTTP_201_CREATED,
        )

    def _assert_can_decide(self, request, quotation):
        if not can_approve_quotations(request.user):
            raise PermissionDenied("Only Super Admin or General Manager can approve quotations.")
        if quotation.created_by_id == request.user.id:
            raise ValidationError("You cannot approve or reject your own quotation.")

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        quotation = self.get_object()
        self._assert_can_decide(request, quotation)
        payload = QuotationDecisionSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        decide_quotation(
            quotation,
            request.user,
            approved=True,
            comment=payload.validated_data.get("comment") or "",
        )
        log_action(
            request,
            action="APPROVE",
            entity_type="sales_quotation",
            entity_id=str(quotation.id),
            summary=f"Approved quotation {quotation.quotation_number}",
        )
        return Response({"data": self._serialize(quotation), "message": "Quotation approved"})

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        quotation = self.get_object()
        self._assert_can_decide(request, quotation)
        payload = QuotationDecisionSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        reason = (
            payload.validated_data.get("reason")
            or payload.validated_data.get("comment")
            or ""
        ).strip()
        if not reason:
            raise ValidationError("Rejection reason is required.")
        decide_quotation(quotation, request.user, approved=False, comment=reason)
        log_action(
            request,
            action="REJECT",
            entity_type="sales_quotation",
            entity_id=str(quotation.id),
            summary=f"Rejected quotation {quotation.quotation_number}",
        )
        return Response({"data": self._serialize(quotation), "message": "Quotation rejected"})

    @action(detail=True, methods=["post"])
    def convert(self, request, pk=None):
        quotation = self.get_object()
        payload = QuotationConvertSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        order = convert_quotation_to_order(
            quotation,
            request,
            warehouse_id=payload.validated_data.get("warehouse_id"),
        )
        log_action(
            request,
            action="UPDATE",
            entity_type="sales_quotation",
            entity_id=str(quotation.id),
            summary=f"Converted quotation {quotation.quotation_number} to {order.order_number}",
        )
        return Response(
            {
                "data": self._serialize(quotation),
                "message": f"Sales order {order.order_number} created",
            }
        )

    @action(detail=True, methods=["post"], url_path="create-project")
    def create_project(self, request, pk=None):
        quotation = self.get_object()
        project = create_project_from_quotation(quotation, request)
        log_action(
            request,
            action="CREATE",
            entity_type="project",
            entity_id=str(project.id),
            summary=f"Created project {project.project_number} from {quotation.quotation_number}",
        )
        return Response(
            {
                "data": self._serialize(quotation),
                "message": f"Project {project.project_number} created",
            }
        )
