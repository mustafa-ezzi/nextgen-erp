from django.contrib.auth import get_user_model
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.dimensions import get_user_active_dimension_codes
from accounts.models import Dimension
from accounts.roles import company_role_payload, is_limited_staff, is_portal_client

User = get_user_model()


def _portal_claims(user):
    if not is_portal_client(user):
        return {
            "is_portal_client": False,
            "portal_customer_id": "",
            "portal_customer_name": "",
        }
    from portal.models import CustomerPortalAccess

    access = (
        CustomerPortalAccess.objects.filter(
            user=user,
            deleted_at__isnull=True,
            is_active=True,
        )
        .select_related("customer")
        .first()
    )
    customer = access.customer if access else None
    return {
        "is_portal_client": True,
        "portal_customer_id": str(customer.id) if customer else "",
        "portal_customer_name": getattr(customer, "business_name", "") or "",
    }


def build_tokens_for_user(user):
    if user.parent_user_id:
        parent = (
            User.objects.filter(id=user.parent_user_id, is_active=True)
            .only("id", "is_active", "tenant_id")
            .first()
        )
        if not parent:
            raise AuthenticationFailed("Invalid credentials")
        if not (user.tenant_id or "").strip() and (parent.tenant_id or "").strip():
            user.tenant_id = parent.tenant_id
            user.save(update_fields=["tenant_id"])

    allowed_codes = get_user_active_dimension_codes(user)
    if allowed_codes and user.tenant_id not in allowed_codes:
        user.tenant_id = allowed_codes[0]
        user.save(update_fields=["tenant_id"])
    elif not allowed_codes and user.tenant_id:
        user.tenant_id = ""
        user.save(update_fields=["tenant_id"])

    allowed_dimensions = list(
        Dimension.objects.filter(code__in=allowed_codes, is_active=True)
        .order_by("name")
        .values("code", "name")
    )

    role_payload = company_role_payload(user)
    is_tenant_child = is_limited_staff(user)
    child_ui_permissions = list(user.ui_permissions or []) if is_tenant_child else []
    child_tenant_role = role_payload["role_label"]
    child_data_access = dict(user.data_access or {}) if is_tenant_child else {}
    portal_claims = _portal_claims(user)

    refresh = RefreshToken.for_user(user)
    refresh["is_tenant_child"] = is_tenant_child
    refresh["ui_permissions"] = child_ui_permissions
    refresh["tenant_role"] = child_tenant_role
    refresh["company_role"] = role_payload["company_role"]
    refresh["is_super_admin"] = role_payload["is_super_admin"]
    refresh["data_access"] = child_data_access
    for key, value in portal_claims.items():
        refresh[key] = value
    access = refresh.access_token
    access["is_tenant_child"] = is_tenant_child
    access["ui_permissions"] = child_ui_permissions
    access["tenant_role"] = child_tenant_role
    access["company_role"] = role_payload["company_role"]
    access["is_super_admin"] = role_payload["is_super_admin"]
    access["data_access"] = child_data_access
    for key, value in portal_claims.items():
        access[key] = value

    return {
        "access": str(access),
        "refresh": str(refresh),
        "user": {
            "id": str(user.id),
            "username": user.username,
            "email": user.email,
            "phone_number": user.phone_number,
            "business_name": user.business_name,
            "tenant_limit": user.tenant_limit,
            "tenant_id": user.tenant_id or "",
            "allowed_dimensions": allowed_dimensions,
            "is_tenant_child": is_tenant_child,
            "ui_permissions": child_ui_permissions,
            "tenant_role": child_tenant_role,
            "data_access": child_data_access,
            **role_payload,
            **portal_claims,
        },
    }


def login_service(data):
    email = data.get("email")
    password = data.get("password")

    try:
        user = User.objects.get(email=email)
    except User.DoesNotExist:
        raise AuthenticationFailed("Invalid credentials")

    if not user.check_password(password):
        raise AuthenticationFailed("Invalid credentials")

    if is_portal_client(user):
        raise AuthenticationFailed("Use the client portal login at /portal/login.")

    return build_tokens_for_user(user)


def admin_login_service(data):
    username = data.get("username")
    password = data.get("password")

    try:
        user = User.objects.get(username=username, is_staff=True, is_active=True)
    except User.DoesNotExist:
        raise AuthenticationFailed("Invalid admin credentials")

    if not user.check_password(password):
        raise AuthenticationFailed("Invalid admin credentials")

    refresh = RefreshToken.for_user(user)
    refresh["is_admin"] = True
    access = refresh.access_token
    access["is_admin"] = True

    return {
        "access": str(access),
        "refresh": str(refresh),
        "admin": {
            "id": str(user.id),
            "username": user.username,
            "email": user.email,
            "is_god": bool(user.is_superuser),
        },
    }
