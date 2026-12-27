from django.urls import path
from rest_framework.routers import DefaultRouter

from portal.views import (
    PortalAccessViewSet,
    PortalDocumentViewSet,
    PortalLoginView,
    PortalMeView,
    PortalNotificationViewSet,
    PortalOtpRequestView,
    PortalOtpVerifyView,
    PortalProjectViewSet,
    PortalQuotationViewSet,
    PortalStaffDocumentViewSet,
)

router = DefaultRouter()
router.register("access", PortalAccessViewSet, basename="portal-access")
router.register("staff/documents", PortalStaffDocumentViewSet, basename="portal-staff-documents")
router.register("projects", PortalProjectViewSet, basename="portal-projects")
router.register("quotations", PortalQuotationViewSet, basename="portal-quotations")
router.register("documents", PortalDocumentViewSet, basename="portal-documents")
router.register("notifications", PortalNotificationViewSet, basename="portal-notifications")

urlpatterns = [
    path("auth/login/", PortalLoginView.as_view()),
    path("auth/otp/request/", PortalOtpRequestView.as_view()),
    path("auth/otp/verify/", PortalOtpVerifyView.as_view()),
    path("me/", PortalMeView.as_view()),
    *router.urls,
]