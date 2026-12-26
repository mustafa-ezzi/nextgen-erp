from decimal import Decimal

from django.db.models import Sum
from rest_framework.exceptions import ValidationError

from inventory.models import (
    MaterialIssueLine,
    Product,
    ProductStock,
    RawMaterial,
    Stock,
    StockAdjustmentLine,
    StockTransferLine,
)
from inventory.services import (
    quantize_money,
    rebuild_product_costing,
    sync_product_stock_quantity,
    sync_raw_material_stock_quantity,
)


def next_document_number(model, tenant_id, field_name, prefix):
    count = model.objects.filter(tenant_id=tenant_id).count() + 1
    return f"{prefix}-{count:05d}"


def current_warehouse_quantity(tenant_id, warehouse_id, item_type, item_id):
    if item_type == "FINISHED_GOOD":
        sync_product_stock_quantity(tenant_id, warehouse_id, item_id)
        stock = ProductStock.objects.filter(
            tenant_id=tenant_id,
            warehouse_id=warehouse_id,
            product_id=item_id,
            deleted_at__isnull=True,
        ).first()
        return quantize_money(stock.quantity if stock else 0)
    sync_raw_material_stock_quantity(tenant_id, warehouse_id, item_id)
    stock = Stock.objects.filter(
        tenant_id=tenant_id,
        warehouse_id=warehouse_id,
        raw_material_id=item_id,
        deleted_at__isnull=True,
    ).first()
    return quantize_money(stock.quantity if stock else 0)


def line_item_id(line):
    if line.item_type == "FINISHED_GOOD":
        return line.product_id
    return line.raw_material_id


def line_item_name(line):
    if line.item_type == "FINISHED_GOOD" and line.product:
        return line.product.name
    if line.raw_material:
        return line.raw_material.name
    return "Item"


def assert_available_quantity(tenant_id, warehouse_id, item_type, item_id, quantity, item_name=""):
    available = current_warehouse_quantity(tenant_id, warehouse_id, item_type, item_id)
    needed = quantize_money(quantity)
    if needed > available:
        label = item_name or "Item"
        raise ValidationError(
            f"{label} has only {available} available in the selected store."
        )
    return available


def sync_line_stock(tenant_id, warehouse_ids, line):
    item_id = line_item_id(line)
    if not item_id:
        return
    for warehouse_id in warehouse_ids:
        if line.item_type == "FINISHED_GOOD":
            sync_product_stock_quantity(tenant_id, warehouse_id, item_id)
        else:
            sync_raw_material_stock_quantity(tenant_id, warehouse_id, item_id)


def sync_document_stock(tenant_id, warehouse_ids, lines):
    product_ids = set()
    for line in lines:
        sync_line_stock(tenant_id, warehouse_ids, line)
        if line.item_type == "FINISHED_GOOD" and line.product_id:
            product_ids.add(line.product_id)
    if product_ids:
        rebuild_product_costing(tenant_id, product_ids)


def total_item_quantity(tenant_id, item_type, item_id):
    if item_type == "FINISHED_GOOD":
        total = (
            ProductStock.objects.filter(
                tenant_id=tenant_id,
                product_id=item_id,
                deleted_at__isnull=True,
            ).aggregate(total=Sum("quantity"))["total"]
            or 0
        )
    else:
        total = (
            Stock.objects.filter(
                tenant_id=tenant_id,
                raw_material_id=item_id,
                deleted_at__isnull=True,
            ).aggregate(total=Sum("quantity"))["total"]
            or 0
        )
    return quantize_money(total)


def low_stock_rows(tenant_ids):
    rows = []
    products = Product.objects.filter(
        tenant_id__in=tenant_ids,
        deleted_at__isnull=True,
        reorder_level__gt=0,
    ).select_related("unit")
    for product in products:
        quantity = total_item_quantity(product.tenant_id, "FINISHED_GOOD", product.id)
        if quantity <= quantize_money(product.reorder_level):
            rows.append(
                {
                    "id": str(product.id),
                    "item_type": "FINISHED_GOOD",
                    "item_type_label": "Finished Good",
                    "name": product.name,
                    "code": product.sku or "",
                    "unit": getattr(product.unit, "name", "") or "",
                    "quantity": str(quantity),
                    "reorder_level": str(quantize_money(product.reorder_level)),
                    "tenant_id": product.tenant_id,
                }
            )

    materials = RawMaterial.objects.filter(
        tenant_id__in=tenant_ids,
        deleted_at__isnull=True,
        reorder_level__gt=0,
    ).select_related("purchase_unit")
    for material in materials:
        quantity = total_item_quantity(material.tenant_id, "RAW_MATERIAL", material.id)
        if quantity <= quantize_money(material.reorder_level):
            rows.append(
                {
                    "id": str(material.id),
                    "item_type": "RAW_MATERIAL",
                    "item_type_label": "Raw Material",
                    "name": material.name,
                    "code": "",
                    "unit": getattr(material.purchase_unit, "name", "") or "",
                    "quantity": str(quantity),
                    "reorder_level": str(quantize_money(material.reorder_level)),
                    "tenant_id": material.tenant_id,
                }
            )
    rows.sort(key=lambda row: (row["name"].lower(), row["item_type"]))
    return rows


def assert_lines_available(tenant_id, warehouse_id, lines):
    needed = {}
    names = {}
    for line in lines:
        item_id = line_item_id(line)
        key = (line.item_type, str(item_id))
        needed[key] = needed.get(key, Decimal("0")) + quantize_money(line.quantity)
        names[key] = line_item_name(line)
    for (item_type, item_id), quantity in needed.items():
        assert_available_quantity(
            tenant_id,
            warehouse_id,
            item_type,
            item_id,
            quantity,
            names[(item_type, item_id)],
        )
