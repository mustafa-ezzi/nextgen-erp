from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

from accounts.dimensions import ensure_default_dimensions, seed_default_coa_for_dimension
from accounts.identity import AL_ABBAS_CODE, NEXTGEN_CODE
from accounts.models import Dimension
from accounts.roles import (
    ROLE_DEPARTMENT_MANAGER,
    ROLE_EMPLOYEE,
    ROLE_GENERAL_MANAGER,
    ROLE_SUPER_ADMIN,
    apply_role_defaults,
)

User = get_user_model()


class Command(BaseCommand):
    help = "Seed default NextGen / AL ABBAS users"

    def handle(self, *args, **kwargs):
        ensure_default_dimensions()
        nextgen = Dimension.objects.get(code=NEXTGEN_CODE)
        al_abbas = Dimension.objects.get(code=AL_ABBAS_CODE)
        seed_default_coa_for_dimension(NEXTGEN_CODE)
        seed_default_coa_for_dimension(AL_ABBAS_CODE)

        defaults = [
            {
                "email": "admin@nextgen.test",
                "password": "nextgen123",
                "tenant_id": NEXTGEN_CODE,
                "username": "nextgen_admin",
                "dimensions": [nextgen, al_abbas],
            },
            {
                "email": "alabbas@test.com",
                "password": "alabbas123",
                "tenant_id": AL_ABBAS_CODE,
                "username": "alabbas_user",
                "dimensions": [al_abbas],
                "role": ROLE_EMPLOYEE,
                "permissions": ["dashboard"],
            },
            {
                "email": "gm@nextgen.test",
                "password": "nextgen123",
                "tenant_id": NEXTGEN_CODE,
                "username": "nextgen_gm",
                "dimensions": [nextgen, al_abbas],
                "role": ROLE_GENERAL_MANAGER,
                "permissions": [],
            },
            {
                "email": "dm@nextgen.test",
                "password": "nextgen123",
                "tenant_id": NEXTGEN_CODE,
                "username": "nextgen_dm",
                "dimensions": [nextgen],
                "role": ROLE_DEPARTMENT_MANAGER,
                "permissions": ["dashboard", "payment_requests", "procurement", "inventory_ops", "projects", "sales_crm"],
            },
            {
                "email": "staff@nextgen.test",
                "password": "nextgen123",
                "tenant_id": NEXTGEN_CODE,
                "username": "nextgen_staff",
                "dimensions": [nextgen],
                "role": ROLE_EMPLOYEE,
                "permissions": ["dashboard", "payment_requests", "procurement", "inventory_ops", "projects", "sales_crm"],
            },
        ]

        for item in defaults:
            user = User.objects.filter(email=item["email"]).first()
            if user is None:
                user = User.objects.create_user(
                    username=item["username"],
                    email=item["email"],
                    password=item["password"],
                    tenant_id=item["tenant_id"],
                )
                self.stdout.write(self.style.SUCCESS(f'User created: {item["email"]}'))
            else:
                self.stdout.write(self.style.WARNING(f'User already exists: {item["email"]}'))

            role = item.get("role") or (
                ROLE_SUPER_ADMIN if item["email"] == "admin@nextgen.test" else ROLE_EMPLOYEE
            )
            apply_role_defaults(user, role)
            if role != ROLE_SUPER_ADMIN:
                user.parent_user = User.objects.filter(email="admin@nextgen.test").first()
                user.ui_permissions = item.get("permissions") or ["dashboard"]
            else:
                user.parent_user = None
                user.ui_permissions = []
            user.home_division = item["dimensions"][0]
            user.tenant_id = item["tenant_id"]
            user.tenant_limit = max(1, len(item["dimensions"]))
            user.set_password(item["password"])
            user.save()
            user.allowed_dimensions.set(item["dimensions"])
