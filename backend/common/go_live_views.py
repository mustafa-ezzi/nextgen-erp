from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.roles import user_has_full_module_access
from common.go_live import build_readiness_report


class GoLiveReadinessView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not user_has_full_module_access(request.user):
            raise PermissionDenied("Go-live readiness is for Super Admin or General Manager.")
        return Response({"data": build_readiness_report()})