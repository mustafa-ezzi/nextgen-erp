from django.urls import path
from rest_framework.routers import DefaultRouter
from .inventory_ops_views import (
    LowStockView,
    MaterialIssueViewSet,
    StockAdjustmentViewSet,
    StockHistoryView,
    StockOnHandView,
    StockTransferViewSet,
)
from .views import (
    BrandViewSet,
    CategoryViewSet,
    CustomerViewSet,
    OpeningStockViewSet,
    PartyOpeningBalanceViewSet,
    ProductionViewSet,
    ProductViewSet,
    RateListGroupViewSet,
    RateListViewSet,
    RawMaterialViewSet,
    SalesmanViewSet,
    SizeViewSet,
    SupplierViewSet,
    UnitViewSet,
    WarehouseViewSet,
)

router = DefaultRouter()
router.register(r'brands', BrandViewSet)
router.register(r'categories', CategoryViewSet)
router.register(r'sizes', SizeViewSet)
router.register(r'units', UnitViewSet)
router.register(r'rate-list-groups', RateListGroupViewSet, basename='rate-list-groups')
router.register(r'rate-lists', RateListViewSet, basename='rate-lists')
router.register(r'raw-materials', RawMaterialViewSet, basename='raw-materials')
router.register(r'products', ProductViewSet, basename='product')
router.register(r'customers', CustomerViewSet, basename='customer')
router.register(r'suppliers', SupplierViewSet, basename='supplier')
router.register(r'party-opening-balances', PartyOpeningBalanceViewSet, basename='party-opening-balance')
router.register(r'salesmen', SalesmanViewSet, basename='salesman')
router.register(r'warehouses', WarehouseViewSet, basename='warehouse')
router.register(r'opening-stock', OpeningStockViewSet, basename='opening-stock')
router.register(r'production', ProductionViewSet, basename='production')
router.register(r'stock-transfers', StockTransferViewSet, basename='stock-transfer')
router.register(r'material-issues', MaterialIssueViewSet, basename='material-issue')
router.register(r'stock-adjustments', StockAdjustmentViewSet, basename='stock-adjustment')

urlpatterns = [
    path("low-stock/", LowStockView.as_view(), name="low-stock"),
    path("stock-on-hand/", StockOnHandView.as_view(), name="stock-on-hand"),
    path("stock-history/", StockHistoryView.as_view(), name="stock-history"),
    *router.urls,
]
