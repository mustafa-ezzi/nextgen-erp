from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from accounts.models import Dimension, Organisation
from accounts.roles import apply_role_defaults
from inventory.models import Customer
from portal.services import create_portal_access, normalize_phone
from projects.models import Project

User = get_user_model()


class PortalAccessTests(APITestCase):
    def setUp(self):
        self.org, _ = Organisation.objects.get_or_create(
            code="TEST_PORTAL_ORG",
            defaults={"name": "Portal test org"},
        )
        self.dimension, _ = Dimension.objects.get_or_create(
            code="TEST_PORTAL_DIM",
            defaults={
                "organisation": self.org,
                "name": "Portal test division",
                "is_active": True,
            },
        )
        self.admin = User.objects.create_user(
            username="admin@nextgen.test",
            email="admin@nextgen.test",
            password="nextgen123",
            tenant_id=self.dimension.code,
        )
        self.admin.allowed_dimensions.add(self.dimension)
        apply_role_defaults(self.admin, "SUPER_ADMIN")
        self.admin.save()

        self.customer = Customer.objects.create(
            tenant_id=self.dimension.code,
            name="Bridge Client",
            business_name="Bridge Client",
            email="bridge@client.test",
            phone_number="03001234567",
            address="Site A",
            created_by=self.admin,
        )

        access = create_portal_access(
            customer=self.customer,
            email="bridge@client.test",
            password="client1234",
            phone_number=self.customer.phone_number,
            created_by=self.admin,
        )
        self.client_user = access.user
        Project.objects.create(
            tenant_id=self.dimension.code,
            project_number="PRJ-00001",
            name="Bridge Site",
            customer=self.customer,
            created_by=self.admin,
        )

    def test_portal_login_and_projects_scoped_to_customer(self):
        login = self.client.post(
            "/api/portal/auth/login/",
            {"email": "bridge@client.test", "password": "client1234"},
            format="json",
        )
        self.assertEqual(login.status_code, 200, login.content)
        token = login.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        projects = self.client.get("/api/portal/projects/")
        self.assertEqual(projects.status_code, 200, projects.content)
        rows = projects.data.get("data") or projects.data.get("results") or []
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["name"], "Bridge Site")

    def test_otp_request_accepts_normalized_phone(self):
        response = self.client.post(
            "/api/portal/auth/otp/request/",
            {"phone_number": "+92 300 1234567"},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(normalize_phone("+92 300 1234567"), "3001234567")