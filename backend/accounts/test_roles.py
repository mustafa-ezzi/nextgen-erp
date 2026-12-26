from django.test import TestCase
from rest_framework.test import APIClient

from accounts.identity import AL_ABBAS_CODE, NEXTGEN_CODE
from accounts.models import AuditLog, Dimension, User
from accounts.roles import ROLE_EMPLOYEE, ROLE_GENERAL_MANAGER, ROLE_SUPER_ADMIN


class RoleAndDivisionAccessTests(TestCase):
    def setUp(self):
        self.nextgen, _ = Dimension.objects.get_or_create(
            code=NEXTGEN_CODE,
            defaults={"name": "NextGen Engineering Works", "sku_code": "NEXTGEN", "is_active": True},
        )
        self.al_abbas, _ = Dimension.objects.get_or_create(
            code=AL_ABBAS_CODE,
            defaults={"name": "AL ABBAS Engineering and Steel Craft", "sku_code": "ALABBAS", "is_active": True},
        )
        self.admin = User.objects.create_user(
            username="sa-admin",
            email="sa-admin@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            company_role=ROLE_SUPER_ADMIN,
        )
        self.admin.allowed_dimensions.set([self.nextgen, self.al_abbas])

        self.employee = User.objects.create_user(
            username="abbas-emp",
            email="abbas-emp@test.com",
            password="secret12",
            tenant_id=AL_ABBAS_CODE,
            parent_user=self.admin,
            company_role=ROLE_EMPLOYEE,
            ui_permissions=["dashboard"],
        )
        self.employee.allowed_dimensions.set([self.al_abbas])

        self.client = APIClient()

    def _login(self, email):
        response = self.client.post("/api/auth/login/", {"email": email, "password": "secret12"}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        token = response.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        return response

    def test_al_abbas_employee_cannot_select_nextgen(self):
        self._login("abbas-emp@test.com")
        response = self.client.get(
            "/api/accounts/accounts/dashboard-overview/",
            HTTP_X_TENANT_ID=NEXTGEN_CODE,
            HTTP_X_TENANT_IDS=NEXTGEN_CODE,
        )
        self.assertEqual(response.status_code, 401)

    def test_employee_without_accounts_permission_is_blocked(self):
        self._login("abbas-emp@test.com")
        response = self.client.get(
            "/api/accounts/accounts/",
            HTTP_X_TENANT_ID=AL_ABBAS_CODE,
        )
        self.assertEqual(response.status_code, 403)

    def test_super_admin_assignment_requires_confirmation_and_writes_audit(self):
        gm = User.objects.create_user(
            username="gm-user",
            email="gm-user@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            parent_user=self.admin,
            company_role=ROLE_GENERAL_MANAGER,
        )
        gm.allowed_dimensions.set([self.nextgen])

        self._login("gm-user@test.com")
        denied = self.client.post(
            f"/api/auth/company-users/{gm.id}/assign-super-admin/",
            {"confirm": True, "reason": "Need coverage"},
            format="json",
            HTTP_X_TENANT_ID=NEXTGEN_CODE,
        )
        self.assertEqual(denied.status_code, 403)

        self._login("sa-admin@test.com")
        missing = self.client.post(
            f"/api/auth/company-users/{gm.id}/assign-super-admin/",
            {"confirm": False, "reason": "Need coverage"},
            format="json",
            HTTP_X_TENANT_ID=NEXTGEN_CODE,
        )
        self.assertEqual(missing.status_code, 400)

        ok = self.client.post(
            f"/api/auth/company-users/{gm.id}/assign-super-admin/",
            {"confirm": True, "reason": "Board approval"},
            format="json",
            HTTP_X_TENANT_ID=NEXTGEN_CODE,
        )
        self.assertEqual(ok.status_code, 200, ok.data)
        gm.refresh_from_db()
        self.assertEqual(gm.company_role, ROLE_SUPER_ADMIN)
        self.assertTrue(
            AuditLog.objects.filter(
                action=AuditLog.Action.ASSIGN_SUPER_ADMIN,
                entity_id=str(gm.id),
            ).exists()
        )
