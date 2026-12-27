import re
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from common.tenancy import get_shared_tenant_ids
from inventory.models import Customer
from inventory.party_accounts import resolve_default_receivable_account
from projects.models import Project
from projects.services import next_project_number
from sales.models import (
    SalesEnquiry,
    SalesOrder,
    SalesOrderLine,
    SalesQuotation,
    SalesQuotationLine,
)
from sales.serializers import SalesOrderSerializer
from sales.services import quantize_money


EDITABLE_QUOTATION_STATUSES = {
    SalesQuotation.Status.DRAFT,
    SalesQuotation.Status.NEGOTIATING,
    SalesQuotation.Status.REJECTED,
}

APPROVABLE_QUOTATION_STATUSES = {
    SalesQuotation.Status.PENDING_APPROVAL,
    SalesQuotation.Status.NEGOTIATING,
}


def next_prefixed_number(model, tenant_id, field_name, prefix):
    pattern = re.compile(rf"^{re.escape(prefix)}-(\d+)$")
    numbers = []
    for value in model.objects.filter(tenant_id=tenant_id).values_list(field_name, flat=True):
        match = pattern.fullmatch(value or "")
        if match:
            numbers.append(int(match.group(1)))
    next_number = (max(numbers) + 1) if numbers else 1
    while True:
        candidate = f"{prefix}-{next_number:05d}"
        if not model.objects.filter(
            tenant_id=tenant_id,
            deleted_at__isnull=True,
            **{field_name: candidate},
        ).exists():
            return candidate
        next_number += 1


def enquiry_party_name(enquiry):
    if enquiry.customer_id and enquiry.customer:
        return enquiry.customer.business_name or enquiry.customer.name
    return enquiry.prospect_business_name or enquiry.prospect_name or "Prospect"


def quotation_party_name(quotation):
    if quotation.customer_id and quotation.customer:
        return quotation.customer.business_name or quotation.customer.name
    if quotation.enquiry_id:
        return enquiry_party_name(quotation.enquiry)
    return "Customer"


def recalculate_quotation_totals(quotation):
    lines = quotation.lines.filter(deleted_at__isnull=True)
    gross = Decimal("0.0000")
    for line in lines:
        gross += quantize_money(line.total_amount)
    gross = quantize_money(gross)
    discount = quantize_money(quotation.quotation_discount)
    if discount > gross:
        raise ValidationError("Quotation discount cannot exceed gross amount.")
    quotation.gross_amount = gross
    quotation.net_amount = quantize_money(gross - discount)
    quotation.save(update_fields=["gross_amount", "net_amount", "updated_at"])
    return quotation


def ensure_customer_for_enquiry(enquiry, created_by, request=None):
    if enquiry.customer_id:
        return enquiry.customer

    business_name = (enquiry.prospect_business_name or enquiry.prospect_name or "").strip()
    name = (enquiry.prospect_name or business_name).strip()
    address = (enquiry.prospect_address or "").strip() or "Address pending"
    if not business_name or not name:
        raise ValidationError("Link a customer or enter prospect name before converting.")

    customer = Customer.objects.filter(
        tenant_id=enquiry.tenant_id,
        business_name=business_name,
        deleted_at__isnull=True,
    ).first()
    if customer is None:
        tenant_ids = get_shared_tenant_ids(request) if request is not None else [enquiry.tenant_id]
        customer = Customer.objects.create(
            tenant_id=enquiry.tenant_id,
            name=name,
            business_name=business_name,
            email=enquiry.prospect_email or None,
            phone_number=enquiry.prospect_phone or "",
            address=address,
            account=resolve_default_receivable_account(tenant_ids),
            created_by=created_by,
        )
    enquiry.customer = customer
    enquiry.save(update_fields=["customer", "updated_at"])
    return customer


