from django.conf import settings
from django.db import models

from accounts.models import Account
from common.models import BaseModel
from inventory.models import PartyOpeningBalance, Product, RawMaterial, Supplier, Unit, Warehouse


class PurchaseInvoice(BaseModel):
    invoice_number = models.CharField(max_length=50)
    date = models.DateField()
    due_date = models.DateField(null=True, blank=True)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="purchase_invoices")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="purchase_invoices")
    goods_receipt = models.OneToOneField(
        "GoodsReceipt",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="purchase_invoice",
    )
    remarks = models.TextField(blank=True, default="")
    invoice_discount = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    gross_amount = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    net_amount = models.DecimalField(max_digits=14, decimal_places=4, default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "invoice_number"],
                condition=models.Q(deleted_at__isnull=True),
                name="unique_active_purchase_invoice_number_per_tenant",
            )
        ]
        ordering = ["-date", "-created_at"]

    def __str__(self):
        return self.invoice_number


class PurchaseInvoiceLine(BaseModel):
    ITEM_TYPE_CHOICES = [
        ("RAW_MATERIAL", "Raw Material"),
        ("FINISHED_GOOD", "Finished Good"),
    ]

    invoice = models.ForeignKey(
        PurchaseInvoice,
        on_delete=models.CASCADE,
        related_name="lines",
    )
    item_type = models.CharField(
        max_length=20,
        choices=ITEM_TYPE_CHOICES,
        default="FINISHED_GOOD",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="purchase_invoice_lines",
        null=True,
        blank=True,
    )
    raw_material = models.ForeignKey(
        RawMaterial,
        on_delete=models.PROTECT,
        related_name="purchase_invoice_lines",
        null=True,
        blank=True,
    )
    uom = models.ForeignKey(Unit, on_delete=models.PROTECT, null=True, blank=True)
    quantity = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    rate = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    amount = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    discount = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    total_amount = models.DecimalField(max_digits=14, decimal_places=4, default=0)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        item_name = self.raw_material.name if self.raw_material_id else self.product.name
        return f"{self.invoice.invoice_number} - {item_name}"


class PurchaseReturn(BaseModel):
    return_number = models.CharField(max_length=50)
    date = models.DateField()
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name="purchase_returns",
    )
    purchase_invoice = models.ForeignKey(
        PurchaseInvoice,
        on_delete=models.PROTECT,
        related_name="returns",
    )
    remarks = models.TextField(blank=True, default="")
    gross_amount = models.DecimalField(max_digits=14, decimal_places=4, default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "return_number"],
                condition=models.Q(deleted_at__isnull=True),
                name="unique_active_purchase_return_number_per_tenant",
            )
        ]
        ordering = ["-date", "-created_at"]

    def __str__(self):
        return self.return_number


class PurchaseReturnLine(BaseModel):
    purchase_return = models.ForeignKey(
        PurchaseReturn,
        on_delete=models.CASCADE,
        related_name="lines",
    )
    purchase_invoice_line = models.ForeignKey(
        PurchaseInvoiceLine,
        on_delete=models.PROTECT,
        related_name="return_lines",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="purchase_return_lines",
    )
    quantity = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    rate = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    amount = models.DecimalField(max_digits=14, decimal_places=4, default=0)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.purchase_return.return_number} - {self.product.name}"


class PurchaseBankPayment(BaseModel):
    payment_number = models.CharField(max_length=50)
    date = models.DateField()
    bank_account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="purchase_bank_payments",
    )
    amount = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    remarks = models.TextField(blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "payment_number"],
                condition=models.Q(deleted_at__isnull=True),
                name="unique_active_purchase_bank_payment_number_per_tenant",
            )
        ]
        ordering = ["-date", "-created_at"]

    def __str__(self):
        return self.payment_number

    @property
    def supplier(self):
        """Compatibility shim: supplier lives on payment lines after multi-line refactor."""
        line = (
            self.lines.filter(deleted_at__isnull=True)
            .select_related("supplier")
            .first()
        )
        return line.supplier if line else None

    @property
    def purchase_invoice(self):
        """Compatibility shim: invoice lives on payment lines after multi-line refactor."""
        line = (
            self.lines.filter(deleted_at__isnull=True)
            .select_related("purchase_invoice")
            .first()
        )
        return line.purchase_invoice if line else None


