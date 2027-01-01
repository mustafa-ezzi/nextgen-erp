"""
Seed demo master data for QA on staging/production (Railway).

Safe to re-run: uses fixed "QA Demo …" names per tenant.

Example (Railway — use SSH; local `railway run` can hit SQLite or an unreachable private DB host):
  railway ssh --environment production --service miraculous-upliftment python manage.py seed_qa_data
  railway ssh ... python manage.py seed_qa_data --tenants NEXTGEN_ENGINEERING
"""

from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.dimensions import ensure_default_dimensions, seed_default_coa_for_dimension
from accounts.identity import AL_ABBAS_CODE, NEXTGEN_CODE
from accounts.models import User
from accounts.roles import ROLE_SUPER_ADMIN
from hr.models import EmployeeProfile
from inventory.inventory_ops_services import next_document_number, sync_document_stock
from inventory.models import (
    Brand,
    Category,
    Customer,
    Product,
    RawMaterial,
    Salesman,
    Size,
    StockAdjustment,
    StockAdjustmentLine,
    Supplier,
    Unit,
    Warehouse,
)
from inventory.party_accounts import resolve_default_payable_account, resolve_default_receivable_account
from projects.models import Project, ProjectBudgetLine, ProjectStage
from projects.services import next_project_number
from sales.models import SalesEnquiry

QA_TAG = "QA Demo"


def _resolve_admin(tenant_id):
    admin = (
        User.objects.filter(email="admin@nextgen.test", is_active=True).first()
        or User.objects.filter(company_role=ROLE_SUPER_ADMIN, is_active=True).first()
    )
    if not admin:
        raise RuntimeError("No Super Admin found. Run: python manage.py seed_users")
    return admin


def _inventory_account(tenant_id):
    from accounts.models import Account

    return Account.objects.filter(
        tenant_id=tenant_id,
        deleted_at__isnull=True,
        is_active=True,
        is_postable=True,
        account_type=Account.AccountType.INVENTORY,
    ).first()


class Command(BaseCommand):
    help = "Seed QA demo suppliers, customers, warehouses, projects, stock, and related masters."

    def add_arguments(self, parser):
        parser.add_argument(
            "--tenants",
            default="all",
            help="Comma-separated tenant codes, or 'all' for NextGen + AL ABBAS.",
        )
        parser.add_argument(
            "--skip-stock",
            action="store_true",
            help="Do not post opening stock adjustment.",
        )
        parser.add_argument(
            "--skip-portal",
            action="store_true",
            help="Do not create client portal login for the QA customer.",
        )

    def handle(self, *args, **options):
        ensure_default_dimensions()
        tenant_codes = self._tenant_codes(options["tenants"])
        for code in tenant_codes:
            seed_default_coa_for_dimension(code)
            summary = seed_qa_for_tenant(
                code,
                skip_stock=options["skip_stock"],
                skip_portal=options["skip_portal"],
            )
            self.stdout.write(self.style.SUCCESS(f"{code}: {summary}"))

    def _tenant_codes(self, raw):
        if (raw or "").strip().lower() in {"", "all", "both"}:
            return [NEXTGEN_CODE, AL_ABBAS_CODE]
        return [part.strip() for part in raw.split(",") if part.strip()]


