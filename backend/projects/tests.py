from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.identity import NEXTGEN_CODE
from accounts.models import Dimension, User
from accounts.roles import ROLE_EMPLOYEE, ROLE_GENERAL_MANAGER, ROLE_SUPER_ADMIN
from inventory.models import Customer, Product, Unit, Warehouse
from projects.models import Project


class ProjectModuleTests(TestCase):
    def setUp(self):
        self.dimension, _ = Dimension.objects.get_or_create(
            code=NEXTGEN_CODE,
            defaults={
                "name": "NextGen Engineering Works",
                "sku_code": "NEXTGEN",
                "is_active": True,
            },
        )
        self.admin = User.objects.create_user(
            username="prj-admin",
            email="prj-admin@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            company_role=ROLE_SUPER_ADMIN,
        )
        self.admin.allowed_dimensions.set([self.dimension])
        self.staff = User.objects.create_user(
            username="prj-staff",
            email="prj-staff@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            parent_user=self.admin,
            company_role=ROLE_EMPLOYEE,
            ui_permissions=["dashboard", "projects", "inventory_ops"],
        )
        self.staff.allowed_dimensions.set([self.dimension])
        self.gm = User.objects.create_user(
            username="prj-gm",
            email="prj-gm@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            parent_user=self.admin,
            company_role=ROLE_GENERAL_MANAGER,
        )
        self.gm.allowed_dimensions.set([self.dimension])
        self.outsider = User.objects.create_user(
            username="prj-outsider",
            email="prj-outsider@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            parent_user=self.admin,
            company_role=ROLE_EMPLOYEE,
            ui_permissions=["dashboard", "projects"],
        )
        self.outsider.allowed_dimensions.set([self.dimension])
        self.customer = Customer.objects.create(
            tenant_id=NEXTGEN_CODE,
            name="Bridge Client",
            business_name="Bridge Client",
            address="Site A",
            created_by=self.admin,
        )
        self.warehouse = Warehouse.objects.create(
            tenant_id=NEXTGEN_CODE,
            name="Main Store",
            location="Yard",
        )
        self.unit = Unit.objects.create(tenant_id=NEXTGEN_CODE, name="Kg")
        self.product = Product.objects.create(
            tenant_id=NEXTGEN_CODE,
            name="Steel Plate",
            product_type="READY_MADE",
            packaging_cost=Decimal("0"),
            net_amount=Decimal("10"),
            confirmed_unit_cost=Decimal("10"),
            unit=self.unit,
        )
        self.client = APIClient()

    def _login(self, email):
        response = self.client.post(
            "/api/auth/login/",
            {"email": email, "password": "secret12"},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")

    def _headers(self):
        return {
            "HTTP_X_TENANT_ID": NEXTGEN_CODE,
            "HTTP_X_TENANT_IDS": NEXTGEN_CODE,
        }

    def _create_project(self, email="prj-admin@test.com"):
        self._login(email)
        response = self.client.post(
            "/api/projects/projects/",
            {
                "name": "Bridge Project",
                "customer_id": str(self.customer.id),
                "site_location": "Site A",
                "budget_amount": "1000",
                "estimated_cost": "800",
                "contract_value": "1500",
                "project_manager_id": self.admin.id,
                "team_members": [
                    {"user_id": self.staff.id, "role_label": "Site engineer"}
                ],
                "budget_lines": [
                    {
                        "category": "MATERIAL",
                        "description": "Steel",
                        "amount": "600",
                    }
                ],
                "stages": [{"name": "Foundation", "status": "IN_PROGRESS"}],
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(response.status_code, 201, response.data)
        return response.data["data"]

    def test_create_project_with_team_budget_and_stage(self):
        project = self._create_project()
        self.assertEqual(project["project_number"], "PRJ-00001")
        self.assertEqual(project["name"], "Bridge Project")
        self.assertEqual(len(project["team_members"]), 1)
        self.assertEqual(len(project["budget_lines"]), 1)
        self.assertEqual(len(project["stages"]), 1)

    def test_staff_cannot_see_unassigned_project(self):
        project = self._create_project()
        self._login("prj-outsider@test.com")
        response = self.client.get(
            f"/api/projects/projects/{project['id']}/",
            **self._headers(),
        )
        self.assertEqual(response.status_code, 404)

    def test_material_issue_and_expense_feed_profitability(self):
        project = self._create_project()
        self._login("prj-admin@test.com")
        created = self.client.post(
            "/api/inventory/stock-adjustments/",
            {
                "date": date.today().isoformat(),
                "warehouse_id": str(self.warehouse.id),
                "reason": "Opening count",
                "lines": [
                    {
                        "item_type": "FINISHED_GOOD",
                        "product_id": str(self.product.id),
                        "direction": "INCREASE",
                        "quantity": "10",
                    }
                ],
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(created.status_code, 201, created.data)
        self._login("prj-gm@test.com")
        approved = self.client.post(
            f"/api/inventory/stock-adjustments/{created.data['data']['id']}/approve/",
            {},
            format="json",
            **self._headers(),
        )
        self.assertEqual(approved.status_code, 200, approved.data)
        self._login("prj-admin@test.com")
        issued = self.client.post(
            "/api/inventory/material-issues/",
            {
                "date": date.today().isoformat(),
                "warehouse_id": str(self.warehouse.id),
                "project_id": project["id"],
                "lines": [
                    {
                        "item_type": "FINISHED_GOOD",
                        "product_id": str(self.product.id),
                        "quantity": "2",
                    }
                ],
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(issued.status_code, 201, issued.data)
        expense = self.client.post(
            f"/api/projects/projects/{project['id']}/expenses/",
            {
                "date": date.today().isoformat(),
                "category": "SITE",
                "description": "Site labour",
                "amount": "50",
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(expense.status_code, 201, expense.data)
        costing = self.client.get(
            f"/api/projects/projects/{project['id']}/profitability/",
            **self._headers(),
        )
        self.assertEqual(costing.status_code, 200, costing.data)
        self.assertEqual(costing.data["data"]["expense_cost"], "50.0000")
        self.assertEqual(costing.data["data"]["billed_amount"], "1500.0000")
        self.assertGreater(Decimal(costing.data["data"]["material_cost"]), Decimal("0"))

    def test_photo_upload_stores_public_url(self):
        project = self._create_project()
        self._login("prj-staff@test.com")
        image = SimpleUploadedFile(
            "site.jpg",
            b"fake-image-bytes",
            content_type="image/jpeg",
        )
        with patch(
            "projects.views.upload_project_photo",
            return_value="https://cdn.example.test/projects/site.jpg",
        ):
            response = self.client.post(
                f"/api/projects/projects/{project['id']}/photos/",
                {"file": image, "caption": "Foundation pour"},
                format="multipart",
                **self._headers(),
            )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(
            response.data["data"]["image_url"],
            "https://cdn.example.test/projects/site.jpg",
        )
        self.assertTrue(
            Project.objects.get(id=project["id"]).photos.filter(
                image_url="https://cdn.example.test/projects/site.jpg"
            ).exists()
        )
