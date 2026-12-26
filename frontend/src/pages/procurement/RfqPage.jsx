import { useEffect, useState } from "react";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import FormInput from "../../components/ui/FormInput";
import StateView from "../../components/StateView";
import procurementService from "../../api/services/procurementService";
import supplierService from "../../api/services/supplierService";
import { useToast } from "../../context/ToastContext";
import { useAuth } from "../../context/AuthContext";
import { parseApiError } from "../../utils/apiErrors";

const selectClassName =
  "w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800";

const RfqPage = () => {
  const toast = useToast();
  const { createTenantIds } = useAuth();
  const viewScope = Array.isArray(createTenantIds) ? createTenantIds.join("|") : "";
  const [rfqs, setRfqs] = useState([]);
  const [approvedRequests, setApprovedRequests] = useState([]);
  const [suppliers, setSuppliers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [selectedRequestId, setSelectedRequestId] = useState("");
  const [activeRfq, setActiveRfq] = useState(null);
  const [supplierId, setSupplierId] = useState("");
  const [rates, setRates] = useState({});

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const [rfqResponse, requestResponse, supplierRows] = await Promise.all([
        procurementService.listRfqs({ page: 1, limit: 50 }),
        procurementService.listRequests({ page: 1, limit: 50, status: "APPROVED" }),
        supplierService.options(),
      ]);
      setRfqs(rfqResponse.data || []);
      setApprovedRequests(requestResponse.data || []);
      setSuppliers(supplierRows || []);
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load RFQs");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [viewScope]);

  const createRfq = async () => {
    if (!selectedRequestId) return;
    try {
      const response = await procurementService.createRfq({
        purchase_request_id: selectedRequestId,
        date: new Date().toISOString().slice(0, 10),
      });
      toast.success(response.message);
      setSelectedRequestId("");
      await load();
      await openRfq(response.data.id);
    } catch (createError) {
      toast.error(parseApiError(createError).message || "Failed to create RFQ");
    }
  };

  const openRfq = async (id) => {
    try {
      const rfq = await procurementService.getRfq(id);
      setActiveRfq(rfq);
      const request = approvedRequests.find((row) => row.id === rfq.purchase_request) 
        || (await procurementService.getRequest(rfq.purchase_request));
      const nextRates = {};
      (request.lines || []).forEach((line) => {
        nextRates[line.id] = "";
      });
      setRates(nextRates);
      setActiveRfq({ ...rfq, requestLines: request.lines || [] });
    } catch (openError) {
      toast.error(parseApiError(openError).message || "Failed to open RFQ");
    }
  };

  const saveQuote = async () => {
    if (!activeRfq || !supplierId) return;
    try {
      const response = await procurementService.addQuote(activeRfq.id, {
        supplier_id: supplierId,
        lines: (activeRfq.requestLines || []).map((line) => ({
          request_line_id: line.id,
          rate: rates[line.id] || "0",
        })),
      });
      toast.success(response.message);
      setSupplierId("");
      await load();
      await openRfq(activeRfq.id);
    } catch (quoteError) {
      toast.error(parseApiError(quoteError).message || "Failed to save quote");
    }
  };

  return (
    <div className="space-y-6">
      <Card className="space-y-4">
        <div>
          <h2 className="text-xl font-bold">Request for quotation</h2>
          <p className="mt-1 text-sm text-slate-500">
            Create an RFQ from an approved purchase request and collect supplier rates.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <select
            className={selectClassName}
            value={selectedRequestId}
            onChange={(event) => setSelectedRequestId(event.target.value)}
          >
            <option value="">Approved request</option>
            {approvedRequests.map((request) => (
              <option key={request.id} value={request.id}>
                {request.request_number} · {request.purpose}
              </option>
            ))}
          </select>
          <Button type="button" disabled={!selectedRequestId} onClick={createRfq}>
            Create RFQ
          </Button>
        </div>
        <StateView loading={loading} error={error} isEmpty={!loading && !error && rfqs.length === 0} emptyMessage="No RFQs yet.">
          <div className="space-y-2">
            {rfqs.map((rfq) => (
              <button
                key={rfq.id}
                type="button"
                className="flex w-full items-center justify-between rounded-2xl border border-slate-200 px-4 py-3 text-left dark:border-slate-700"
                onClick={() => openRfq(rfq.id)}
              >
                <span className="font-semibold">
                  {rfq.rfq_number} · {rfq.request_number}
                </span>
                <span className="text-sm text-slate-500">{rfq.status}</span>
              </button>
            ))}
          </div>
        </StateView>
      </Card>
      {activeRfq ? (
        <Card className="space-y-4">
          <h3 className="font-semibold">
            {activeRfq.rfq_number} quotes
          </h3>
          {(activeRfq.quotes || []).map((quote) => (
            <div key={quote.id} className="rounded-2xl border border-slate-200 p-3 text-sm dark:border-slate-700">
              <p className="font-semibold">
                {quote.supplier?.business_name} · {quote.total_amount}
                {quote.is_selected ? " · selected" : ""}
              </p>
            </div>
          ))}
          {activeRfq.status === "OPEN" ? (
            <div className="space-y-3">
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
              {(activeRfq.requestLines || []).map((line) => (
                <FormInput
                  key={line.id}
                  label={`${line.item_name} · qty ${line.quantity}`}
                  type="number"
                  min="0"
                  step="0.0001"
                  value={rates[line.id] || ""}
                  onChange={(event) =>
                    setRates((current) => ({ ...current, [line.id]: event.target.value }))
                  }
                />
              ))}
              <Button type="button" disabled={!supplierId} onClick={saveQuote}>
                Save quote
              </Button>
            </div>
          ) : null}
        </Card>
      ) : null}
    </div>
  );
};

export default RfqPage;