@transaction.atomic
def convert_quotation_to_order(quotation, request, warehouse_id=None):
    if quotation.status != SalesQuotation.Status.APPROVED:
        raise ValidationError("Only approved quotations can be converted to a sales order.")
    if quotation.sales_order_id:
        raise ValidationError("This quotation is already converted to a sales order.")

    lines = list(quotation.lines.filter(deleted_at__isnull=True).select_related("product"))
    if not lines:
        raise ValidationError("Add at least one quotation line before converting.")
    if any(not line.product_id for line in lines):
        raise ValidationError("Every quotation line needs a product before converting to a sales order.")

    customer = quotation.customer
    if customer is None and quotation.enquiry_id:
        customer = ensure_customer_for_enquiry(quotation.enquiry, request.user, request)
        quotation.customer = customer
    if customer is None:
        raise ValidationError("Link a customer before converting this quotation.")

    warehouse_id = warehouse_id or quotation.warehouse_id
    if not warehouse_id:
        raise ValidationError("Select a warehouse before converting this quotation.")

    payload = {
        "date": quotation.date.isoformat(),
        "customer_id": str(customer.id),
        "warehouse_id": str(warehouse_id),
        "remarks": quotation.remarks,
        "order_discount": str(quotation.quotation_discount),
        "lines": [
            {
                "product_id": str(line.product_id),
                "quantity": str(line.quantity),
                "rate": str(line.rate),
                "discount": str(line.discount),
            }
            for line in lines
        ],
    }
    if quotation.salesman_id:
        payload["salesman_id"] = str(quotation.salesman_id)
    serializer = SalesOrderSerializer(data=payload, context={"request": request})
    serializer.is_valid(raise_exception=True)
    order = serializer.save()
    if quotation.project_id:
        order.project_id = quotation.project_id
        order.save(update_fields=["project", "updated_at"])

    quotation.sales_order = order
    quotation.warehouse_id = warehouse_id
    quotation.customer = customer
    quotation.status = SalesQuotation.Status.CONVERTED
    quotation.save(
        update_fields=["sales_order", "warehouse", "customer", "status", "updated_at"]
    )
    if quotation.enquiry_id:
        quotation.enquiry.status = SalesEnquiry.Status.WON
        quotation.enquiry.customer = customer
        quotation.enquiry.save(update_fields=["status", "customer", "updated_at"])
    return order


@transaction.atomic
def create_project_from_quotation(quotation, request):
    if quotation.project_id:
        return quotation.project
    if quotation.status not in {
        SalesQuotation.Status.APPROVED,
        SalesQuotation.Status.CONVERTED,
    }:
        raise ValidationError("Approve the quotation before creating a project.")

    customer = quotation.customer
    if customer is None and quotation.enquiry_id:
        customer = ensure_customer_for_enquiry(quotation.enquiry, request.user, request)
        quotation.customer = customer
        quotation.save(update_fields=["customer", "updated_at"])

    base_name = ""
    if quotation.enquiry_id:
        base_name = quotation.enquiry.title
    if not base_name:
        base_name = f"{quotation_party_name(quotation)} {quotation.quotation_number}"
    name = base_name.strip()[:255]
    suffix = 1
    while Project.objects.filter(
        tenant_id=quotation.tenant_id,
        name=name,
        deleted_at__isnull=True,
    ).exists():
        suffix += 1
        name = f"{base_name.strip()[:240]} {suffix}"

    project = Project.objects.create(
        tenant_id=quotation.tenant_id,
        project_number=next_project_number(quotation.tenant_id),
        name=name,
        customer=customer,
        description=quotation.remarks or "",
        contract_value=quantize_money(quotation.net_amount),
        budget_amount=quantize_money(quotation.net_amount),
        created_by=request.user,
        status=Project.Status.ACTIVE,
    )
    quotation.project = project
    quotation.save(update_fields=["project", "updated_at"])
    if quotation.sales_order_id:
        SalesOrder.objects.filter(id=quotation.sales_order_id).update(project=project)
    return project


def mark_quotation_submitted(quotation):
    if quotation.status not in EDITABLE_QUOTATION_STATUSES:
        raise ValidationError("Only draft, negotiating, or rejected quotations can be submitted.")
    if not quotation.lines.filter(deleted_at__isnull=True).exists():
        raise ValidationError("Add at least one quotation line before submitting.")
    quotation.status = SalesQuotation.Status.PENDING_APPROVAL
    quotation.decided_by = None
    quotation.decided_at = None
    quotation.decision_comment = ""
    quotation.save(
        update_fields=["status", "decided_by", "decided_at", "decision_comment", "updated_at"]
    )
    return quotation


def decide_quotation(quotation, user, approved, comment=""):
    if quotation.status not in APPROVABLE_QUOTATION_STATUSES:
        raise ValidationError("Only pending or negotiating quotations can be decided.")
    if quotation.created_by_id == user.id:
        raise ValidationError("You cannot approve or reject your own quotation.")
    quotation.status = (
        SalesQuotation.Status.APPROVED if approved else SalesQuotation.Status.REJECTED
    )
    quotation.decided_by = user
    quotation.decided_at = timezone.now()
    quotation.decision_comment = (comment or "").strip()
    quotation.save(
        update_fields=["status", "decided_by", "decided_at", "decision_comment", "updated_at"]
    )
    if approved and quotation.customer_id:
        from portal.services import notify_quotation_approved

        notify_quotation_approved(quotation)
    return quotation
