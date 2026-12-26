from datetime import date
from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.identity import NEXTGEN_CODE
from accounts.models import Account, Dimension, JournalEntry, PaymentRequest, PaymentVoucher, User
from accounts.roles import ROLE_EMPLOYEE, ROLE_GENERAL_MANAGER, ROLE_SUPER_ADMIN


class PaymentApprovalTests(TestCase):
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
            username="pay-admin",
            email="pay-admin@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            company_role=ROLE_SUPER_ADMIN,
        )
        self.admin.allowed_dimensions.set([self.dimension])

        self.gm = User.objects.create_user(
            username="pay-gm",
            email="pay-gm@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            parent_user=self.admin,
            company_role=ROLE_GENERAL_MANAGER,
        )
        self.gm.allowed_dimensions.set([self.dimension])

        self.staff = User.objects.create_user(
            username="pay-staff",
            email="pay-staff@test.com",
            password="secret12",
            tenant_id=NEXTGEN_CODE,
            parent_user=self.admin,
            company_role=ROLE_EMPLOYEE,
            ui_permissions=["dashboard", "payment_requests"],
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
        self.bank = Account.objects.create(
            tenant_id=NEXTGEN_CODE,
            code="1110",
            name="Main Bank",
            parent=self.assets,
            account_group=Account.AccountGroup.ASSET,
            account_type=Account.AccountType.BANK,
            account_nature=Account.AccountNature.DEBIT,
            level=2,
            is_postable=True,
            is_active=True,
            sort_order=0,
        )
        self.expense_root = Account.objects.create(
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
            parent=self.expense_root,
            account_group=Account.AccountGroup.EXPENSE,
            account_type=Account.AccountType.GENERAL,
            account_nature=Account.AccountNature.DEBIT,
            level=2,
            is_postable=True,
            is_active=True,
            sort_order=0,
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
            "/api/accounts/payment-requests/",
            {
                "tenant_id": NEXTGEN_CODE,
                "date": date.today().isoformat(),
                "payee_name": "Steel Supplier",
                "purpose": "Site material advance",
                "amount": "2500.00",
                "bank_account_id": str(self.bank.id),
                "expense_account_id": str(self.expense_account.id),
            },
            format="json",
            **self._headers(),
        )

    def test_staff_can_create_request_without_posting_journal(self):
        self._login("pay-staff@test.com")
        response = self._create_request()
        self.assertEqual(response.status_code, 201, response.data)
        payment_request = PaymentRequest.objects.get(request_number=response.data["data"]["request_number"])
        self.assertEqual(payment_request.status, PaymentRequest.Status.PENDING)
        self.assertFalse(
            JournalEntry.objects.filter(
                source_type=JournalEntry.SourceType.PAYMENT_VOUCHER,
                deleted_at__isnull=True,
            ).exists()
        )

    def test_staff_cannot_approve(self):
        self._login("pay-staff@test.com")
        created = self._create_request()
        request_id = created.data["data"]["id"]
        response = self.client.post(
            f"/api/accounts/payment-requests/{request_id}/approve/",
            {},
            format="json",
            **self._headers(),
        )
        self.assertEqual(response.status_code, 403)

    def test_requester_cannot_approve_own_request(self):
        self._login("pay-gm@test.com")
        created = self._create_request()
        self.assertEqual(created.status_code, 201, created.data)
        request_id = created.data["data"]["id"]
        response = self.client.post(
            f"/api/accounts/payment-requests/{request_id}/approve/",
            {},
            format="json",
            **self._headers(),
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("own", str(response.data).lower())

    def test_gm_approval_issues_voucher_and_posts_journal(self):
        self._login("pay-staff@test.com")
        created = self._create_request()
        request_id = created.data["data"]["id"]

        self._login("pay-gm@test.com")
        response = self.client.post(
            f"/api/accounts/payment-requests/{request_id}/approve/",
            {"comment": "Approved for site"},
            format="json",
            **self._headers(),
        )
        self.assertEqual(response.status_code, 200, response.data)
        voucher = PaymentVoucher.objects.get(payment_request_id=request_id)
        self.assertTrue(voucher.voucher_number.startswith("PV-"))
        entry = JournalEntry.objects.get(
            source_type=JournalEntry.SourceType.PAYMENT_VOUCHER,
            source_id=voucher.id,
            deleted_at__isnull=True,
        )
        lines = list(entry.lines.filter(deleted_at__isnull=True).order_by("created_at"))
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0].account_id, self.expense_account.id)
        self.assertEqual(lines[0].debit, Decimal("2500.0000"))
        self.assertEqual(lines[1].account_id, self.bank.id)
        self.assertEqual(lines[1].credit, Decimal("2500.0000"))

        day_book = self.client.get(
            "/api/accounts/accounts/day-book-report/",
            {
                "from_date": date.today().isoformat(),
                "to_date": date.today().isoformat(),
            },
            **self._headers(),
        )
        self.assertEqual(day_book.status_code, 200, day_book.data)
        references = [
            row["reference"]
            for row in (day_book.data.get("data") or day_book.data).get("entry_rows", [])
        ]
        self.assertIn(voucher.voucher_number, references)

    def test_reject_does_not_issue_voucher(self):
        self._login("pay-staff@test.com")
        created = self._create_request()
        request_id = created.data["data"]["id"]

        self._login("pay-admin@test.com")
        response = self.client.post(
            f"/api/accounts/payment-requests/{request_id}/reject/",
            {"reason": "Need quotation"},
            format="json",
            **self._headers(),
        )
        self.assertEqual(response.status_code, 200, response.data)
        payment_request = PaymentRequest.objects.get(id=request_id)
        self.assertEqual(payment_request.status, PaymentRequest.Status.REJECTED)
        self.assertFalse(PaymentVoucher.objects.filter(payment_request_id=request_id).exists())
