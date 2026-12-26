from decimal import Decimal

from django.db.models import Sum

from inventory.services import (
    rebuild_product_costing,
    sync_product_stock_quantity,
    sync_raw_material_stock_quantity,
)
from inventory.models import Product, RawMaterial
from purchase.models import (
    GoodsReceiptLine,
    PurchaseInvoice,
    PurchaseInvoiceLine,
    PurchaseOrder,
)
from purchase.services import quantize_money


def next_document_number(model, tenant_id, field_name, prefix):
    count = model.objects.filter(tenant_id=tenant_id).count() + 1
    return f"{prefix}-{count:05d}"


def accepted_quantity_for_order_line(order_line, excluded_receipt_id=None):
    queryset = GoodsReceiptLine.objects.filter(
        purchase_order_line=order_line,
        deleted_at__isnull=True,
        goods_receipt__deleted_at__isnull=True,
    )
    if excluded_receipt_id:
        queryset = queryset.exclude(goods_receipt_id=excluded_receipt_id)
    total = queryset.aggregate(total=Sum("accepted_quantity"))["total"] or Decimal("0")
    return quantize_money(total)


def remaining_quantity_for_order_line(order_line, excluded_receipt_id=None):
    remaining = quantize_money(order_line.quantity) - accepted_quantity_for_order_line(
        order_line,
        excluded_receipt_id=excluded_receipt_id,
    )
    return max(remaining, Decimal("0.0000"))


def refresh_purchase_order_status(purchase_order):
    lines = list(
        purchase_order.lines.filter(deleted_at__isnull=True)
    )
    if not lines:
        return purchase_order
    accepted_any = False
    fully_received = True
    for line in lines:
        accepted = accepted_quantity_for_order_line(line)
        if accepted > 0:
            accepted_any = True
        if accepted < quantize_money(line.quantity):
            fully_received = False
    if fully_received:
        purchase_order.status = PurchaseOrder.Status.RECEIVED
    elif accepted_any:
        purchase_order.status = PurchaseOrder.Status.PARTIAL
    else:
        purchase_order.status = PurchaseOrder.Status.ISSUED
    purchase_order.save(update_fields=["status", "updated_at"])
    return purchase_order


def sync_goods_receipt_stock(goods_receipt):
    product_ids = set()
    raw_material_ids = set()
    for line in goods_receipt.lines.filter(deleted_at__isnull=True):
        if line.item_type == "FINISHED_GOOD" and line.product_id:
            sync_product_stock_quantity(
                line.tenant_id or goods_receipt.tenant_id,
                goods_receipt.warehouse_id,
                line.product_id,
            )
            product_ids.add(line.product_id)
        elif line.item_type == "RAW_MATERIAL" and line.raw_material_id:
            sync_raw_material_stock_quantity(
                goods_receipt.tenant_id,
                goods_receipt.warehouse_id,
                line.raw_material_id,
            )
            raw_material_ids.add(line.raw_material_id)
    if product_ids:
        rebuild_product_costing(goods_receipt.tenant_id, product_ids)
    return product_ids, raw_material_ids


def create_invoice_from_goods_receipt(goods_receipt, request=None):
    accepted_lines = [
        line
        for line in goods_receipt.lines.filter(deleted_at__isnull=True).select_related(
            "product",
            "raw_material",
        )
        if quantize_money(line.accepted_quantity) > 0
    ]
    if not accepted_lines:
        return None

    purchase_order = goods_receipt.purchase_order
    invoice = PurchaseInvoice.objects.create(
        tenant_id=goods_receipt.tenant_id,
        invoice_number=next_document_number(
            PurchaseInvoice, goods_receipt.tenant_id, "invoice_number", "PINV"
        ),
        date=goods_receipt.date,
        supplier_id=purchase_order.supplier_id,
        warehouse_id=goods_receipt.warehouse_id,
        goods_receipt=goods_receipt,
        remarks=f"Supplier bill for {goods_receipt.receipt_number}",
        invoice_discount=Decimal("0"),
        gross_amount=Decimal("0"),
        net_amount=Decimal("0"),
    )
    gross = Decimal("0")
    product_ids = set()
    for line in accepted_lines:
        quantity = quantize_money(line.accepted_quantity)
        rate = quantize_money(line.rate)
        amount = quantize_money(quantity * rate)
        uom_id = None
        line_tenant_id = goods_receipt.tenant_id
        if line.item_type == "RAW_MATERIAL" and line.raw_material_id:
            raw_material = line.raw_material or RawMaterial.objects.filter(id=line.raw_material_id).first()
            uom_id = getattr(raw_material, "purchase_unit_id", None)
            line_tenant_id = getattr(raw_material, "tenant_id", None) or line_tenant_id
        elif line.product_id:
            product = line.product or Product.objects.filter(id=line.product_id).first()
            uom_id = getattr(product, "unit_id", None)
            line_tenant_id = getattr(product, "tenant_id", None) or line_tenant_id
            product_ids.add(line.product_id)
        PurchaseInvoiceLine.objects.create(
            tenant_id=line_tenant_id,
            invoice=invoice,
            item_type=line.item_type,
            product_id=line.product_id,
            raw_material_id=line.raw_material_id,
            uom_id=uom_id,
            quantity=quantity,
            rate=rate,
            amount=amount,
            discount=Decimal("0"),
            total_amount=amount,
        )
        gross += amount
    invoice.gross_amount = quantize_money(gross)
    invoice.net_amount = invoice.gross_amount
    invoice.save(update_fields=["gross_amount", "net_amount", "updated_at"])
    if product_ids:
        rebuild_product_costing(invoice.tenant_id, product_ids)
    return invoice


