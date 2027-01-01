import { useEffect, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
import SplashScreen from "./components/SplashScreen";
import Layout from "./components/Layout";
import { useAuth } from "./context/AuthContext";
import LoginPage from "./pages/LoginPage";
import DashboardPage from "./pages/DashboardPage";
import UnitsPage from "./pages/masters/UnitsPage";
import CategoriesPage from "./pages/administrator/categories/GetAllCategories";
import CategoryFormPage from "./pages/administrator/categories/CreateUpdateCategories";
import BrandsPage from "./pages/masters/BrandsPage";
import RateListGroupsPage from "./pages/rateList/RateListGroupsPage";
import GetAllRateList from "./pages/rateList/GetAllRateList";
import CreateUpdateRateList from "./pages/rateList/CreateUpdateRateList";
import RawMaterialPage from "./pages/administrator/rawMaterial/GetAllRawMaterial";
import RawMaterialFormPage from "./pages/administrator/rawMaterial/CreateUpdateRawMaterial";
import ProductPage from "./pages/product/ProductPage";
import ProductFormPage from "./pages/product/ProductFormPage";
import WarehousePage from "./pages/warehouse/WarehousePage";
import OpeningStockPage from "./pages/inventory/OpeningStockPage";
import ProductionPage from "./pages/administrator/production/GetAllProduction";
import ProductionFormPage from "./pages/administrator/production/CreateUpdateProduction";
import PurchaseInvoicePage from "./pages/purchase/invoice/GetAllPurchaseInvoice";
import CreateUpdatePurchaseInvoice from "./pages/purchase/invoice/CreateUpdatePurchaseInvoice";
import PurchaseReturnPage from "./pages/purchase/return/GetAllPurchaseReturn";
import CreateUpdatePurchaseReturn from "./pages/purchase/return/CreateUpdatePurchaseReturn";
import PurchaseBankPaymentPage from "./pages/purchase/bankPayment/GetAllPurchaseBankPayment";
import CreateUpdatePurchaseBankPayment from "./pages/purchase/bankPayment/CreateUpdatePurchaseBankPayment";
import SalesInvoicePage from "./pages/sales/invoice/GetAllSalesInvoice";
import CreateUpdateSalesInvoice from "./pages/sales/invoice/CreateUpdateSalesInvoice";
import SalesOrderPage from "./pages/sales/order/GetAllSalesOrder";
import CreateUpdateSalesOrder from "./pages/sales/order/CreateUpdateSalesOrder";
import SalesReturnPage from "./pages/sales/return/GetAllSalesReturn";
import CreateUpdateSalesReturn from "./pages/sales/return/CreateUpdateSalesReturn";
import SalesBankReceiptPage from "./pages/sales/bankReceipt/GetAllSalesBankReceipt";
import CreateUpdateSalesBankReceipt from "./pages/sales/bankReceipt/CreateUpdateSalesBankReceipt";
import SalesmanCommissionPaymentPage from "./pages/sales/commissionPayment/GetAllSalesmanCommissionPayment";
import CreateUpdateSalesmanCommissionPayment from "./pages/sales/commissionPayment/CreateUpdateSalesmanCommissionPayment";
import CustomersPage from "./pages/sales/customer/GetAllCustomer";
import CreateUpdateCustomer from "./pages/sales/customer/CreateUpdateCustomer";
import SuppliersPage from "./pages/purchase/supplier/GetAllSupplier";
import CreateUpdateSupplier from "./pages/purchase/supplier/CreateUpdateSupplier";
import SalesmenPage from "./pages/sales/salesman/GetAllSalesman";
import CreateUpdateSalesman from "./pages/sales/salesman/CreateUpdateSalesman";
import EnquiriesPage from "./pages/sales/crm/EnquiriesPage";
import CreateEnquiryPage from "./pages/sales/crm/CreateEnquiryPage";
import QuotationsPage from "./pages/sales/crm/QuotationsPage";
import QuotationFormPage from "./pages/sales/crm/QuotationFormPage";
import QuotationDetailPage from "./pages/sales/crm/QuotationDetailPage";
import HrEmployeesPage from "./pages/hr/HrEmployeesPage";
import HrEmployeeFormPage from "./pages/hr/HrEmployeeFormPage";
import HrAttendancePage from "./pages/hr/HrAttendancePage";
import HrLeavePage from "./pages/hr/HrLeavePage";
import HrPayrollPage from "./pages/hr/HrPayrollPage";
import HrPayrollDetailPage from "./pages/hr/HrPayrollDetailPage";
import HrSalarySlipPage from "./pages/hr/HrSalarySlipPage";
import AccountsPage from "./pages/accounts/AccountsPage";
import AccountFormPage from "./pages/accounts/AccountFormPage";
import ExpensePage from "./pages/accounts/expense/GetAllExpense";
import CreateUpdateExpense from "./pages/accounts/expense/CreateUpdateExpense";
import JournalVoucherPage from "./pages/accounts/journalVoucher/GetAllJournalVoucher";
import CreateUpdateJournalVoucher from "./pages/accounts/journalVoucher/CreateUpdateJournalVoucher";
import BankTransferPage from "./pages/accounts/bankTransfer/GetAllBankTransfer";
import CreateUpdateBankTransfer from "./pages/accounts/bankTransfer/CreateUpdateBankTransfer";
import PaymentRequestsPage from "./pages/payments/PaymentRequestsPage";
import CreatePaymentRequestPage from "./pages/payments/CreatePaymentRequestPage";
import PaymentApprovalsPage from "./pages/payments/PaymentApprovalsPage";
import PaymentVouchersPage from "./pages/payments/PaymentVouchersPage";
import PaymentVoucherDetailPage from "./pages/payments/PaymentVoucherDetailPage";
import PurchaseRequestsPage from "./pages/procurement/PurchaseRequestsPage";
import CreatePurchaseRequestPage from "./pages/procurement/CreatePurchaseRequestPage";
import RfqPage from "./pages/procurement/RfqPage";
import ProcurementOrdersPage from "./pages/procurement/PurchaseOrdersPage";
import GoodsReceiptsPage from "./pages/procurement/GoodsReceiptsPage";
import StockTransfersPage from "./pages/inventory/StockTransfersPage";
import MaterialIssuesPage from "./pages/inventory/MaterialIssuesPage";
import StockAdjustmentsPage from "./pages/inventory/StockAdjustmentsPage";
import LowStockPage from "./pages/inventory/LowStockPage";
import StockHistoryPage from "./pages/inventory/StockHistoryPage";
import ProjectsPage from "./pages/projects/ProjectsPage";
import ProjectFormPage from "./pages/projects/ProjectFormPage";
import ProjectDetailPage from "./pages/projects/ProjectDetailPage";
import ConfigurePage from "./pages/users/ConfigurePage";
import DimensionFormPage from "./pages/users/DimensionFormPage";
import CoaCompletenessReportPage from "./pages/reports/CoaCompletenessReportPage";
import BalanceSheetPage from "./pages/reports/BalanceSheetPage";
import ProfitLossPage from "./pages/reports/ProfitLossPage";
import TrialBalancePage from "./pages/reports/TrialBalancePage";
import GeneralLedgerPage from "./pages/reports/GeneralLedgerPage";
import DayBookPage from "./pages/reports/DayBookPage";
import CashFlowSummaryPage from "./pages/reports/CashFlowSummaryPage";
import IntercompanyCashReportPage from "./pages/reports/IntercompanyCashReportPage";
import AccountStatementPage from "./pages/reports/AccountStatementPage";
import ComparativeProfitLossPage from "./pages/reports/ComparativeProfitLossPage";
import ExpenseAnalysisPage from "./pages/reports/ExpenseAnalysisPage";
import AgingReportsPage from "./pages/reports/AgingReportsPage";
import SalesReportPage from "./pages/reports/SalesReportPage";
import InventoryStockReportPage from "./pages/reports/InventoryStockReportPage";
import ItemLedgerReportPage from "./pages/reports/ItemLedgerReportPage";
import SalesmanReportsPage from "./pages/reports/SalesmanReportsPage";
import LedgerReportsPage from "./pages/reports/LedgerReportsPage";
import PartyLedgerReportsPage from "./pages/reports/PartyLedgerReportsPage";
import AdminLoginPage from "./pages/admin/AdminLoginPage";
import AdminUsersPage from "./pages/admin/AdminUsersPage";
import AdminInquiriesPage from "./pages/admin/AdminInquiriesPage";
import SupportPage from "./pages/SupportPage";
import TenantStaffPage from "./pages/settings/TenantStaffPage";
import ActivityLogPage from "./pages/settings/ActivityLogPage";
import CompanyAccessPage from "./pages/settings/CompanyAccessPage";
import { childHomePath, childMayAccessPath } from "./utils/tenantAccess";
import PortalLayout from "./components/portal/PortalLayout";
import PortalLoginPage from "./pages/portal/PortalLoginPage";
import PortalHomePage from "./pages/portal/PortalHomePage";
import PortalProjectsPage from "./pages/portal/PortalProjectsPage";
import PortalProjectDetailPage from "./pages/portal/PortalProjectDetailPage";
import PortalQuotationsPage from "./pages/portal/PortalQuotationsPage";
import PortalQuotationDetailPage from "./pages/portal/PortalQuotationDetailPage";
import PortalDocumentsPage from "./pages/portal/PortalDocumentsPage";
import PortalNotificationsPage from "./pages/portal/PortalNotificationsPage";
import ClientPortalAccessPage from "./pages/settings/ClientPortalAccessPage";
import ProjectProfitabilityReportPage from "./pages/reports/ProjectProfitabilityReportPage";
import ProcurementPipelineReportPage from "./pages/reports/ProcurementPipelineReportPage";
import PayrollSummaryReportPage from "./pages/reports/PayrollSummaryReportPage";
import ApprovalsAuditReportPage from "./pages/reports/ApprovalsAuditReportPage";
import ConsolidatedPackReportPage from "./pages/reports/ConsolidatedPackReportPage";
import GoLiveChecklistPage from "./pages/settings/GoLiveChecklistPage";

const PortalProtected = ({ children }) => {
  const { token, isPortalClient } = useAuth();
  if (!token) {
    return <Navigate to="/portal/login" replace />;
  }
  if (!isPortalClient) {
    return <Navigate to="/" replace />;
  }
  return children;
};

const Protected = ({ children }) => {
  const { token, allowedDimensions, isTenantChild, uiPermissions, isPortalClient } =
    useAuth();
  const location = useLocation();

  if (!token) {
    return <Navigate to="/login" replace />;
  }

  if (isPortalClient) {
    return <Navigate to="/portal" replace />;
  }

  const needsOnboarding = !isTenantChild && !allowedDimensions?.length;
  if (
    needsOnboarding &&
    !location.pathname.startsWith("/users/configure")
  ) {
    return <Navigate to="/users/configure/create" replace />;
  }

  if (
    isTenantChild &&
    location.pathname === "/" &&
    !uiPermissions.includes("dashboard")
  ) {
    return <Navigate to={childHomePath(uiPermissions)} replace />;
  }

  if (isTenantChild && !childMayAccessPath(true, uiPermissions, location.pathname)) {
    return <Navigate to={childHomePath(uiPermissions)} replace />;
  }

  return children;
};

const AdminProtected = ({ children }) => {
  const adminToken = localStorage.getItem("adminToken");
  return adminToken ? children : <Navigate to="/admin/login" replace />;
};

const SPLASH_SESSION_KEY = "nextgen-erp-splash-v2";

const AppRoutes = () => (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/portal/login" element={<PortalLoginPage />} />
      <Route
        path="/portal"
        element={
          <PortalProtected>
            <PortalLayout />
          </PortalProtected>
        }
      >
        <Route index element={<PortalHomePage />} />
        <Route path="projects" element={<PortalProjectsPage />} />
        <Route path="projects/:id" element={<PortalProjectDetailPage />} />
        <Route path="quotations" element={<PortalQuotationsPage />} />
        <Route path="quotations/:id" element={<PortalQuotationDetailPage />} />
        <Route path="documents" element={<PortalDocumentsPage />} />
        <Route path="notifications" element={<PortalNotificationsPage />} />
      </Route>
      <Route path="/admin/login" element={<AdminLoginPage />} />
      <Route
        path="/admin/users"
        element={
          <AdminProtected>
            <AdminUsersPage />
          </AdminProtected>
        }
      />
      <Route
        path="/admin/inquiries"
        element={
          <AdminProtected>
            <AdminInquiriesPage />
          </AdminProtected>
        }
      />
      <Route
        path="/"
        element={
          <Protected>
            <Layout />
          </Protected>
        }
      >
        <Route index element={<DashboardPage />} />
        <Route path="masters/units" element={<UnitsPage />} />
        <Route path="masters/categories" element={<CategoriesPage />} />
        <Route path="masters/categories/create" element={<CategoryFormPage />} />
        <Route path="masters/categories/:id/edit" element={<CategoryFormPage />} />
        <Route path="masters/brands" element={<BrandsPage />} />
        <Route path="masters/rate-list-groups" element={<RateListGroupsPage />} />
        <Route path="rate-lists" element={<GetAllRateList />} />
        <Route path="rate-lists/create" element={<CreateUpdateRateList />} />
        <Route path="rate-lists/:id/edit" element={<CreateUpdateRateList />} />
        <Route path="raw-materials" element={<RawMaterialPage />} />
        <Route path="raw-materials/create" element={<RawMaterialFormPage />} />
        <Route path="raw-materials/:id/edit" element={<RawMaterialFormPage />} />
        <Route path="products" element={<ProductPage />} />
        <Route path="products/create" element={<ProductFormPage />} />
        <Route path="products/:id/edit" element={<ProductFormPage />} />
        <Route path="accounts" element={<AccountsPage />} />
        <Route path="accounts/create" element={<AccountFormPage />} />
        <Route path="accounts/:id/edit" element={<AccountFormPage />} />
        <Route path="users/configure" element={<ConfigurePage />} />
        <Route path="users/configure/create" element={<DimensionFormPage />} />
        <Route path="users/configure/:id/edit" element={<DimensionFormPage />} />
        <Route
          path="users/dimensions"
          element={<Navigate to="/users/configure" replace />}
        />
        <Route path="expenses" element={<ExpensePage />} />
        <Route path="expenses/create" element={<CreateUpdateExpense />} />
        <Route path="expenses/:id/edit" element={<CreateUpdateExpense />} />
        <Route path="journal-vouchers" element={<JournalVoucherPage />} />
        <Route path="journal-vouchers/create" element={<CreateUpdateJournalVoucher />} />
        <Route path="journal-vouchers/:id/edit" element={<CreateUpdateJournalVoucher />} />
        <Route path="bank-transfers" element={<BankTransferPage />} />
        <Route path="bank-transfers/create" element={<CreateUpdateBankTransfer />} />
        <Route path="bank-transfers/:id/edit" element={<CreateUpdateBankTransfer />} />
        <Route path="payments/requests" element={<PaymentRequestsPage />} />
        <Route path="payments/requests/create" element={<CreatePaymentRequestPage />} />
        <Route path="payments/approvals" element={<PaymentApprovalsPage />} />
        <Route path="payments/vouchers" element={<PaymentVouchersPage />} />
        <Route path="payments/vouchers/:id" element={<PaymentVoucherDetailPage />} />
        <Route path="procurement/requests" element={<PurchaseRequestsPage />} />
        <Route path="procurement/requests/create" element={<CreatePurchaseRequestPage />} />
        <Route path="procurement/rfqs" element={<RfqPage />} />
        <Route path="procurement/orders" element={<ProcurementOrdersPage />} />
        <Route path="procurement/receipts" element={<GoodsReceiptsPage />} />
        <Route path="inventory/transfers" element={<StockTransfersPage />} />
        <Route path="inventory/issues" element={<MaterialIssuesPage />} />
        <Route path="inventory/adjustments" element={<StockAdjustmentsPage />} />
        <Route path="inventory/low-stock" element={<LowStockPage />} />
        <Route path="inventory/history" element={<StockHistoryPage />} />
        <Route path="projects" element={<ProjectsPage />} />
        <Route path="projects/create" element={<ProjectFormPage />} />
        <Route path="projects/:id" element={<ProjectDetailPage />} />
        <Route path="projects/:id/edit" element={<ProjectFormPage />} />
        <Route path="reports/ledger" element={<LedgerReportsPage />} />
        <Route path="reports/party-ledger" element={<PartyLedgerReportsPage />} />
        <Route path="reports/balance-sheet" element={<BalanceSheetPage />} />
        <Route path="reports/profit-loss" element={<ProfitLossPage />} />
        <Route path="reports/trial-balance" element={<TrialBalancePage />} />
        <Route path="reports/general-ledger" element={<GeneralLedgerPage />} />
        <Route path="reports/day-book" element={<DayBookPage />} />
        <Route path="reports/cash-flow" element={<CashFlowSummaryPage />} />
        <Route
          path="reports/intercompany-cash"
          element={<IntercompanyCashReportPage />}
        />
        <Route path="reports/account-statement" element={<AccountStatementPage />} />
        <Route path="reports/comparative-profit-loss" element={<ComparativeProfitLossPage />} />
        <Route path="reports/expense-analysis" element={<ExpenseAnalysisPage />} />
        <Route path="reports/aging" element={<AgingReportsPage />} />
        <Route path="reports/sales" element={<SalesReportPage section="summary" />} />
        <Route
          path="reports/sales/invoices"
          element={<SalesReportPage section="invoices" />}
        />
        <Route
          path="reports/sales/by-product"
          element={<SalesReportPage section="by-product" />}
        />
        <Route
          path="reports/sales/monthly"
          element={<SalesReportPage section="monthly" />}
        />
        <Route
          path="reports/sales/by-customer"
          element={<SalesReportPage section="by-customer" />}
        />
        <Route
          path="reports/sales/by-salesman"
          element={<SalesReportPage section="by-salesman" />}
        />
        <Route
          path="reports/sales/by-warehouse"
          element={<SalesReportPage section="by-warehouse" />}
        />
        <Route
          path="reports/sales/by-dimension"
          element={<SalesReportPage section="by-dimension" />}
        />
        <Route
          path="reports/sales/returns"
          element={<SalesReportPage section="returns" />}
        />
        <Route
          path="reports/sales/receipts"
          element={<SalesReportPage section="receipts" />}
        />
        <Route path="reports/salesman" element={<SalesmanReportsPage />} />
        <Route
          path="reports/inventory/stock-quantity"
          element={<InventoryStockReportPage mode="quantity" />}
        />
        <Route
          path="reports/inventory/stock-valuation"
          element={<InventoryStockReportPage mode="valuation" />}
        />
        <Route
          path="reports/inventory/item-ledger"
          element={<ItemLedgerReportPage />}
        />
        <Route
          path="reports/project-profitability"
          element={<ProjectProfitabilityReportPage />}
        />
        <Route
          path="reports/procurement-pipeline"
          element={<ProcurementPipelineReportPage />}
        />
        <Route path="reports/payroll-summary" element={<PayrollSummaryReportPage />} />
        <Route path="reports/approvals-audit" element={<ApprovalsAuditReportPage />} />
        <Route path="reports/consolidated-pack" element={<ConsolidatedPackReportPage />} />
        <Route path="reports/coa-completeness" element={<CoaCompletenessReportPage />} />
        <Route path="warehouses" element={<WarehousePage />} />
        <Route path="opening-stock" element={<OpeningStockPage />} />
        <Route path="production" element={<ProductionPage />} />
        <Route path="production/create" element={<ProductionFormPage />} />
        <Route path="production/:id/edit" element={<ProductionFormPage />} />
        <Route path="purchase-invoices" element={<PurchaseInvoicePage />} />
        <Route path="purchase-invoices/create" element={<CreateUpdatePurchaseInvoice />} />
        <Route path="purchase-invoices/:id/edit" element={<CreateUpdatePurchaseInvoice />} />
        <Route path="purchase-returns" element={<PurchaseReturnPage />} />
        <Route path="purchase-returns/create" element={<CreateUpdatePurchaseReturn />} />
        <Route path="purchase-returns/:id/edit" element={<CreateUpdatePurchaseReturn />} />
        <Route path="purchase-bank-payments" element={<PurchaseBankPaymentPage />} />
        <Route
          path="purchase-bank-payments/create"
          element={<CreateUpdatePurchaseBankPayment />}
        />
        <Route
          path="purchase-bank-payments/:id/edit"
          element={<CreateUpdatePurchaseBankPayment />}
        />
        <Route path="sales-invoices" element={<SalesInvoicePage />} />
        <Route path="sales-invoices/create" element={<CreateUpdateSalesInvoice />} />
        <Route path="sales-invoices/:id/edit" element={<CreateUpdateSalesInvoice />} />
        <Route path="sales/enquiries" element={<EnquiriesPage />} />
        <Route path="sales/enquiries/create" element={<CreateEnquiryPage />} />
        <Route path="sales/quotations" element={<QuotationsPage />} />
        <Route path="sales/quotations/create" element={<QuotationFormPage />} />
        <Route path="sales/quotations/:id/edit" element={<QuotationFormPage />} />
        <Route path="sales/quotations/:id" element={<QuotationDetailPage />} />
        <Route path="sales-orders" element={<SalesOrderPage />} />
        <Route path="sales-orders/create" element={<CreateUpdateSalesOrder />} />
        <Route path="sales-orders/:id/edit" element={<CreateUpdateSalesOrder />} />
        <Route path="sales-returns" element={<SalesReturnPage />} />
        <Route path="sales-returns/create" element={<CreateUpdateSalesReturn />} />
        <Route path="sales-returns/:id/edit" element={<CreateUpdateSalesReturn />} />
        <Route path="sales-bank-receipts" element={<SalesBankReceiptPage />} />
        <Route path="sales-bank-receipts/create" element={<CreateUpdateSalesBankReceipt />} />
        <Route
          path="sales-bank-receipts/:id/edit"
          element={<CreateUpdateSalesBankReceipt />}
        />
        <Route path="salesman-commission-payments" element={<SalesmanCommissionPaymentPage />} />
        <Route
          path="salesman-commission-payments/create"
          element={<CreateUpdateSalesmanCommissionPayment />}
        />
        <Route
          path="salesman-commission-payments/:id/edit"
          element={<CreateUpdateSalesmanCommissionPayment />}
        />
        <Route path="hr/employees" element={<HrEmployeesPage />} />
        <Route path="hr/employees/create" element={<HrEmployeeFormPage />} />
        <Route path="hr/employees/:id/edit" element={<HrEmployeeFormPage />} />
        <Route path="hr/attendance" element={<HrAttendancePage />} />
        <Route path="hr/leave" element={<HrLeavePage />} />
        <Route path="hr/payroll" element={<HrPayrollPage />} />
        <Route path="hr/payroll/:id" element={<HrPayrollDetailPage />} />
        <Route path="hr/payroll/:id/slip/:lineId" element={<HrSalarySlipPage />} />
        <Route path="customers" element={<CustomersPage />} />
        <Route path="customers/create" element={<CreateUpdateCustomer />} />
        <Route path="customers/:id/edit" element={<CreateUpdateCustomer />} />
        <Route path="salesmen" element={<SalesmenPage />} />
        <Route path="salesmen/create" element={<CreateUpdateSalesman />} />
        <Route path="salesmen/:id/edit" element={<CreateUpdateSalesman />} />
        <Route path="suppliers" element={<SuppliersPage />} />
        <Route path="suppliers/create" element={<CreateUpdateSupplier />} />
        <Route path="suppliers/:id/edit" element={<CreateUpdateSupplier />} />
        <Route path="support" element={<SupportPage />} />
        <Route path="settings/staff" element={<TenantStaffPage />} />
        <Route path="settings/access" element={<CompanyAccessPage />} />
        <Route path="settings/activity-log" element={<ActivityLogPage />} />
        <Route path="settings/client-portal" element={<ClientPortalAccessPage />} />
        <Route path="settings/go-live" element={<GoLiveChecklistPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
);

const App = () => {
  const [splashPhase, setSplashPhase] = useState(() =>
    typeof window !== "undefined" &&
    sessionStorage.getItem(SPLASH_SESSION_KEY) === "1"
      ? "done"
      : "show",
  );

  useEffect(() => {
    if (splashPhase === "done") return undefined;
    const fadeTimer = window.setTimeout(() => setSplashPhase("fading"), 2200);
    const doneTimer = window.setTimeout(() => {
      sessionStorage.setItem(SPLASH_SESSION_KEY, "1");
      setSplashPhase("done");
    }, 3000);
    return () => {
      window.clearTimeout(fadeTimer);
      window.clearTimeout(doneTimer);
    };
  }, [splashPhase]);

  return (
    <>
      {splashPhase !== "done" ? (
        <SplashScreen fading={splashPhase === "fading"} />
      ) : null}
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </>
  );
};

export default App;
