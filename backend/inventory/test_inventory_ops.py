from datetime import date
from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.identity import NEXTGEN_CODE
from accounts.models import Dimension, User
from accounts.roles import ROLE_EMPLOYEE, ROLE_GENERAL_MANAGER, ROLE_SUPER_ADMIN
from inventory.models import (
    Product,
    ProductStock,
    StockAdjustment,
    Unit,
    Warehouse,
)
from inventory.services import sync_product_stock_quantity


class InventoryOperationsTests(TestCase):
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
            username="inv-admin",
            email="inv-admin@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            company_role=ROLE_SUPER_ADMIN,
        )
        self.admin.allowed_dimensions.set([self.dimension])
        self.gm = User.objects.create_user(
            username="inv-gm",
            email="inv-gm@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            parent_user=self.admin,
            company_role=ROLE_GENERAL_MANAGER,
        )
        self.gm.allowed_dimensions.set([self.dimension])
        self.staff = User.objects.create_user(
            username="inv-staff",
            email="inv-staff@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            parent_user=self.admin,
            company_role=ROLE_EMPLOYEE,
            ui_permissions=["dashboard", "inventory_ops"],
        )
        self.staff.allowed_dimensions.set([self.dimension])
        self.warehouse = Warehouse.objects.create(
            tenant_id=NEXTGEN_CODE,
            name="Main Store",
            location="Yard",
            store_type=Warehouse.StoreType.CENTRAL,
        )
        self.project_store = Warehouse.objects.create(
            tenant_id=NEXTGEN_CODE,
            name="Site Store",
            location="Project A",
            store_type=Warehouse.StoreType.PROJECT,
            project_name="Project A",
        )
        self.unit = Unit.objects.create(tenant_id=NEXTGEN_CODE, name="Kg")
        self.product = Product.objects.create(
            tenant_id=NEXTGEN_CODE,
            name="Steel Plate",
            product_type="READY_MADE",
            packaging_cost=Decimal("0"),
            net_amount=Decimal("0"),
            unit=self.unit,
            reorder_level=Decimal("5"),
        )
        ProductStock.objects.create(
            tenant_id=NEXTGEN_CODE,
            warehouse=self.warehouse,
            product=self.product,
            quantity=Decimal("10"),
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

    def _qty(self, warehouse):
        stock = sync_product_stock_quantity(
            NEXTGEN_CODE, warehouse.id, self.product.id
        )
        return stock.quantity

    def test_transfer_moves_quantity_between_stores(self):
        self._login("inv-staff@test.com")
        # Seed opening quantity via adjustment approval so rebuild keeps stock.
        self.client.credentials()
        self._login("inv-admin@test.com")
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
        adjustment_id = created.data["data"]["id"]
        self._login("inv-gm@test.com")
        approved = self.client.post(
            f"/api/inventory/stock-adjustments/{adjustment_id}/approve/",
            {},
            format="json",
            **self._headers(),
        )
        self.assertEqual(approved.status_code, 200, approved.data)
        self.assertEqual(self._qty(self.warehouse), Decimal("10.0000"))

        self._login("inv-staff@test.com")
        transferred = self.client.post(
            "/api/inventory/stock-transfers/",
            {
                "date": date.today().isoformat(),
                "from_warehouse_id": str(self.warehouse.id),
                "to_warehouse_id": str(self.project_store.id),
                "remarks": "Send to site",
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
        self.assertEqual(transferred.status_code, 201, transferred.data)
        self.assertEqual(self._qty(self.warehouse), Decimal("6.0000"))
        self.assertEqual(self._qty(self.project_store), Decimal("4.0000"))

    def test_issue_reduces_store_stock(self):
        self._login("inv-admin@test.com")
        created = self.client.post(
            "/api/inventory/stock-adjustments/",
            {
                "date": date.today().isoformat(),
                "warehouse_id": str(self.project_store.id),
                "reason": "Site count",
                "lines": [
                    {
                        "item_type": "FINISHED_GOOD",
                        "product_id": str(self.product.id),
                        "direction": "INCREASE",
                        "quantity": "6",
                    }
                ],
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(created.status_code, 201, created.data)
        self._login("inv-gm@test.com")
        approved = self.client.post(
            f"/api/inventory/stock-adjustments/{created.data['data']['id']}/approve/",
            {},
            format="json",
            **self._headers(),
        )
        self.assertEqual(approved.status_code, 200, approved.data)

        self._login("inv-staff@test.com")
        issued = self.client.post(
            "/api/inventory/material-issues/",
            {
                "date": date.today().isoformat(),
                "warehouse_id": str(self.project_store.id),
                "project_name": "Project A",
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
        self.assertEqual(self._qty(self.project_store), Decimal("4.0000"))

    def test_staff_cannot_approve_adjustment(self):
        self._login("inv-staff@test.com")
        created = self.client.post(
            "/api/inventory/stock-adjustments/",
            {
                "date": date.today().isoformat(),
                "warehouse_id": str(self.warehouse.id),
                "reason": "Count correction",
                "lines": [
                    {
                        "item_type": "FINISHED_GOOD",
                        "product_id": str(self.product.id),
                        "direction": "INCREASE",
                        "quantity": "1",
                    }
                ],
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(created.status_code, 201, created.data)
        response = self.client.post(
            f"/api/inventory/stock-adjustments/{created.data['data']['id']}/approve/",
            {},
            format="json",
            **self._headers(),
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            StockAdjustment.objects.get(id=created.data["data"]["id"]).status,
            "PENDING",
        )

    def test_low_stock_lists_items_at_reorder_level(self):
        self._login("inv-admin@test.com")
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
                        "quantity": "3",
                    }
                ],
            },
            format="json",
            **self._headers(),
        )
        self._login("inv-gm@test.com")
        self.client.post(
            f"/api/inventory/stock-adjustments/{created.data['data']['id']}/approve/",
            {},
            format="json",
            **self._headers(),
        )
        response = self.client.get("/api/inventory/low-stock/", **self._headers())
        self.assertEqual(response.status_code, 200, response.data)
        names = [row["name"] for row in response.data["data"]]
        self.assertIn("Steel Plate", names)

    def test_stock_history_follows_posting_order(self):
        self._login("inv-admin@test.com")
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
        self._login("inv-gm@test.com")
        approved = self.client.post(
            f"/api/inventory/stock-adjustments/{created.data['data']['id']}/approve/",
            {},
            format="json",
            **self._headers(),
        )
        self.assertEqual(approved.status_code, 200, approved.data)

        self._login("inv-staff@test.com")
        transferred = self.client.post(
            "/api/inventory/stock-transfers/",
            {
                "date": date.today().isoformat(),
                "from_warehouse_id": str(self.warehouse.id),
                "to_warehouse_id": str(self.project_store.id),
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
        self.assertEqual(transferred.status_code, 201, transferred.data)
        issued = self.client.post(
            "/api/inventory/material-issues/",
            {
                "date": date.today().isoformat(),
                "warehouse_id": str(self.project_store.id),
                "project_name": "Project A",
                "lines": [
                    {
                        "item_type": "FINISHED_GOOD",
                        "product_id": str(self.product.id),
                        "quantity": "1",
                    }
                ],
            },
            format="json",
            **self._headers(),
        )
        self.assertEqual(issued.status_code, 201, issued.data)

        response = self.client.get(
            "/api/inventory/stock-history/",
            {
                "item_type": "finished_goods",
                "item_id": str(self.product.id),
            },
            **self._headers(),
        )
        self.assertEqual(response.status_code, 200, response.data)
        rows = response.data["data"]["rows"]
        self.assertEqual(
            [row["document_type"] for row in rows],
            [
                "Stock Adjustment",
                "Stock Transfer Out",
                "Stock Transfer In",
                "Material Issue",
            ],
        )
        self.assertEqual(
            [row["running_quantity"] for row in rows],
            ["10.0000", "6.0000", "10.0000", "9.0000"],
        )
