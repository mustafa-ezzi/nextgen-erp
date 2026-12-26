from rest_framework.permissions import SAFE_METHODS, IsAuthenticated

from accounts.roles import (
    can_approve_payments,
    can_approve_purchases,
    can_approve_quotations,
    is_limited_staff,
    user_has_full_module_access,
)
from accounts.tenant_ui_permissions import DOCUMENT_READ_WRITE_MODULES


def get_user_allowed_salesman_ids(user):
    if not getattr(user, "parent_user_id", None):
        return []

    data_access = getattr(user, "data_access", None) or {}
    salesman_ids = data_access.get("salesman_ids") or []
    return [str(item) for item in salesman_ids if item]


def filter_queryset_by_allowed_salesmen(queryset, user, field_name="salesman_id"):
    salesman_ids = get_user_allowed_salesman_ids(user)
    if not salesman_ids:
        return queryset
    return queryset.filter(**{f"{field_name}__in": salesman_ids})


def user_can_access_salesman(user, salesman_id):
    salesman_ids = get_user_allowed_salesman_ids(user)
    if not salesman_ids:
        return True
    return str(salesman_id or "") in salesman_ids


def is_tenant_staff_user(user):
    return is_limited_staff(user)


def filter_parties_for_user(queryset, user):
    """Staff only see customers/suppliers they created. Org admins see all."""
    if not is_tenant_staff_user(user):
        return queryset
    model_name = getattr(getattr(queryset, "model", None), "__name__", "")
    if model_name == "Supplier" and "procurement" in set(getattr(user, "ui_permissions", None) or []):
        return queryset
    return queryset.filter(created_by_id=user.id)


def user_can_access_party(user, party):
    if not party:
        return False
    if not is_tenant_staff_user(user):
        return True
    return str(getattr(party, "created_by_id", "") or "") == str(user.id)


def make_document_access_permission(write_key):
    """
    Permission factory for sales/purchase document modules.
    Org admins: full access.
    Staff: SAFE methods need write or *_read; mutating methods need write.
    """
    read_key = DOCUMENT_READ_WRITE_MODULES.get(write_key)

    class DocumentModuleAccessPermission(IsAuthenticated):
        def has_permission(self, request, view):
            if not super().has_permission(request, view):
                return False
            user = request.user
            if user_has_full_module_access(user):
                return True
            perms = set(user.ui_permissions or [])
            if request.method in SAFE_METHODS:
                if write_key in perms:
                    return True
                return bool(read_key and read_key in perms)
            return write_key in perms

    DocumentModuleAccessPermission.__name__ = f"{write_key.title().replace('_', '')}AccessPermission"
    return DocumentModuleAccessPermission


PurchaseInvoiceAccessPermission = make_document_access_permission("purchase_invoices")
PurchaseReturnAccessPermission = make_document_access_permission("purchase_returns")
PurchaseBankPaymentAccessPermission = make_document_access_permission(
    "purchase_bank_payments"
)
SalesInvoiceAccessPermission = make_document_access_permission("sales_invoices")
SalesOrderAccessPermission = make_document_access_permission("sales_orders")
SalesReturnAccessPermission = make_document_access_permission("sales_returns")
SalesBankReceiptAccessPermission = make_document_access_permission("sales_bank_receipts")
SalesmanCommissionPaymentAccessPermission = make_document_access_permission(
    "salesman_commission_payments"
)


def make_module_permission(module_key, lookup_keys=()):
    """Staff need the module key. Full-access roles pass. GET may use lookup keys."""
    lookup_keys = tuple(lookup_keys or ())

    class ModuleAccessPermission(IsAuthenticated):
        def has_permission(self, request, view):
            if not super().has_permission(request, view):
                return False
            user = request.user
            if user_has_full_module_access(user):
                return True
            perms = set(user.ui_permissions or [])
            if module_key in perms:
                return True
            if request.method in SAFE_METHODS and any(key in perms for key in lookup_keys):
                return True
            return False

    ModuleAccessPermission.__name__ = f"{module_key.title().replace('_', '')}ModulePermission"
    return ModuleAccessPermission


def make_report_permission(module_key):
    return make_module_permission(module_key)


class PaymentRequestAccessPermission(IsAuthenticated):
    """Staff with payment_requests can work their own requests. Approvers pass."""

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        user = request.user
        action = getattr(view, "action", "") or ""
        if action in {"approve", "reject"}:
            return can_approve_payments(user)
        if user_has_full_module_access(user):
            return True
        return "payment_requests" in set(user.ui_permissions or [])


class PaymentVoucherAccessPermission(IsAuthenticated):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        user = request.user
        if user_has_full_module_access(user):
            return True
        return "payment_requests" in set(user.ui_permissions or [])


class PurchaseRequestAccessPermission(IsAuthenticated):
    """Staff with procurement can work their requests. Approvers pass."""

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        user = request.user
        action = getattr(view, "action", "") or ""
        if action in {"approve", "reject"}:
            return can_approve_purchases(user)
        if user_has_full_module_access(user):
            return True
        return "procurement" in set(user.ui_permissions or [])


HrAccessPermission = make_module_permission("hr")


class ProjectAccessPermission(IsAuthenticated):
    """Staff with projects can manage assigned work. Related modules may read options."""

    lookup_keys = ("inventory_ops", "procurement", "sales_invoices", "warehouses", "sales_crm")

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        user = request.user
        if user_has_full_module_access(user):
            return True
        perms = set(user.ui_permissions or [])
        if "projects" in perms:
            return True
        action = getattr(view, "action", "") or ""
        if request.method in SAFE_METHODS and action in {"options", "list"}:
            return any(key in perms for key in self.lookup_keys)
        return False


class InventoryOpsAccessPermission(IsAuthenticated):
    """Staff with inventory_ops can post store movements. Approvers pass."""

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        user = request.user
        action = getattr(view, "action", "") or ""
        if action in {"approve", "reject"}:
            return can_approve_purchases(user)
        if user_has_full_module_access(user):
            return True
        return "inventory_ops" in set(user.ui_permissions or [])


class ProcurementDocumentAccessPermission(IsAuthenticated):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        user = request.user
        if user_has_full_module_access(user):
            return True
        return "procurement" in set(user.ui_permissions or [])


RfqAccessPermission = ProcurementDocumentAccessPermission
PurchaseOrderAccessPermission = ProcurementDocumentAccessPermission
GoodsReceiptAccessPermission = ProcurementDocumentAccessPermission


class SalesCrmAccessPermission(IsAuthenticated):
    """Staff with sales_crm can work enquiries and quotations. Approvers pass."""

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        user = request.user
        action = getattr(view, "action", "") or ""
        if action in {"approve", "reject"}:
            return can_approve_quotations(user)
        if user_has_full_module_access(user):
            return True
        return "sales_crm" in set(user.ui_permissions or [])

