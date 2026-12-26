from datetime import date
from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.identity import NEXTGEN_CODE
from accounts.models import Account, Dimension, JournalEntry, User
from accounts.roles import ROLE_EMPLOYEE, ROLE_GENERAL_MANAGER, ROLE_SUPER_ADMIN
from inventory.models import Product, ProductStock, Supplier, Unit, Warehouse
from purchase.models import GoodsReceipt, PurchaseInvoice, PurchaseOrder, PurchaseRequest


class ProcurementFlowTests(TestCase):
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
            username="proc-admin",
            email="proc-admin@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            company_role=ROLE_SUPER_ADMIN,
        )
        self.admin.allowed_dimensions.set([self.dimension])
        self.gm = User.objects.create_user(
            username="proc-gm",
            email="proc-gm@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            parent_user=self.admin,
            company_role=ROLE_GENERAL_MANAGER,
        )
        self.gm.allowed_dimensions.set([self.dimension])
        self.staff = User.objects.create_user(
            username="proc-staff",
            email="proc-staff@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            parent_user=self.admin,
            company_role=ROLE_EMPLOYEE,
            ui_permissions=["dashboard", "procurement"],
        )
        self.staff.allowed_dimensions.set([self.dimension])

        self.assets = Account.objects.create(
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
        self.inventory_account = Account.objects.create(
            tenant_id=NEXTGEN_CODE,
            code="1150",
            name="Inventory",
            parent=self.assets,
            account_group=Account.AccountGroup.ASSET,
            account_type=Account.AccountType.INVENTORY,
            account_nature=Account.AccountNature.DEBIT,
            level=2,
            is_postable=True,
            is_active=True,
            sort_order=0,
        )
        self.liability = Account.objects.create(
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
            parent=self.liability,
            account_group=Account.AccountGroup.LIABILITY,
            account_type=Account.AccountType.PAYABLE,
            account_nature=Account.AccountNature.CREDIT,
            level=2,
            is_postable=True,
            is_active=True,
            sort_order=0,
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
            net_amount=Decimal("0"),
            unit=self.unit,
            inventory_account=self.inventory_account,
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

    def _create_request(self):
        return self.client.post(
            "/api/purchase/purchase-requests/",
            {
                "tenant_id": NEXTGEN_CODE,
                "date": date.today().isoformat(),
                "warehouse_id": str(self.warehouse.id),
                "purpose": "Site steel",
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

    def test_staff_request_does_not_increase_stock(self):
        self._login("proc-staff@test.com")
        response = self._create_request()
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["data"]["status"], "PENDING")
        stock = ProductStock.objects.filter(product=self.product, warehouse=self.warehouse).first()
        self.assertTrue(stock is None or stock.quantity == 0)
        self.assertFalse(PurchaseInvoice.objects.exists())

    def test_staff_cannot_approve_purchase_request(self):
        self._login("proc-staff@test.com")
        created = self._create_request()
        request_id = created.data["data"]["id"]
        response = self.client.post(
            f"/api/purchase/purchase-requests/{request_id}/approve/",
            {},
            format="json",
            **self._headers(),
        )
        self.assertEqual(response.status_code, 403)

    def test_requester_cannot_approve_own_purchase_request(self):
        self._login("proc-gm@test.com")
        created = self._create_request()
        request_id = created.data["data"]["id"]
        response = self.client.post(
            f"/api/purchase/purchase-requests/{request_id}/approve/",
            {},
            format="json",
            **self._headers(),
        )
        self.assertEqual(response.status_code, 400)

    def test_grn_posts_only_accepted_qty_and_creates_bill(self):
        self._login("proc-staff@test.com")
        created = self._create_request()
        request_id = created.data["data"]["id"]
        request_line_id = created.data["data"]["lines"][0]["id"]

        self._login("proc-gm@test.com")
        approved = self.client.post(
            f"/api/purchase/purchase-requests/{request_id}/approve/",
            {},
            format="json",
            **self._headers(),
        )
        self.assertEqual(approved.status_code, 200, approved.data)

        rfq = self.client.post(
            "/api/purchase/rfqs/",
            {
                "purchase_request_id": request_id,
                "date": date.today().isoformat(),
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(rfq.status_code, 201, rfq.data)
        rfq_id = rfq.data["data"]["id"]
        quote = self.client.post(
            f"/api/purchase/rfqs/{rfq_id}/quotes/",
            {
                "supplier_id": str(self.supplier.id),
                "lines": [{"request_line_id": request_line_id, "rate": "100"}],
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(quote.status_code, 200, quote.data)
        quote_id = quote.data["data"]["quotes"][0]["id"]

        order = self.client.post(
            "/api/purchase/purchase-orders/",
            {
                "purchase_request_id": request_id,
                "quote_id": quote_id,
                "date": date.today().isoformat(),
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(order.status_code, 201, order.data)
        order_id = order.data["data"]["id"]
        order_line_id = order.data["data"]["lines"][0]["id"]

        receipt = self.client.post(
            "/api/purchase/goods-receipts/",
            {
                "purchase_order_id": order_id,
                "date": date.today().isoformat(),
                "lines": [
                    {
                        "purchase_order_line_id": order_line_id,
                        "received_quantity": "10",
                        "accepted_quantity": "8",
                        "rejected_quantity": "2",
                    }
                ],
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(receipt.status_code, 201, receipt.data)
        self.assertTrue(receipt.data["data"]["invoice_number"].startswith("PINV-"))

        stock = ProductStock.objects.get(product=self.product, warehouse=self.warehouse)
        self.assertEqual(stock.quantity, Decimal("8.0000"))
        invoice = PurchaseInvoice.objects.get()
        self.assertEqual(invoice.lines.get().quantity, Decimal("8.0000"))
        self.assertEqual(invoice.goods_receipt_id, GoodsReceipt.objects.get().id)
        self.assertTrue(
            JournalEntry.objects.filter(
                source_type=JournalEntry.SourceType.PURCHASE_INVOICE,
                source_id=invoice.id,
                deleted_at__isnull=True,
            ).exists()
        )
        purchase_order = PurchaseOrder.objects.get(id=order_id)
        self.assertEqual(purchase_order.status, PurchaseOrder.Status.PARTIAL)
        locked = self.client.put(
            f"/api/purchase/purchase-invoices/{invoice.id}/",
            {
                "date": date.today().isoformat(),
                "supplier_id": str(self.supplier.id),
                "warehouse_id": str(self.warehouse.id),
                "lines": [
                    {
                        "item_type": "FINISHED_GOOD",
                        "product_id": str(self.product.id),
                        "quantity": "10",
                        "rate": "100",
                    }
                ],
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(locked.status_code, 400, locked.data)
        invoice.refresh_from_db()
        self.assertEqual(invoice.lines.get().quantity, Decimal("8.0000"))

    def test_direct_po_without_rfq(self):
        self._login("proc-staff@test.com")
        created = self._create_request()
        request_id = created.data["data"]["id"]
        request_line_id = created.data["data"]["lines"][0]["id"]
        self._login("proc-admin@test.com")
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
                "line_rates": [{"request_line_id": request_line_id, "rate": "90"}],
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(order.status_code, 201, order.data)
        self.assertEqual(PurchaseRequest.objects.get(id=request_id).status, "APPROVED")
