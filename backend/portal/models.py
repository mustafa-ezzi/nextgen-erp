import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q

from common.models import BaseModel


class CustomerPortalAccess(BaseModel):
    customer = models.ForeignKey(
        "inventory.Customer",
        on_delete=models.PROTECT,
        related_name="portal_access",
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="portal_access",
    )
    phone_number = models.CharField(max_length=50)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_portal_access",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "customer"],
                condition=Q(deleted_at__isnull=True),
                name="unique_active_portal_access_per_customer",
            ),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.customer.business_name} portal"


class PortalOtpChallenge(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    phone_number = models.CharField(max_length=50, db_index=True)
    code_hash = models.CharField(max_length=128)
    expires_at = models.DateTimeField()
    consumed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class PortalDocument(BaseModel):
    class DocumentType(models.TextChoices):
        GENERAL = "GENERAL", "General"
        QUOTATION = "QUOTATION", "Quotation"
        CONTRACT = "CONTRACT", "Contract"
        DRAWING = "DRAWING", "Drawing"

    customer = models.ForeignKey(
        "inventory.Customer",
        on_delete=models.CASCADE,
        related_name="portal_documents",
    )
    project = models.ForeignKey(
        "projects.Project",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="portal_documents",
    )
    quotation = models.ForeignKey(
        "sales.SalesQuotation",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="portal_documents",
    )
    title = models.CharField(max_length=255)
    document_type = models.CharField(
        max_length=20,
        choices=DocumentType.choices,
        default=DocumentType.GENERAL,
    )
    file_url = models.URLField(max_length=1000, blank=True, default="")
    notes = models.TextField(blank=True, default="")
    shared_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="shared_portal_documents",
    )

    class Meta:
        ordering = ["-created_at"]


class PortalNotification(BaseModel):
    class Kind(models.TextChoices):
        GENERAL = "GENERAL", "General"
        PROJECT = "PROJECT", "Project"
        QUOTATION = "QUOTATION", "Quotation"
        DOCUMENT = "DOCUMENT", "Document"

    customer = models.ForeignKey(
        "inventory.Customer",
        on_delete=models.CASCADE,
        related_name="portal_notifications",
    )
    kind = models.CharField(
        max_length=20, choices=Kind.choices, default=Kind.GENERAL
    )
    title = models.CharField(max_length=255)
    body = models.TextField(blank=True, default="")
    link_path = models.CharField(max_length=255, blank=True, default="")
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]