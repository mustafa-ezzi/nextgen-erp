from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from accounts.models import Dimension, Organisation
from accounts.roles import apply_role_defaults
from common.dashboard_operations import build_dashboard_operations
from common.go_live import build_readiness_report
from common.nextgen_reports import project_profitability_report
from inventory.models import Customer
from projects.models import Project

User = get_user_model()


class Phase9ReportTests(APITestCase):
    def setUp(self):
        self.org, _ = Organisation.objects.get_or_create(
            code="TEST_PHASE9_ORG",
            defaults={"name": "Phase 9 test"},
        )
        self.dimension, _ = Dimension.objects.get_or_create(
            code="TEST_PHASE9_DIM",
            defaults={
                "organisation": self.org,
                "name": "Phase 9 division",
                "is_active": True,
            },
        )
        self.admin = User.objects.create_user(
            username="phase9@test",
            email="phase9@test",
            password="phase9123",
            tenant_id=self.dimension.code,
        )
        self.admin.allowed_dimensions.add(self.dimension)
        apply_role_defaults(self.admin, "SUPER_ADMIN")
        self.admin.save()

    def test_dashboard_operations_and_project_report(self):
        customer = Customer.objects.create(
            tenant_id=self.dimension.code,
            name="Site Owner",
            business_name="Site Owner",
            created_by=self.admin,
        )
        Project.objects.create(
            tenant_id=self.dimension.code,
            project_number="PRJ-90001",
            name="Highway Package",
            customer=customer,
            created_by=self.admin,
            budget_amount=100000,
        )
        ops = build_dashboard_operations(self.admin, self.dimension.code)
        self.assertGreaterEqual(ops["projects"]["active"], 1)
        report = project_profitability_report(self.dimension.code)
        self.assertEqual(report["project_count"], 1)
        self.assertEqual(report["rows"][0]["name"], "Highway Package")

    def test_readiness_report_structure(self):
        payload = build_readiness_report()
        self.assertIn("checks", payload)
        self.assertIn("flows", payload)
        self.assertEqual(len(payload["flows"]), 3)