class PurchaseBankPaymentLine(BaseModel):
    class PaymentAgainst(models.TextChoices):
        INVOICE = "INVOICE", "Invoice"
        OPENING_BALANCE = "OPENING_BALANCE", "Opening Balance"

    payment = models.ForeignKey(
        PurchaseBankPayment,
        on_delete=models.CASCADE,
        related_name="lines",
    )
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name="purchase_bank_payment_lines",
    )
    payment_against = models.CharField(
        max_length=30,
        choices=PaymentAgainst.choices,
        default=PaymentAgainst.INVOICE,
    )
    purchase_invoice = models.ForeignKey(
        PurchaseInvoice,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="bank_payment_lines",
    )
    party_opening_balance = models.ForeignKey(
        PartyOpeningBalance,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="purchase_bank_payment_lines",
    )
    amount = models.DecimalField(max_digits=14, decimal_places=4, default=0)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.payment.payment_number} - {self.purchase_invoice.invoice_number}"


class PurchaseRequest(BaseModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        CANCELLED = "CANCELLED", "Cancelled"

    request_number = models.CharField(max_length=50)
    date = models.DateField()
    needed_by = models.DateField(null=True, blank=True)
    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="purchase_requests",
    )
    purpose = models.TextField()
    project = models.ForeignKey(
        "projects.Project",
        on_delete=models.SET_NULL,
        related_name="purchase_requests",
        null=True,
        blank=True,
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="purchase_requests",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="decided_purchase_requests",
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    decision_comment = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-date", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "request_number"],
                condition=models.Q(deleted_at__isnull=True),
                name="unique_active_purchase_request_number_per_tenant",
            )
        ]

    def __str__(self):
        return self.request_number


class PurchaseRequestLine(BaseModel):
    ITEM_TYPE_CHOICES = PurchaseInvoiceLine.ITEM_TYPE_CHOICES

    purchase_request = models.ForeignKey(
        PurchaseRequest,
        on_delete=models.CASCADE,
        related_name="lines",
    )
    item_type = models.CharField(
        max_length=20,
        choices=ITEM_TYPE_CHOICES,
        default="RAW_MATERIAL",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="purchase_request_lines",
        null=True,
        blank=True,
    )
    raw_material = models.ForeignKey(
        RawMaterial,
        on_delete=models.PROTECT,
        related_name="purchase_request_lines",
        null=True,
        blank=True,
    )
    quantity = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    remarks = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        item_name = self.raw_material.name if self.raw_material_id else self.product.name
        return f"{self.purchase_request.request_number} - {item_name}"


class RequestForQuotation(BaseModel):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        CLOSED = "CLOSED", "Closed"
        CANCELLED = "CANCELLED", "Cancelled"

    rfq_number = models.CharField(max_length=50)
    date = models.DateField()
    purchase_request = models.ForeignKey(
        PurchaseRequest,
        on_delete=models.PROTECT,
        related_name="rfqs",
    )
    remarks = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_rfqs",
    )

    class Meta:
        ordering = ["-date", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "rfq_number"],
                condition=models.Q(deleted_at__isnull=True),
                name="unique_active_rfq_number_per_tenant",
            )
        ]

    def __str__(self):
        return self.rfq_number


class RfqQuote(BaseModel):
    rfq = models.ForeignKey(
        RequestForQuotation,
        on_delete=models.CASCADE,
        related_name="quotes",
    )
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name="rfq_quotes",
    )
    remarks = models.TextField(blank=True, default="")
    is_selected = models.BooleanField(default=False)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["rfq", "supplier"],
                condition=models.Q(deleted_at__isnull=True),
                name="unique_active_rfq_quote_per_supplier",
            )
        ]

    def __str__(self):
        return f"{self.rfq.rfq_number} - {self.supplier.business_name}"


