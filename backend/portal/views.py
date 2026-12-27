from django.utils import timezone
from rest_framework import filters, status
from rest_framework.decorators import action
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet, ReadOnlyModelViewSet

from accounts.roles import is_portal_client
from accounts.services import build_tokens_for_user
from inventory.pagination import StandardResultsSetPagination
from portal.models import CustomerPortalAccess, PortalDocument, PortalNotification
from portal.permissions import PortalClientPermission, PortalStaffPermission
from portal.serializers import (
    PortalAccessCreateSerializer,
    PortalAccessSerializer,
    PortalDocumentSerializer,
    PortalDocumentWriteSerializer,
    PortalLoginSerializer,
    PortalNotificationSerializer,
    PortalOtpRequestSerializer,
    PortalOtpVerifySerializer,
    PortalProjectDetailSerializer,
    PortalProjectListSerializer,
    PortalQuotationSerializer,
)
from portal.services import get_active_portal_access, issue_portal_otp, verify_portal_otp
from projects.models import Project
from sales.models import SalesQuotation


def _customer_for_request(request):
    access = get_active_portal_access(request.user)
    if not access:
        raise PermissionDenied("Client portal access is not active.")
    return access.customer


CLIENT_QUOTATION_STATUSES = (
    SalesQuotation.Status.APPROVED,
    SalesQuotation.Status.NEGOTIATING,
    SalesQuotation.Status.CONVERTED,
)


class PortalLoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PortalLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        from django.contrib.auth import get_user_model

        User = get_user_model()
        email = serializer.validated_data["email"].strip().lower()
        password = serializer.validated_data["password"]
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise AuthenticationFailed("Invalid credentials")
        if not user.check_password(password):
            raise AuthenticationFailed("Invalid credentials")
        if not is_portal_client(user):
            raise AuthenticationFailed("Use the main ERP login for staff accounts.")
        if not get_active_portal_access(user):
            raise AuthenticationFailed("Client portal access is disabled.")
        return Response(build_tokens_for_user(user), status=status.HTTP_200_OK)


class PortalOtpRequestView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PortalOtpRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = issue_portal_otp(serializer.validated_data["phone_number"])
        return Response(result, status=status.HTTP_200_OK)


class PortalOtpVerifyView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PortalOtpVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = verify_portal_otp(
            serializer.validated_data["phone_number"],
            serializer.validated_data["code"],
        )
        return Response(payload, status=status.HTTP_200_OK)


class PortalMeView(APIView):
    permission_classes = [PortalClientPermission]

    def get(self, request):
        access = get_active_portal_access(request.user)
        customer = access.customer
        unread = PortalNotification.objects.filter(
            customer=customer,
            deleted_at__isnull=True,
            read_at__isnull=True,
        ).count()
        return Response(
            {
                "customer": {
                    "id": str(customer.id),
                    "name": customer.business_name,
                    "email": customer.email or request.user.email,
                    "phone_number": access.phone_number,
                },
                "unread_notifications": unread,
            }
        )


class PortalAccessViewSet(ModelViewSet):
    serializer_class = PortalAccessSerializer
    permission_classes = [PortalStaffPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter]
    search_fields = ["customer__business_name", "user__email", "phone_number"]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        tenant_id = getattr(self.request, "tenant_id", None) or self.request.user.tenant_id
        return CustomerPortalAccess.objects.filter(
            tenant_id=tenant_id,
            deleted_at__isnull=True,
        ).select_related("customer", "user")

    def get_serializer_class(self):
        if self.action == "create":
            return PortalAccessCreateSerializer
        return PortalAccessSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        access = serializer.save()
        return Response(
            PortalAccessSerializer(access).data,
            status=status.HTTP_201_CREATED,
        )

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        is_active = request.data.get("is_active")
        if is_active is not None:
            instance.is_active = bool(is_active)
            instance.save(update_fields=["is_active", "updated_at"])
        return Response(PortalAccessSerializer(instance).data)


class PortalStaffDocumentViewSet(ModelViewSet):
    serializer_class = PortalDocumentWriteSerializer
    permission_classes = [PortalStaffPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter]
    search_fields = ["title", "customer__business_name"]

    def get_queryset(self):
        tenant_id = getattr(self.request, "tenant_id", None) or self.request.user.tenant_id
        return PortalDocument.objects.filter(
            tenant_id=tenant_id,
            deleted_at__isnull=True,
        ).select_related("customer", "project", "quotation")

    def perform_destroy(self, instance):
        instance.deleted_at = timezone.now()
        instance.save(update_fields=["deleted_at", "updated_at"])


class PortalProjectViewSet(ReadOnlyModelViewSet):
    permission_classes = [PortalClientPermission]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter]
    search_fields = ["project_number", "name", "site_location"]

    def get_queryset(self):
        customer = _customer_for_request(self.request)
        return (
            Project.objects.filter(
                customer=customer,
                deleted_at__isnull=True,
            )
            .prefetch_related("stages", "daily_updates__photos", "photos")
            .order_by("-created_at")
        )

    def get_serializer_class(self):
        if self.action == "retrieve":
            return PortalProjectDetailSerializer
        return PortalProjectListSerializer


class PortalQuotationViewSet(ReadOnlyModelViewSet):
    permission_classes = [PortalClientPermission]
    serializer_class = PortalQuotationSerializer
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter]
    search_fields = ["quotation_number", "remarks"]

    def get_queryset(self):
        customer = _customer_for_request(self.request)
        return (
            SalesQuotation.objects.filter(
                customer=customer,
                deleted_at__isnull=True,
                status__in=CLIENT_QUOTATION_STATUSES,
            )
            .prefetch_related("lines")
            .order_by("-date", "-created_at")
        )


class PortalDocumentViewSet(ReadOnlyModelViewSet):
    permission_classes = [PortalClientPermission]
    serializer_class = PortalDocumentSerializer
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        customer = _customer_for_request(self.request)
        return PortalDocument.objects.filter(
            customer=customer,
            deleted_at__isnull=True,
        ).order_by("-created_at")


class PortalNotificationViewSet(ReadOnlyModelViewSet):
    permission_classes = [PortalClientPermission]
    serializer_class = PortalNotificationSerializer
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        customer = _customer_for_request(self.request)
        return PortalNotification.objects.filter(
            customer=customer,
            deleted_at__isnull=True,
        ).order_by("-created_at")

    @action(detail=True, methods=["post"], url_path="read")
    def mark_read(self, request, pk=None):
        notification = self.get_object()
        if not notification.read_at:
            notification.read_at = timezone.now()
            notification.save(update_fields=["read_at", "updated_at"])
        return Response(PortalNotificationSerializer(notification).data)

    @action(detail=False, methods=["post"], url_path="read-all")
    def mark_all_read(self, request):
        customer = _customer_for_request(request)
        PortalNotification.objects.filter(
            customer=customer,
            deleted_at__isnull=True,
            read_at__isnull=True,
        ).update(read_at=timezone.now())
        return Response({"message": "All notifications marked as read."})