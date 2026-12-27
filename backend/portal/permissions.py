from rest_framework.permissions import SAFE_METHODS, BasePermission, IsAuthenticated

from accounts.roles import is_portal_client, user_has_full_module_access


class PortalClientPermission(IsAuthenticated):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return is_portal_client(request.user)


class PortalStaffPermission(IsAuthenticated):
    """Org admins or staff with customers access manage portal accounts and documents."""

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        user = request.user
        if user_has_full_module_access(user):
            return True
        return "customers" in set(user.ui_permissions or [])