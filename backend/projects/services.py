from decimal import Decimal

from django.db.models import Sum

from inventory.models import MaterialIssueLine, ProductCostState
from inventory.services import quantize_money
from projects.models import Project, ProjectExpense
from sales.models import SalesInvoice


def next_project_number(tenant_id):
    count = Project.objects.filter(tenant_id=tenant_id).count() + 1
    return f"PRJ-{count:05d}"


def _money(value):
    return quantize_money(value or 0)


def material_issue_cost(project):
    total = Decimal("0")
    lines = (
        MaterialIssueLine.objects.filter(
            tenant_id=project.tenant_id,
            deleted_at__isnull=True,
            issue__deleted_at__isnull=True,
            issue__project_id=project.id,
        )
        .select_related("product", "raw_material")
    )
    for line in lines:
        quantity = Decimal(str(line.quantity or 0))
        if quantity <= 0:
            continue
        if line.item_type == "FINISHED_GOOD" and line.product_id:
            cost_state = ProductCostState.objects.filter(
                tenant_id=project.tenant_id,
                product_id=line.product_id,
                deleted_at__isnull=True,
            ).first()
            unit_cost = (
                cost_state.average_cost
                if cost_state
                else (line.product.confirmed_unit_cost or line.product.net_amount or 0)
            )
        elif line.raw_material_id:
            unit_cost = line.raw_material.purchase_price or 0
        else:
            unit_cost = 0
        total += quantity * Decimal(str(unit_cost or 0))
    return _money(total)


def project_expense_total(project):
    total = (
        ProjectExpense.objects.filter(
            project=project, deleted_at__isnull=True
        ).aggregate(total=Sum("amount"))["total"]
        or 0
    )
    return _money(total)


def project_billed_amount(project):
    invoiced = (
        SalesInvoice.objects.filter(
            tenant_id=project.tenant_id,
            project_id=project.id,
            deleted_at__isnull=True,
        ).aggregate(total=Sum("net_amount"))["total"]
        or 0
    )
    invoiced = _money(invoiced)
    if invoiced > 0:
        return invoiced
    return _money(project.contract_value)


def project_costing(project):
    budget_lines_total = _money(
        project.budget_lines.filter(deleted_at__isnull=True).aggregate(total=Sum("amount"))[
            "total"
        ]
        or 0
    )
    budget = _money(project.budget_amount) or budget_lines_total
    material_cost = material_issue_cost(project)
    expense_cost = project_expense_total(project)
    actual = _money(material_cost + expense_cost)
    billed = project_billed_amount(project)
    profit = _money(billed - actual)
    variance = _money(budget - actual)
    return {
        "budget_amount": str(budget),
        "budget_lines_total": str(budget_lines_total),
        "estimated_cost": str(_money(project.estimated_cost)),
        "contract_value": str(_money(project.contract_value)),
        "material_cost": str(material_cost),
        "expense_cost": str(expense_cost),
        "actual_cost": str(actual),
        "billed_amount": str(billed),
        "profit": str(profit),
        "budget_variance": str(variance),
    }