class RfqQuoteLine(BaseModel):
    quote = models.ForeignKey(
        RfqQuote,
        on_delete=models.CASCADE,
        related_name="lines",
    )
    request_line = models.ForeignKey(
        PurchaseRequestLine,
        on_delete=models.PROTECT,
        related_name="rfq_quote_lines",
    )
    rate = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    amount = models.DecimalField(max_digits=14, decimal_places=4, default=0)

    class Meta:
        ordering = ["created_at"]


class PurchaseOrder(BaseModel):
    class Status(models.TextChoices):
        ISSUED = "ISSUED", "Issued"
        PARTIAL = "PARTIAL", "Partial"
        RECEIVED = "RECEIVED", "Received"
        CANCELLED = "CANCELLED", "Cancelled"

    order_number = models.CharField(max_length=50)
    date = models.DateField()
    purchase_request = models.ForeignKey(
        PurchaseRequest,
        on_delete=models.PROTECT,
        related_name="purchase_orders",
    )
    rfq = models.ForeignKey(
        RequestForQuotation,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="purchase_orders",
    )
    quote = models.ForeignKey(
        RfqQuote,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="purchase_orders",
    )
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name="purchase_orders",
    )
    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="purchase_orders",
    )
    remarks = models.TextField(blank=True, default="")
    gross_amount = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ISSUED,
    )
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="issued_purchase_orders",
    )

    class Meta:
        ordering = ["-date", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "order_number"],
                condition=models.Q(deleted_at__isnull=True),
                name="unique_active_purchase_order_number_per_tenant",
            )
        ]

    def __str__(self):
        return self.order_number


class PurchaseOrderLine(BaseModel):
    ITEM_TYPE_CHOICES = PurchaseInvoiceLine.ITEM_TYPE_CHOICES

    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name="lines",
    )
    request_line = models.ForeignKey(
        PurchaseRequestLine,
        on_delete=models.PROTECT,
        related_name="purchase_order_lines",
        null=True,
        blank=True,
    )
    item_type = models.CharField(
        max_length=20,
        choices=ITEM_TYPE_CHOICES,
        default="RAW_MATERIAL",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="purchase_order_lines",
        null=True,
        blank=True,
    )
    raw_material = models.ForeignKey(
        RawMaterial,
        on_delete=models.PROTECT,
        related_name="purchase_order_lines",
        null=True,
        blank=True,
    )
    quantity = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    rate = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    amount = models.DecimalField(max_digits=14, decimal_places=4, default=0)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        item_name = self.raw_material.name if self.raw_material_id else self.product.name
        return f"{self.purchase_order.order_number} - {item_name}"


class GoodsReceipt(BaseModel):
    receipt_number = models.CharField(max_length=50)
    date = models.DateField()
    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.PROTECT,
        related_name="goods_receipts",
    )
    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="goods_receipts",
    )
    remarks = models.TextField(blank=True, default="")
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="goods_receipts",
    )

    class Meta:
        ordering = ["-date", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "receipt_number"],
                condition=models.Q(deleted_at__isnull=True),
                name="unique_active_goods_receipt_number_per_tenant",
            )
        ]

    def __str__(self):
        return self.receipt_number


class GoodsReceiptLine(BaseModel):
    ITEM_TYPE_CHOICES = PurchaseInvoiceLine.ITEM_TYPE_CHOICES

    goods_receipt = models.ForeignKey(
        GoodsReceipt,
        on_delete=models.CASCADE,
        related_name="lines",
    )
    purchase_order_line = models.ForeignKey(
        PurchaseOrderLine,
        on_delete=models.PROTECT,
        related_name="goods_receipt_lines",
    )
    item_type = models.CharField(
        max_length=20,
        choices=ITEM_TYPE_CHOICES,
        default="RAW_MATERIAL",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="goods_receipt_lines",
        null=True,
        blank=True,
    )
    raw_material = models.ForeignKey(
        RawMaterial,
        on_delete=models.PROTECT,
        related_name="goods_receipt_lines",
        null=True,
        blank=True,
    )
    received_quantity = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    accepted_quantity = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    rejected_quantity = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    rate = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    amount = models.DecimalField(max_digits=14, decimal_places=4, default=0)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        item_name = self.raw_material.name if self.raw_material_id else self.product.name
        return f"{self.goods_receipt.receipt_number} - {item_name}"

