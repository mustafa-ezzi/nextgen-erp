from datetime import date
from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.identity import NEXTGEN_CODE
from accounts.models import Dimension, User
from accounts.roles import ROLE_EMPLOYEE, ROLE_GENERAL_MANAGER, ROLE_SUPER_ADMIN
from inventory.models import Customer, Product, Unit, Warehouse
from projects.models import Project
from sales.models import SalesOrder, SalesQuotation


class SalesCrmFlowTests(TestCase):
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
            username="crm-admin",
            email="crm-admin@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            company_role=ROLE_SUPER_ADMIN,
        )
        self.admin.allowed_dimensions.set([self.dimension])
        self.gm = User.objects.create_user(
            username="crm-gm",
            email="crm-gm@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            parent_user=self.admin,
            company_role=ROLE_GENERAL_MANAGER,
        )
        self.gm.allowed_dimensions.set([self.dimension])
        self.staff = User.objects.create_user(
            username="crm-staff",
            email="crm-staff@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            parent_user=self.admin,
            company_role=ROLE_EMPLOYEE,
            ui_permissions=["dashboard", "sales_crm"],
        )
        self.staff.allowed_dimensions.set([self.dimension])
        self.outsider = User.objects.create_user(
            username="crm-outsider",
            email="crm-outsider@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            parent_user=self.admin,
            company_role=ROLE_EMPLOYEE,
            ui_permissions=["dashboard"],
        )
        self.outsider.allowed_dimensions.set([self.dimension])
        self.customer = Customer.objects.create(
            tenant_id=NEXTGEN_CODE,
            name="Bridge Client",
            business_name="Bridge Client",
            address="Site A",
            created_by=self.staff,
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

    def _create_enquiry(self, email="crm-staff@test.com"):
        self._login(email)
        response = self.client.post(
            "/api/sales/enquiries/",
            {
                "date": date.today().isoformat(),
                "title": "Bridge steel supply",
                "customer_id": str(self.customer.id),
                "source": "Phone",
                "remarks": "Need quotation",
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(response.status_code, 201, response.data)
        return response.data["data"]

    def _create_quotation(self, enquiry_id, email="crm-staff@test.com"):
        self._login(email)
        response = self.client.post(
            "/api/sales/quotations/",
            {
                "date": date.today().isoformat(),
                "enquiry_id": enquiry_id,
                "customer_id": str(self.customer.id),
                "warehouse_id": str(self.warehouse.id),
                "quotation_discount": "10",
                "remarks": "Valid for 15 days",
                "terms": "50% advance",
                "lines": [
                    {
                        "product_id": str(self.product.id),
                        "quantity": "2",
                        "rate": "100",
                        "discount": "0",
                    }
                ],
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(response.status_code, 201, response.data)
        return response.data["data"]

    def test_enquiry_quotation_approval_order_and_project(self):
        enquiry = self._create_enquiry()
        self.assertEqual(enquiry["enquiry_number"], "ENQ-00001")
        quotation = self._create_quotation(enquiry["id"])
        self.assertEqual(quotation["quotation_number"], "QT-00001")
        self.assertEqual(quotation["net_amount"], "190.0000")

        submit = self.client.post(
            f"/api/sales/quotations/{quotation['id']}/submit/",
            {},
            format="json",
            **self._headers(),
        )
        self.assertEqual(submit.status_code, 200, submit.data)

        self_approve = self.client.post(
            f"/api/sales/quotations/{quotation['id']}/approve/",
            {},
            format="json",
            **self._headers(),
        )
        self.assertEqual(self_approve.status_code, 403)

        self._login("crm-gm@test.com")
        approve = self.client.post(
            f"/api/sales/quotations/{quotation['id']}/approve/",
            {"comment": "Approved"},
            format="json",
            **self._headers(),
        )
        self.assertEqual(approve.status_code, 200, approve.data)
        self.assertEqual(approve.data["data"]["status"], "APPROVED")

        convert = self.client.post(
            f"/api/sales/quotations/{quotation['id']}/convert/",
            {"warehouse_id": str(self.warehouse.id)},
            format="json",
            **self._headers(),
        )
        self.assertEqual(convert.status_code, 200, convert.data)
        self.assertEqual(convert.data["data"]["status"], "CONVERTED")
        self.assertTrue(SalesOrder.objects.filter(deleted_at__isnull=True).exists())

        project = self.client.post(
            f"/api/sales/quotations/{quotation['id']}/create-project/",
            {},
            format="json",
            **self._headers(),
        )
        self.assertEqual(project.status_code, 200, project.data)
        self.assertTrue(project.data["data"]["project_number"].startswith("PRJ-"))
        self.assertTrue(Project.objects.filter(deleted_at__isnull=True).exists())

    def test_revision_and_negotiation(self):
        enquiry = self._create_enquiry()
        quotation = self._create_quotation(enquiry["id"])
        negotiate = self.client.post(
            f"/api/sales/quotations/{quotation['id']}/negotiate/",
            {"note": "Customer asked for 5% more discount", "offered_amount": "180"},
            format="json",
            **self._headers(),
        )
        self.assertEqual(negotiate.status_code, 200, negotiate.data)
        self.assertEqual(negotiate.data["data"]["status"], "NEGOTIATING")

        revise = self.client.post(
            f"/api/sales/quotations/{quotation['id']}/revise/",
            {},
            format="json",
            **self._headers(),
        )
        self.assertEqual(revise.status_code, 201, revise.data)
        self.assertEqual(revise.data["data"]["revision_number"], 2)
        self.assertEqual(
            SalesQuotation.objects.get(id=quotation["id"]).status,
            SalesQuotation.Status.SUPERSEDED,
        )

    def test_staff_without_permission_cannot_open_crm(self):
        self._login("crm-outsider@test.com")
        response = self.client.get("/api/sales/enquiries/", **self._headers())
        self.assertEqual(response.status_code, 403)
