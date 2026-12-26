from django.urls import include, path
from rest_framework.routers import DefaultRouter

from sales.crm_views import SalesEnquiryViewSet, SalesQuotationViewSet
from sales.views import (
    SalesBankReceiptViewSet,
    SalesInvoiceViewSet,
    SalesOrderViewSet,
    SalesReturnViewSet,
    SalesmanCommissionPaymentViewSet,
)


router = DefaultRouter()
router.register(r"sales-invoices", SalesInvoiceViewSet, basename="sales-invoice")
router.register(r"sales-orders", SalesOrderViewSet, basename="sales-order")
router.register(r"enquiries", SalesEnquiryViewSet, basename="sales-enquiry")
router.register(r"quotations", SalesQuotationViewSet, basename="sales-quotation")
router.register(r"sales-returns", SalesReturnViewSet, basename="sales-return")
router.register(r"sales-bank-receipts", SalesBankReceiptViewSet, basename="sales-bank-receipt")
router.register(
    r"salesman-commission-payments",
    SalesmanCommissionPaymentViewSet,
    basename="salesman-commission-payment",
)

urlpatterns = [
    path("", include(router.urls)),
]
