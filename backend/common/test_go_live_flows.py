"""Phase 10 end-to-end UAT flows (run via: python manage.py test common.test_go_live_flows)."""

from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.identity import NEXTGEN_CODE
from accounts.models import Account, Dimension, JournalEntry, PaymentRequest, PaymentVoucher, User
from accounts.roles import ROLE_EMPLOYEE, ROLE_GENERAL_MANAGER, ROLE_SUPER_ADMIN
from inventory.models import Customer, Product, ProductStock, Supplier, Unit, Warehouse
from portal.services import create_portal_access
from projects.models import Project
from purchase.models import GoodsReceipt, PurchaseInvoice, PurchaseOrder

UserModel = get_user_model()


class _GoLiveBase(TestCase):
    def setUp(self):
        self.dimension, _ = Dimension.objects.get_or_create(
            code=NEXTGEN_CODE,
            defaults={
                "name": "NextGen Engineering Works",
                "sku_code": "NEXTGEN",
                "is_active": True,
            },
        )
        self.admin = UserModel.objects.create_user(
            username="golive-admin",
            email="golive-admin@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            company_role=ROLE_SUPER_ADMIN,
        )
        self.admin.allowed_dimensions.set([self.dimension])
        self.gm = UserModel.objects.create_user(
            username="golive-gm",
            email="golive-gm@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            parent_user=self.admin,
            company_role=ROLE_GENERAL_MANAGER,
        )
        self.gm.allowed_dimensions.set([self.dimension])
        self.staff = UserModel.objects.create_user(
            username="golive-staff",
            email="golive-staff@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            parent_user=self.admin,
            company_role=ROLE_EMPLOYEE,
            ui_permissions=[
                "dashboard",
                "projects",
                "procurement",
                "inventory_ops",
                "sales_crm",
                "payment_requests",
            ],
        )
        self.staff.allowed_dimensions.set([self.dimension])
        self._seed_accounts()
        self.customer = Customer.objects.create(
            tenant_id=NEXTGEN_CODE,
            name="Go-live Client",
            business_name="Go-live Client",
            email="client@golive.test",
            phone_number="03009998877",
            address="Site",
            created_by=self.staff,
        )
        self.supplier = Supplier.objects.create(
            tenant_id=NEXTGEN_CODE,
            name="Steel Mill",
            business_name="Steel Mill",
            phone_number="123",
            address="Yard",
            account=self.payable,
        )
        self.warehouse = Warehouse.objects.create(
            tenant_id=NEXTGEN_CODE,
            name="Main Store",
            location="Site",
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
            inventory_account=self.inventory_account,
        )
        self.client = APIClient()

    def _seed_accounts(self):
        assets = Account.objects.create(
            tenant_id=NEXTGEN_CODE,
            code="1000",
            name="Assets",
            account_group=Account.AccountGroup.ASSET,
            account_nature=Account.AccountNature.DEBIT,
            level=1,
            is_postable=False,
            is_active=True,
            sort_order=0,
        )
        self.bank = Account.objects.create(
            tenant_id=NEXTGEN_CODE,
            code="1110",
            name="Main Bank",
            parent=assets,
            account_group=Account.AccountGroup.ASSET,
            account_type=Account.AccountType.BANK,
            account_nature=Account.AccountNature.DEBIT,
            level=2,
            is_postable=True,
            is_active=True,
            sort_order=0,
        )
        self.inventory_account = Account.objects.create(
            tenant_id=NEXTGEN_CODE,
            code="1150",
            name="Inventory",
            parent=assets,
            account_group=Account.AccountGroup.ASSET,
            account_type=Account.AccountType.INVENTORY,
            account_nature=Account.AccountNature.DEBIT,
            level=2,
            is_postable=True,
            is_active=True,
            sort_order=0,
        )
        liability = Account.objects.create(
            tenant_id=NEXTGEN_CODE,
            code="2000",
            name="Liabilities",
            account_group=Account.AccountGroup.LIABILITY,
            account_nature=Account.AccountNature.CREDIT,
            level=1,
            is_postable=False,
            is_active=True,
            sort_order=0,
        )
        self.payable = Account.objects.create(
            tenant_id=NEXTGEN_CODE,
            code="2130",
            name="Suppliers Payable",
            parent=liability,
            account_group=Account.AccountGroup.LIABILITY,
            account_type=Account.AccountType.PAYABLE,
            account_nature=Account.AccountNature.CREDIT,
            level=2,
            is_postable=True,
            is_active=True,
            sort_order=0,
        )
        expense_root = Account.objects.create(
            tenant_id=NEXTGEN_CODE,
            code="6000",
            name="Expenses",
            account_group=Account.AccountGroup.EXPENSE,
            account_nature=Account.AccountNature.DEBIT,
            level=1,
            is_postable=False,
            is_active=True,
            sort_order=0,
        )
        self.expense_account = Account.objects.create(
            tenant_id=NEXTGEN_CODE,
            code="6100",
            name="Site Expense",
            parent=expense_root,
            account_group=Account.AccountGroup.EXPENSE,
            account_type=Account.AccountType.GENERAL,
            account_nature=Account.AccountNature.DEBIT,
            level=2,
            is_postable=True,
            is_active=True,
            sort_order=0,
        )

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


