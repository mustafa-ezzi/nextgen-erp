"""Company roles for NextGen ERP access control."""

from accounts.models import User

ROLE_SUPER_ADMIN = "SUPER_ADMIN"
ROLE_GENERAL_MANAGER = "GENERAL_MANAGER"
ROLE_DEPARTMENT_MANAGER = "DEPARTMENT_MANAGER"
ROLE_EMPLOYEE = "EMPLOYEE"
ROLE_CLIENT = "CLIENT"

COMPANY_ROLES = (
    ROLE_SUPER_ADMIN,
    ROLE_GENERAL_MANAGER,
    ROLE_DEPARTMENT_MANAGER,
    ROLE_EMPLOYEE,
    ROLE_CLIENT,
)

STAFF_ASSIGNABLE_ROLES = (
    ROLE_SUPER_ADMIN,
    ROLE_GENERAL_MANAGER,
    ROLE_DEPARTMENT_MANAGER,
    ROLE_EMPLOYEE,
)

ROLE_LABELS = {
    ROLE_SUPER_ADMIN: "Super Admin",
    ROLE_GENERAL_MANAGER: "General Manager",
    ROLE_DEPARTMENT_MANAGER: "Department Manager",
    ROLE_EMPLOYEE: "Employee",
    ROLE_CLIENT: "Client",
}

FULL_ACCESS_ROLES = {ROLE_SUPER_ADMIN, ROLE_GENERAL_MANAGER}
LIMITED_STAFF_ROLES = {ROLE_DEPARTMENT_MANAGER, ROLE_EMPLOYEE}


def resolve_company_role(user):
    if not user or not getattr(user, "is_authenticated", False):
        return ""
    role = (getattr(user, "company_role", None) or "").strip().upper()
    if role in COMPANY_ROLES:
        return role
    if getattr(user, "parent_user_id", None):
        return ROLE_EMPLOYEE
    return ROLE_SUPER_ADMIN


def is_portal_client(user):
    return resolve_company_role(user) == ROLE_CLIENT


def role_label(role):
    return ROLE_LABELS.get(role, role or "")


def is_super_admin(user):
    return resolve_company_role(user) == ROLE_SUPER_ADMIN


def is_general_manager(user):
    return resolve_company_role(user) == ROLE_GENERAL_MANAGER


def is_limited_staff(user):
    return resolve_company_role(user) in LIMITED_STAFF_ROLES


def user_has_full_module_access(user):
    role = resolve_company_role(user)
    if role == ROLE_CLIENT:
        return False
    return role in FULL_ACCESS_ROLES


def can_manage_company_users(user):
    return resolve_company_role(user) in FULL_ACCESS_ROLES


def can_approve_payments(user):
    return resolve_company_role(user) in FULL_ACCESS_ROLES


def can_approve_purchases(user):
    return resolve_company_role(user) in FULL_ACCESS_ROLES


def can_approve_quotations(user):
    return resolve_company_role(user) in FULL_ACCESS_ROLES


def can_approve_leave(user):
    return resolve_company_role(user) in FULL_ACCESS_ROLES


def apply_role_defaults(user, role):
    role = (role or "").strip().upper()
    if role not in COMPANY_ROLES:
        role = ROLE_EMPLOYEE if user.parent_user_id else ROLE_SUPER_ADMIN
    user.company_role = role
    user.tenant_role = ROLE_LABELS[role]
    return role


def company_role_payload(user):
    role = resolve_company_role(user)
    home = getattr(user, "home_division", None)
    return {
        "company_role": role,
        "role_label": ROLE_LABELS.get(role, role),
        "is_super_admin": role == ROLE_SUPER_ADMIN,
        "is_general_manager": role == ROLE_GENERAL_MANAGER,
        "can_manage_users": can_manage_company_users(user),
        "can_approve_payments": can_approve_payments(user),
        "can_approve_purchases": can_approve_purchases(user),
        "can_approve_quotations": can_approve_quotations(user),
        "home_division": getattr(home, "code", None) or "",
        "is_tenant_child": is_limited_staff(user),
        "is_portal_client": is_portal_client(user),
    }
