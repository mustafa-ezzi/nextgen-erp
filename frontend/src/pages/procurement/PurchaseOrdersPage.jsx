import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import FormInput from "../../components/ui/FormInput";
import StateView from "../../components/StateView";
import procurementService from "../../api/services/procurementService";
import supplierService from "../../api/services/supplierService";
import dimensionService from "../../api/services/dimensionService";
import PurchaseOrderPrintModal from "../../components/procurement/PurchaseOrderPrintModal";
import { dimensionToCompanyConfig } from "../../utils/dimensionCompany";
import { formatDecimal } from "../../utils/format";
import { useToast } from "../../context/ToastContext";
import { useAuth } from "../../context/AuthContext";
import { parseApiError } from "../../utils/apiErrors";

const selectClassName =
  "w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800";

const PurchaseOrdersPage = () => {
  const toast = useToast();
  const { createTenantIds } = useAuth();
  const viewScope = Array.isArray(createTenantIds) ? createTenantIds.join("|") : "";
  const [orders, setOrders] = useState([]);
  const [approvedRequests, setApprovedRequests] = useState([]);
  const [rfqs, setRfqs] = useState([]);
  const [suppliers, setSuppliers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [requestId, setRequestId] = useState("");
  const [supplierId, setSupplierId] = useState("");
  const [quoteId, setQuoteId] = useState("");
  const [rates, setRates] = useState({});
  const [printModal, setPrintModal] = useState(null);
  const [printLoadingId, setPrintLoadingId] = useState("");
  const selectedRequest = approvedRequests.find((row) => row.id === requestId);
  const openApprovedRequests = approvedRequests.filter(
    (request) => !orders.some((order) => order.purchase_request === request.id),
  );

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const [orderResponse, requestResponse, rfqResponse, supplierRows] = await Promise.all([
        procurementService.listOrders({ page: 1, limit: 50 }),
        procurementService.listRequests({ page: 1, limit: 50, status: "APPROVED" }),
        procurementService.listRfqs({ page: 1, limit: 50 }),
        supplierService.options(),
      ]);
      setOrders(orderResponse.data || []);
      setApprovedRequests(requestResponse.data || []);
      setRfqs(rfqResponse.data || []);
      setSuppliers(supplierRows || []);
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load purchase orders");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [viewScope]);

  useEffect(() => {
    const nextRates = {};
    (selectedRequest?.lines || []).forEach((line) => {
      nextRates[line.id] = "";
    });
    setRates(nextRates);
    setQuoteId("");
  }, [requestId]);

  const quotesForRequest = rfqs
    .filter((rfq) => rfq.purchase_request === requestId)
    .flatMap((rfq) =>
      (rfq.quotes || []).map((quote) => ({
        ...quote,
        rfqNumber: rfq.rfq_number,
      })),
    );

  const handlePrint = async (order) => {
    setPrintLoadingId(order.id);
    try {
      const [fullOrder, dimensions] = await Promise.all([
        procurementService.getOrder(order.id),
        dimensionService.list(),
      ]);
      const dimension =
        dimensions.find((item) => item.code === fullOrder.tenant_id) || dimensions[0];
      setPrintModal({
        order: fullOrder,
        company: dimensionToCompanyConfig(dimension),
      });
    } catch (printError) {
      toast.error(parseApiError(printError).message || "Failed to open print preview");
    } finally {
      setPrintLoadingId("");
    }
  };

  const issueOrder = async () => {
    try {
      const payload = {
        purchase_request_id: requestId,
        date: new Date().toISOString().slice(0, 10),
      };
      if (quoteId) {
        payload.quote_id = quoteId;
      } else {
        payload.supplier_id = supplierId;
        payload.line_rates = Object.entries(rates).map(([request_line_id, rate]) => ({
          request_line_id,
          rate,
        }));
      }
      const response = await procurementService.createOrder(payload);
      toast.success(response.message);
      setRequestId("");
      await load();
    } catch (createError) {
      toast.error(parseApiError(createError).message || "Failed to issue purchase order");
    }
  };

  return (
    <div className="space-y-6">
      <Card className="space-y-4">
        <div>
          <h2 className="text-xl font-bold">Purchase orders</h2>
          <p className="mt-1 text-sm text-slate-500">
            Issue a PO from an approved request, with or without a selected RFQ quote.
          </p>
        </div>
        <div className="grid gap-3 md:grid-cols-2">
          <select
            className={selectClassName}
            value={requestId}
            onChange={(event) => setRequestId(event.target.value)}
          >
            <option value="">Approved request</option>
            {openApprovedRequests.map((request) => (
              <option key={request.id} value={request.id}>
                {request.request_number} · {request.purpose}
              </option>
            ))}
          </select>
          <select
            className={selectClassName}
            value={quoteId}
            onChange={(event) => setQuoteId(event.target.value)}
          >
            <option value="">Direct supplier rates</option>
            {quotesForRequest.map((quote) => (
              <option key={quote.id} value={quote.id}>
                {quote.rfqNumber} · {quote.supplier?.business_name} · {quote.total_amount}
              </option>
            ))}
          </select>
          {!quoteId ? (
            <select
              className={selectClassName}
              value={supplierId}
              onChange={(event) => setSupplierId(event.target.value)}
            >
              <option value="">Supplier</option>
              {suppliers.map((supplier) => (
                <option key={supplier.id} value={supplier.id}>
                  {supplier.business_name || supplier.name}
                </option>
              ))}
            </select>
          ) : null}
        </div>
        {!quoteId && selectedRequest
          ? (selectedRequest.lines || []).map((line) => (
              <FormInput
                key={line.id}
                label={`${line.item_name} · qty ${line.quantity} rate`}
                type="number"
                min="0"
                step="0.0001"
                value={rates[line.id] || ""}
                onChange={(event) =>
                  setRates((current) => ({ ...current, [line.id]: event.target.value }))
                }
              />
            ))
          : null}
        <Button type="button" disabled={!requestId || (!quoteId && !supplierId)} onClick={issueOrder}>
          Issue purchase order
        </Button>
      </Card>
      <Card>
        <StateView
          loading={loading}
          error={error}
          isEmpty={!loading && !error && orders.length === 0}
          emptyMessage="No purchase orders yet."
        >
          <div className="overflow-x-auto rounded-[24px] border border-slate-200 dark:border-slate-700">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-[0.2em] text-slate-500">
                <tr>
                  <th className="px-4 py-3">PO</th>
                  <th className="px-4 py-3">Request</th>
                  <th className="px-4 py-3">Supplier</th>
                  <th className="px-4 py-3">Amount</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Print</th>
                  <th className="px-4 py-3">Receive</th>
                </tr>
              </thead>
              <tbody>
                {orders.map((order) => (
                  <tr key={order.id} className="border-t border-slate-100">
                    <td className="px-4 py-3 font-semibold">{order.order_number}</td>
                    <td className="px-4 py-3">{order.request_number}</td>
                    <td className="px-4 py-3">{order.supplier?.business_name}</td>
                    <td className="px-4 py-3">{formatDecimal(order.gross_amount)}</td>
                    <td className="px-4 py-3">{order.status}</td>
                    <td className="px-4 py-3">
                      <Button
                        type="button"
                        size="sm"
                        variant="secondary"
                        disabled={printLoadingId === order.id}
                        onClick={() => handlePrint(order)}
                      >
                        Print
                      </Button>
                    </td>
                    <td className="px-4 py-3">
                      {order.status !== "RECEIVED" && order.status !== "CANCELLED" ? (
                        <Link className="font-semibold underline" to={`/procurement/receipts?order=${order.id}`}>
                          Receive goods
                        </Link>
                      ) : (
                        "—"
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </StateView>
      </Card>
      {printModal ? (
        <PurchaseOrderPrintModal
          order={printModal.order}
          company={printModal.company}
          onClose={() => setPrintModal(null)}
        />
      ) : null}
    </div>
  );
};

export default PurchaseOrdersPage;
