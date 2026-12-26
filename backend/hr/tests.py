from decimal import Decimal

from django.test import TestCase

from accounts.models import Account, Dimension, JournalEntry, Organisation, User
from hr.models import EmployeeProfile, PayrollRun
from hr.services import build_payroll_line, next_document_number, rebuild_payroll_lines


class HrPayrollTests(TestCase):
    def setUp(self):
        Organisation.objects.create(code="NEXTGEN", name="NextGen Engineering Works")
        self.dimension = Dimension.objects.create(
            code="NEXTGEN_ENGINEERING",
            name="NextGen Engineering Works",
        )
        self.admin = User.objects.create_user(
            username="hradmin",
            email="hradmin@test.com",
            password="test123",
            tenant_id=self.dimension.code,
            company_role=User.CompanyRole.SUPER_ADMIN,
        )
        expense_root = Account.objects.create(
            tenant_id=self.dimension.code,
            code="6000",
            name="Expenses",
            account_group=Account.AccountGroup.EXPENSE,
            account_nature=Account.AccountNature.DEBIT,
            level=1,
            is_postable=False,
        )
        assets = Account.objects.create(
            tenant_id=self.dimension.code,
            code="1000",
            name="Assets",
            account_group=Account.AccountGroup.ASSET,
            account_nature=Account.AccountNature.DEBIT,
            level=1,
            is_postable=False,
        )
        self.expense = Account.objects.create(
            tenant_id=self.dimension.code,
            code="6101",
            name="Salaries",
            parent=expense_root,
            account_group=Account.AccountGroup.EXPENSE,
            account_type=Account.AccountType.GENERAL,
            account_nature=Account.AccountNature.DEBIT,
            level=2,
            is_postable=True,
        )
        self.bank = Account.objects.create(
            tenant_id=self.dimension.code,
            code="1101",
            name="Bank",
            parent=assets,
            account_group=Account.AccountGroup.ASSET,
            account_type=Account.AccountType.BANK,
            account_nature=Account.AccountNature.DEBIT,
            level=2,
            is_postable=True,
        )
        self.employee = EmployeeProfile.objects.create(
            tenant_id=self.dimension.code,
            employee_number=next_document_number(
                EmployeeProfile, self.dimension.code, "employee_number", "EMP"
            ),
            full_name="Test Employee",
            monthly_base_salary=Decimal("30000.0000"),
            created_by=self.admin,
        )

    def test_build_payroll_line_defaults_to_full_month(self):
        payroll = PayrollRun(
            tenant_id=self.dimension.code,
            payroll_number="PAY-00001",
            period_year=2026,
            period_month=1,
            payment_date="2026-01-31",
            salary_expense_account=self.expense,
            payment_bank_account=self.bank,
            created_by=self.admin,
        )
        values = build_payroll_line(self.employee, payroll)
        self.assertGreater(values["net_pay"], Decimal("0"))

    def test_rebuild_payroll_lines_creates_line(self):
        payroll = PayrollRun.objects.create(
            tenant_id=self.dimension.code,
            payroll_number="PAY-00002",
            period_year=2026,
            period_month=2,
            payment_date="2026-02-28",
            salary_expense_account=self.expense,
            payment_bank_account=self.bank,
            created_by=self.admin,
        )
        rebuild_payroll_lines(payroll)
        payroll.refresh_from_db()
        self.assertEqual(payroll.lines.filter(deleted_at__isnull=True).count(), 1)