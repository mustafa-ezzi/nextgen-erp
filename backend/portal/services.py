import logging
import re
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password, make_password
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed, ValidationError

from accounts.dimensions import get_user_active_dimension_codes
from accounts.models import Dimension
from accounts.roles import ROLE_CLIENT, apply_role_defaults
from inventory.models import Customer
from portal.models import CustomerPortalAccess, PortalNotification, PortalOtpChallenge

User = get_user_model()
logger = logging.getLogger(__name__)


def normalize_phone(value):
    """Normalize mobiles for lookup (Pakistan 03xx / +92 formats → 10 national digits)."""
    digits = re.sub(r"\D+", "", value or "")
    if not digits:
        return ""
    if len(digits) >= 11 and digits.startswith("92"):
        return digits[-10:]
    if len(digits) >= 11 and digits.startswith("0"):
        return digits[-10:]
    if len(digits) > 10:
        return digits[-10:]
    return digits


def get_active_portal_access(user):
    if not user or not getattr(user, "is_authenticated", False):
        return None
    return (
        CustomerPortalAccess.objects.filter(
            user=user,
            deleted_at__isnull=True,
            is_active=True,
        )
        .select_related("customer", "user")
        .first()
    )


@transaction.atomic
def create_portal_access(*, customer, email, password, phone_number, created_by):
    email = (email or "").strip().lower()
    phone = normalize_phone(phone_number or customer.phone_number or "")
    if not email:
        raise ValidationError({"email": "Email is required for portal login."})
    if not password or len(password) < 6:
        raise ValidationError({"password": "Password must be at least 6 characters."})
    if not phone:
        raise ValidationError({"phone_number": "Phone number is required for SMS OTP login."})

    existing = CustomerPortalAccess.objects.filter(
        customer=customer,
        deleted_at__isnull=True,
    ).first()
    if existing:
        raise ValidationError("This customer already has client portal access.")

    if User.objects.filter(email=email).exists():
        raise ValidationError({"email": "This email is already in use."})

    parent = created_by if not created_by.parent_user_id else created_by.parent_user
    user = User.objects.create_user(
        username=email,
        email=email,
        password=password,
        tenant_id=customer.tenant_id,
        parent_user=parent,
        phone_number=phone,
        business_name=customer.business_name,
    )
    apply_role_defaults(user, ROLE_CLIENT)
    user.save(update_fields=["company_role", "tenant_role"])

    dimension = Dimension.objects.filter(code=customer.tenant_id, is_active=True).first()
    if dimension:
        user.allowed_dimensions.set([dimension])
        user.home_division = dimension
        user.save(update_fields=["home_division"])

    access = CustomerPortalAccess.objects.create(
        tenant_id=customer.tenant_id,
        customer=customer,
        user=user,
        phone_number=phone,
        is_active=True,
        created_by=created_by,
    )
    notify_client(
        customer,
        title="Welcome to the NextGen client portal",
        body="Your project updates, quotations, and documents will appear here.",
        link_path="/portal",
        kind=PortalNotification.Kind.GENERAL,
    )
    return access


def issue_portal_otp(phone_number):
    phone = normalize_phone(phone_number)
    if not phone:
        raise ValidationError({"phone_number": "Enter a valid mobile number."})

    access = (
        CustomerPortalAccess.objects.filter(
            phone_number=phone,
            deleted_at__isnull=True,
            is_active=True,
        )
        .select_related("user", "customer")
        .first()
    )
    if not access:
        raise ValidationError("No active client portal account was found for this number.")

    import random

    code = f"{random.randint(100000, 999999)}"
    PortalOtpChallenge.objects.create(
        phone_number=phone,
        code_hash=make_password(code),
        expires_at=timezone.now() + timedelta(minutes=10),
    )

    if settings.DEBUG:
        logger.info("Portal OTP for %s: %s", phone, code)
    else:
        webhook = (getattr(settings, "PORTAL_SMS_WEBHOOK_URL", None) or "").strip()
        if webhook:
            logger.info("Portal OTP dispatch requested for %s via webhook", phone)

    return {"message": "If this number is registered, a login code has been sent."}


def verify_portal_otp(phone_number, code):
    phone = normalize_phone(phone_number)
    code = (code or "").strip()
    if not phone or not code:
        raise ValidationError("Phone number and code are required.")

    challenge = (
        PortalOtpChallenge.objects.filter(
            phone_number=phone,
            consumed_at__isnull=True,
            expires_at__gte=timezone.now(),
        )
        .order_by("-created_at")
        .first()
    )
    if not challenge or not check_password(code, challenge.code_hash):
        raise AuthenticationFailed("Invalid or expired code.")

    access = (
        CustomerPortalAccess.objects.filter(
            phone_number=phone,
            deleted_at__isnull=True,
            is_active=True,
        )
        .select_related("user", "customer")
        .first()
    )
    if not access:
        raise AuthenticationFailed("Portal account is not active.")

    challenge.consumed_at = timezone.now()
    challenge.save(update_fields=["consumed_at"])

    from accounts.services import build_tokens_for_user

    return build_tokens_for_user(access.user)


def notify_client(customer, *, title, body="", link_path="", kind=None):
    if not customer:
        return None
    return PortalNotification.objects.create(
        tenant_id=customer.tenant_id,
        customer=customer,
        kind=kind or PortalNotification.Kind.GENERAL,
        title=title,
        body=body or "",
        link_path=link_path or "",
    )


def notify_quotation_approved(quotation):
    if not quotation.customer_id:
        return
    notify_client(
        quotation.customer,
        title=f"Quotation {quotation.quotation_number} approved",
        body="Your quotation is ready to review in the client portal.",
        link_path=f"/portal/quotations/{quotation.id}",
        kind=PortalNotification.Kind.QUOTATION,
    )