class GoLiveFlow1Tests(_GoLiveBase):
    def test_project_budget_procurement_issue_costing(self):
        self._login("golive-admin@test.com")
        project = self.client.post(
            "/api/projects/projects/",
            {
                "name": "Highway Package",
                "customer_id": str(self.customer.id),
                "budget_amount": "5000",
                "contract_value": "8000",
                "budget_lines": [
                    {"category": "MATERIAL", "description": "Steel", "amount": "3000"}
                ],
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(project.status_code, 201, project.data)
        project_id = project.data["data"]["id"]

        self._login("golive-staff@test.com")
        pr = self.client.post(
            "/api/purchase/purchase-requests/",
            {
                "tenant_id": NEXTGEN_CODE,
                "date": date.today().isoformat(),
                "warehouse_id": str(self.warehouse.id),
                "project_id": project_id,
                "purpose": "Steel for highway",
                "lines": [
                    {
                        "item_type": "FINISHED_GOOD",
                        "product_id": str(self.product.id),
                        "quantity": "10",
                    }
                ],
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(pr.status_code, 201, pr.data)
        request_id = pr.data["data"]["id"]
        line_id = pr.data["data"]["lines"][0]["id"]

        self._login("golive-gm@test.com")
        self.client.post(
            f"/api/purchase/purchase-requests/{request_id}/approve/",
            {},
            format="json",
            **self._headers(),
        )
        order = self.client.post(
            "/api/purchase/purchase-orders/",
            {
                "purchase_request_id": request_id,
                "supplier_id": str(self.supplier.id),
                "date": date.today().isoformat(),
                "line_rates": [{"request_line_id": line_id, "rate": "100"}],
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(order.status_code, 201, order.data)
        order_id = order.data["data"]["id"]
        order_line_id = order.data["data"]["lines"][0]["id"]

        grn = self.client.post(
            "/api/purchase/goods-receipts/",
            {
                "purchase_order_id": order_id,
                "date": date.today().isoformat(),
                "lines": [
                    {
                        "purchase_order_line_id": order_line_id,
                        "received_quantity": "10",
                        "accepted_quantity": "10",
                        "rejected_quantity": "0",
                    }
                ],
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(grn.status_code, 201, grn.data)
        self.assertTrue(ProductStock.objects.filter(product=self.product).exists())
        self.assertTrue(PurchaseInvoice.objects.exists())
        self.assertEqual(PurchaseOrder.objects.get(id=order_id).status, PurchaseOrder.Status.RECEIVED)

        self._login("golive-staff@test.com")
        issue = self.client.post(
            "/api/inventory/material-issues/",
            {
                "date": date.today().isoformat(),
                "warehouse_id": str(self.warehouse.id),
                "project_id": project_id,
                "lines": [
                    {
                        "item_type": "FINISHED_GOOD",
                        "product_id": str(self.product.id),
                        "quantity": "4",
                    }
                ],
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(issue.status_code, 201, issue.data)

        self._login("golive-admin@test.com")
        costing = self.client.get(
            f"/api/projects/projects/{project_id}/profitability/",
            **self._headers(),
        )
        self.assertEqual(costing.status_code, 200, costing.data)
        self.assertGreater(Decimal(costing.data["data"]["material_cost"]), Decimal("0"))
        self.assertTrue(
            GoodsReceipt.objects.filter(purchase_order_id=order_id).exists()
        )


class GoLiveFlow2Tests(_GoLiveBase):
    def test_enquiry_to_portal_project_progress(self):
        self._login("golive-staff@test.com")
        enquiry = self.client.post(
            "/api/sales/enquiries/",
            {
                "date": date.today().isoformat(),
                "title": "Bridge package",
                "customer_id": str(self.customer.id),
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(enquiry.status_code, 201, enquiry.data)
        quotation = self.client.post(
            "/api/sales/quotations/",
            {
                "date": date.today().isoformat(),
                "enquiry_id": enquiry.data["data"]["id"],
                "customer_id": str(self.customer.id),
                "warehouse_id": str(self.warehouse.id),
                "lines": [
                    {
                        "product_id": str(self.product.id),
                        "quantity": "1",
                        "rate": "5000",
                        "discount": "0",
                    }
                ],
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(quotation.status_code, 201, quotation.data)
        qid = quotation.data["data"]["id"]
        self.client.post(f"/api/sales/quotations/{qid}/submit/", {}, format="json", **self._headers())

        self._login("golive-gm@test.com")
        approve = self.client.post(
            f"/api/sales/quotations/{qid}/approve/",
            {"comment": "Go-live UAT"},
            format="json",
            **self._headers(),
        )
        self.assertEqual(approve.status_code, 200, approve.data)
        self.client.post(
            f"/api/sales/quotations/{qid}/convert/",
            {"warehouse_id": str(self.warehouse.id)},
            format="json",
            **self._headers(),
        )
        project_resp = self.client.post(
            f"/api/sales/quotations/{qid}/create-project/",
            {},
            format="json",
            **self._headers(),
        )
        self.assertEqual(project_resp.status_code, 200, project_resp.data)
        project_id = project_resp.data["data"]["id"]

        update = self.client.post(
            f"/api/projects/projects/{project_id}/updates/",
            {
                "date": date.today().isoformat(),
                "work_done": "Foundation cast",
                "progress_percent": "25",
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(update.status_code, 201, update.data)
        self.assertTrue(Project.objects.filter(id=project_id).exists())

        create_portal_access(
            customer=self.customer,
            email="client@golive.test",
            password="client1234",
            phone_number="03009998877",
            created_by=self.admin,
        )
        portal_client = APIClient()
        login = portal_client.post(
            "/api/portal/auth/login/",
            {"email": "client@golive.test", "password": "client1234"},
            format="json",
        )
        self.assertEqual(login.status_code, 200, login.content)
        portal_client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        projects = portal_client.get("/api/portal/projects/")
        self.assertEqual(projects.status_code, 200, projects.content)
        rows = projects.data.get("data") or projects.data.get("results") or []
        self.assertTrue(any(row["id"] == project_id for row in rows))


class GoLiveFlow3Tests(_GoLiveBase):
    def test_payment_approval_voucher_and_reports(self):
        self._login("golive-staff@test.com")
        created = self.client.post(
            "/api/accounts/payment-requests/",
            {
                "tenant_id": NEXTGEN_CODE,
                "date": date.today().isoformat(),
                "payee_name": "Contractor",
                "purpose": "Mobilization advance",
                "amount": "1500.00",
                "bank_account_id": str(self.bank.id),
                "expense_account_id": str(self.expense_account.id),
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(created.status_code, 201, created.data)
        request_id = created.data["data"]["id"]

        self._login("golive-gm@test.com")
        approved = self.client.post(
            f"/api/accounts/payment-requests/{request_id}/approve/",
            {"comment": "UAT approve"},
            format="json",
            **self._headers(),
        )
        self.assertEqual(approved.status_code, 200, approved.data)
        voucher = PaymentVoucher.objects.get(payment_request_id=request_id)
        self.assertTrue(
            JournalEntry.objects.filter(
                source_type=JournalEntry.SourceType.PAYMENT_VOUCHER,
                source_id=voucher.id,
            ).exists()
        )

        day_book = self.client.get(
            "/api/accounts/accounts/day-book-report/",
            {
                "from_date": date.today().isoformat(),
                "to_date": date.today().isoformat(),
            },
            **self._headers(),
        )
        self.assertEqual(day_book.status_code, 200, day_book.data)

        dashboard = self.client.get(
            "/api/accounts/accounts/dashboard-overview/",
            **self._headers(),
        )
        self.assertEqual(dashboard.status_code, 200, dashboard.data)
        self.assertIn("operations", dashboard.data["data"])
        self.assertEqual(PaymentRequest.objects.get(id=request_id).status, PaymentRequest.Status.APPROVED)


class GoLiveSecurityTests(_GoLiveBase):
    def test_portal_user_cannot_use_erp_login(self):
        create_portal_access(
            customer=self.customer,
            email="client2@golive.test",
            password="client1234",
            phone_number="03001112233",
            created_by=self.admin,
        )
        response = self.client.post(
            "/api/auth/login/",
            {"email": "client2@golive.test", "password": "client1234"},
            format="json",
        )
        self.assertEqual(response.status_code, 401)