@transaction.atomic
def seed_qa_for_tenant(tenant_id, *, skip_stock=False, skip_portal=False):
    admin = _resolve_admin(tenant_id)
    created = []

    unit, is_new = Unit.objects.get_or_create(
        tenant_id=tenant_id,
        name=f"{QA_TAG} Unit (Ton)",
        defaults={
            "base_quantity": Decimal("1"),
            "breakdown_unit": "",
            "breakdown_quantity": Decimal("1"),
        },
    )
    if is_new:
        created.append("unit")

    inv_acct = _inventory_account(tenant_id)

    warehouse, is_new = Warehouse.objects.get_or_create(
        tenant_id=tenant_id,
        name=f"{QA_TAG} Central Store",
        defaults={
            "location": "Main yard",
            "store_type": Warehouse.StoreType.CENTRAL,
        },
    )
    if is_new:
        created.append("warehouse")

    recv_acct = resolve_default_receivable_account([tenant_id])
    customer, is_new = Customer.objects.get_or_create(
        tenant_id=tenant_id,
        business_name=f"{QA_TAG} - Acme Construction",
        defaults={
            "name": "Acme Construction",
            "email": "qa-customer@demo.test",
            "phone_number": "03001234567",
            "address": "Plot 12, Industrial Area",
            "account": recv_acct,
            "created_by": admin,
        },
    )
    if is_new:
        created.append("customer")

    pay_acct = resolve_default_payable_account([tenant_id])
    supplier, is_new = Supplier.objects.get_or_create(
        tenant_id=tenant_id,
        business_name=f"{QA_TAG} - National Steel",
        defaults={
            "name": "National Steel",
            "email": "qa-supplier@demo.test",
            "phone_number": "0421111222",
            "address": "Steel Market",
            "account": pay_acct,
            "created_by": admin,
        },
    )
    if is_new:
        created.append("supplier")

    salesman, is_new = Salesman.objects.get_or_create(
        tenant_id=tenant_id,
        code="QA-SM",
        defaults={
            "name": f"{QA_TAG} Field Rep",
            "email": "qa-sales@demo.test",
            "phone_number": "03009990000",
        },
    )
    if is_new:
        created.append("salesman")

    product, is_new = Product.objects.get_or_create(
        tenant_id=tenant_id,
        sku="QA-FG-001",
        defaults={
            "name": f"{QA_TAG} Steel Plate",
            "product_type": "READY_MADE",
            "packaging_cost": Decimal("0"),
            "net_amount": Decimal("1500"),
            "confirmed_unit_cost": Decimal("1200"),
            "direct_price": Decimal("1500"),
            "reorder_level": Decimal("10"),
            "unit": unit,
            "inventory_account": inv_acct,
        },
    )
    if is_new:
        created.append("product")

    brand, _ = Brand.objects.get_or_create(
        tenant_id=tenant_id,
        name=f"{QA_TAG} Brand",
    )
    category, _ = Category.objects.get_or_create(
        tenant_id=tenant_id,
        name=f"{QA_TAG} Materials",
    )
    size, _ = Size.objects.get_or_create(
        tenant_id=tenant_id,
        name="12mm",
    )
    raw, is_new = RawMaterial.objects.get_or_create(
        tenant_id=tenant_id,
        name=f"{QA_TAG} Rebar 12mm",
        defaults={
            "brand": brand,
            "category": category,
            "size": size,
            "purchase_price": Decimal("250"),
            "selling_price": Decimal("280"),
            "reorder_level": Decimal("500"),
            "purchase_unit": unit,
            "selling_unit": unit,
            "inventory_account": inv_acct,
        },
    )
    if is_new:
        created.append("raw_material")

    project_name = f"{QA_TAG} Highway Package"
    project = Project.objects.filter(
        tenant_id=tenant_id,
        name=project_name,
        deleted_at__isnull=True,
    ).first()
    if not project:
        project = Project.objects.create(
            tenant_id=tenant_id,
            project_number=next_project_number(tenant_id),
            name=project_name,
            customer=customer,
            site_location="Km 45 Motorway",
            description="Pre-loaded project for QA flows",
            project_manager=admin,
            status=Project.Status.ACTIVE,
            progress_percent=Decimal("15"),
            budget_amount=Decimal("5000000"),
            estimated_cost=Decimal("4200000"),
            contract_value=Decimal("6500000"),
            start_date=date.today(),
            created_by=admin,
        )
        ProjectBudgetLine.objects.create(
            tenant_id=tenant_id,
            project=project,
            category="MATERIAL",
            description="Structural steel",
            amount=Decimal("2000000"),
        )
        ProjectStage.objects.create(
            tenant_id=tenant_id,
            project=project,
            name="Foundation",
            status="IN_PROGRESS",
            progress_percent=Decimal("40"),
        )
        created.append("project")

    store, is_new = Warehouse.objects.get_or_create(
        tenant_id=tenant_id,
        name=f"{QA_TAG} Project Store - {project.project_number}",
        defaults={
            "location": project.site_location,
            "store_type": Warehouse.StoreType.PROJECT,
            "project": project,
            "project_name": project.name,
        },
    )
    if is_new:
        created.append("project_store")

    enquiry_title = f"{QA_TAG} Bridge expansion enquiry"
    if not SalesEnquiry.objects.filter(
        tenant_id=tenant_id,
        title=enquiry_title,
        deleted_at__isnull=True,
    ).exists():
        SalesEnquiry.objects.create(
            tenant_id=tenant_id,
            enquiry_number=next_document_number(
                SalesEnquiry, tenant_id, "enquiry_number", "ENQ"
            ),
            date=date.today(),
            title=enquiry_title,
            customer=customer,
            source="QA seed",
            remarks="Use for quotation / approval tests",
            created_by=admin,
        )
        created.append("enquiry")

    employee_no = "QA-EMP-001"
    if not EmployeeProfile.objects.filter(
        tenant_id=tenant_id,
        employee_number=employee_no,
        deleted_at__isnull=True,
    ).exists():
        EmployeeProfile.objects.create(
            tenant_id=tenant_id,
            employee_number=employee_no,
            full_name=f"{QA_TAG} Site Engineer",
            email="qa-employee@demo.test",
            department="Projects",
            designation="Engineer",
            join_date=date.today(),
            monthly_base_salary=Decimal("85000"),
            created_by=admin,
        )
        created.append("employee")

    if not skip_stock:
        from inventory.inventory_ops_services import current_warehouse_quantity

        on_hand = current_warehouse_quantity(
            tenant_id, warehouse.id, "FINISHED_GOOD", product.id
        )
        if on_hand < Decimal("50") and not StockAdjustment.objects.filter(
            tenant_id=tenant_id,
            reason=f"{QA_TAG} opening stock",
            deleted_at__isnull=True,
        ).exists():
            adjustment = StockAdjustment.objects.create(
                tenant_id=tenant_id,
                adjustment_number=next_document_number(
                    StockAdjustment, tenant_id, "adjustment_number", "ADJ"
                ),
                date=date.today(),
                warehouse=warehouse,
                reason=f"{QA_TAG} opening stock",
                status=StockAdjustment.Status.APPROVED,
                created_by=admin,
                decided_by=admin,
                decided_at=timezone.now(),
                decision_comment="QA seed",
            )
            line = StockAdjustmentLine.objects.create(
                tenant_id=tenant_id,
                adjustment=adjustment,
                item_type="FINISHED_GOOD",
                product=product,
                direction=StockAdjustmentLine.Direction.INCREASE,
                quantity=Decimal("100"),
            )
            sync_document_stock(tenant_id, [warehouse.id], [line])
            created.append("stock")

    if not skip_portal:
        from portal.models import CustomerPortalAccess
        from portal.services import create_portal_access

        portal_email = "qa-portal@demo.test"
        if not CustomerPortalAccess.objects.filter(
            customer=customer,
            deleted_at__isnull=True,
        ).exists():
            try:
                create_portal_access(
                    customer=customer,
                    email=portal_email,
                    password="qaPortal123",
                    phone_number="03001234567",
                    created_by=admin,
                )
                created.append("portal")
            except Exception:
                pass

    if created:
        return f"created/updated: {', '.join(created)}"
    return "already present (no changes)"