from django.urls import include, path
from rest_framework.routers import DefaultRouter

from projects.views import ProjectLookupView, ProjectViewSet

router = DefaultRouter()
router.register(r"projects", ProjectViewSet, basename="projects")

urlpatterns = [
    path("lookups/", ProjectLookupView.as_view(), name="project-lookups"),
    path("", include(router.urls)),
]
