from rest_framework.routers import DefaultRouter

from purchase.procurement_views import (
    GoodsReceiptViewSet,
    PurchaseOrderViewSet,
    PurchaseRequestViewSet,
    RequestForQuotationViewSet,
)
from purchase.views import (
    PurchaseBankPaymentViewSet,
    PurchaseInvoiceViewSet,
    PurchaseReturnViewSet,
)


router = DefaultRouter()
router.register(r"purchase-invoices", PurchaseInvoiceViewSet, basename="purchase-invoice")
router.register(r"purchase-returns", PurchaseReturnViewSet, basename="purchase-return")
router.register(r"purchase-bank-payments", PurchaseBankPaymentViewSet, basename="purchase-bank-payment")
router.register(r"purchase-requests", PurchaseRequestViewSet, basename="purchase-request")
router.register(r"rfqs", RequestForQuotationViewSet, basename="rfq")
router.register(r"purchase-orders", PurchaseOrderViewSet, basename="purchase-order")
router.register(r"goods-receipts", GoodsReceiptViewSet, basename="goods-receipt")

urlpatterns = router.urls
