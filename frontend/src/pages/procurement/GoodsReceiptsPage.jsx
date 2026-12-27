import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import FormInput from "../../components/ui/FormInput";
import StateView from "../../components/StateView";
import procurementService from "../../api/services/procurementService";
import dimensionService from "../../api/services/dimensionService";
import GoodsReceiptPrintModal from "../../components/procurement/GoodsReceiptPrintModal";
import { dimensionToCompanyConfig } from "../../utils/dimensionCompany";
import { formatDecimal } from "../../utils/format";
import { useToast } from "../../context/ToastContext";
import { useAuth } from "../../context/AuthContext";
import { parseApiError } from "../../utils/apiErrors";

const selectClassName =
  "w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800";

const GoodsReceiptsPage = () => {
  const toast = useToast();
  const { createTenantIds } = useAuth();
  const viewScope = Array.isArray(createTenantIds) ? createTenantIds.join("|") : "";
  const [searchParams] = useSearchParams();
  const [receipts, setReceipts] = useState([]);
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [orderId, setOrderId] = useState(searchParams.get("order") || "");
  const [lines, setLines] = useState([]);
  const [printModal, setPrintModal] = useState(null);
  const [printLoadingId, setPrintLoadingId] = useState("");
  const selectedOrder = useMemo(
    () => orders.find((order) => order.id === orderId),
    [orders, orderId],
  );

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const [receiptResponse, orderResponse] = await Promise.all([
        procurementService.listReceipts({ page: 1, limit: 50 }),
        procurementService.listOrders({ page: 1, limit: 50 }),
      ]);
      setReceipts(receiptResponse.data || []);
      setOrders(
        (orderResponse.data || []).filter(
          (order) => order.status === "ISSUED" || order.status === "PARTIAL",
        ),
      );
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load goods receipts");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [viewScope]);

  useEffect(() => {
    if (!selectedOrder) {
      setLines([]);
      return;
    }
    setLines(
      (selectedOrder.lines || []).map((line) => ({
        purchase_order_line_id: line.id,
        item_name: line.item_name,
        remaining: line.remaining_quantity,
        received_quantity: line.remaining_quantity,
        accepted_quantity: line.remaining_quantity,
        rejected_quantity: "0",
      })),
    );
  }, [selectedOrder]);

  const updateLine = (index, patch) => {
    setLines((current) =>
      current.map((line, lineIndex) => (lineIndex === index ? { ...line, ...patch } : line)),
    );
  };

  const handlePrint = async (receipt) => {
    setPrintLoadingId(receipt.id);
    try {
      const [fullReceipt, dimensions] = await Promise.all([
        procurementService.getReceipt(receipt.id),
        dimensionService.list(),
      ]);
      const dimension =
        dimensions.find((item) => item.code === fullReceipt.tenant_id) || dimensions[0];
      setPrintModal({
        receipt: fullReceipt,
        company: dimensionToCompanyConfig(dimension),
      });
    } catch (printError) {
      toast.error(parseApiError(printError).message || "Failed to open print preview");
    } finally {
      setPrintLoadingId("");
    }
  };

  const postReceipt = async () => {
    try {
      const response = await procurementService.createReceipt({
        purchase_order_id: orderId,
        date: new Date().toISOString().slice(0, 10),
        lines: lines.map((line) => ({
          purchase_order_line_id: line.purchase_order_line_id,
          received_quantity: line.received_quantity,
          accepted_quantity: line.accepted_quantity,
          rejected_quantity: line.rejected_quantity,
        })),
      });
      toast.success(response.message);
      setOrderId("");
      await load();
    } catch (createError) {
      toast.error(parseApiError(createError).message || "Failed to post goods receipt");
    }
  };

  return (
    <div className="space-y-6">
      <Card className="space-y-4">
        <div>
          <h2 className="text-xl font-bold">Goods receipts</h2>
          <p className="mt-1 text-sm text-slate-500">
            Only accepted quantity increases stock. Rejected quantity stays out of inventory.
            The supplier bill is created from accepted quantity.
          </p>
        </div>
        <select
          className={selectClassName}
          value={orderId}
          onChange={(event) => setOrderId(event.target.value)}
        >
          <option value="">Open purchase order</option>
          {orders.map((order) => (
            <option key={order.id} value={order.id}>
              {order.order_number} · {order.supplier?.business_name}
            </option>
          ))}
        </select>
        {lines.map((line, index) => (
          <div key={line.purchase_order_line_id} className="grid gap-3 rounded-2xl border border-slate-200 p-3 md:grid-cols-4">
            <div>
              <p className="font-semibold">{line.item_name}</p>
              <p className="text-xs text-slate-500">Remaining {formatDecimal(line.remaining)}</p>
            </div>
            <FormInput
              label="Received"
              type="number"
              min="0"
              step="0.0001"
              value={line.received_quantity}
              onChange={(event) => updateLine(index, { received_quantity: event.target.value })}
            />
            <FormInput
              label="Accepted"
              type="number"
              min="0"
              step="0.0001"
              value={line.accepted_quantity}
              onChange={(event) => updateLine(index, { accepted_quantity: event.target.value })}
            />
            <FormInput
              label="Rejected"
              type="number"
              min="0"
              step="0.0001"
              value={line.rejected_quantity}
              onChange={(event) => updateLine(index, { rejected_quantity: event.target.value })}
            />
          </div>
        ))}
        <Button type="button" disabled={!orderId || lines.length === 0} onClick={postReceipt}>
          Post goods receipt
        </Button>
      </Card>
      <Card>
        <StateView
          loading={loading}
          error={error}
          isEmpty={!loading && !error && receipts.length === 0}
          emptyMessage="No goods receipts yet."
        >
          <div className="overflow-x-auto rounded-[24px] border border-slate-200 dark:border-slate-700">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-[0.2em] text-slate-500">
                <tr>
                  <th className="px-4 py-3">GRN</th>
                  <th className="px-4 py-3">PO</th>
                  <th className="px-4 py-3">Supplier</th>
                  <th className="px-4 py-3">Bill</th>
                  <th className="px-4 py-3">Print</th>
                </tr>
              </thead>
              <tbody>
                {receipts.map((receipt) => (
                  <tr key={receipt.id} className="border-t border-slate-100">
                    <td className="px-4 py-3 font-semibold">{receipt.receipt_number}</td>
                    <td className="px-4 py-3">{receipt.order_number}</td>
                    <td className="px-4 py-3">{receipt.supplier_name}</td>
                    <td className="px-4 py-3">
                      {receipt.invoice_id ? (
                        <Link className="underline" to={`/purchase-invoices/${receipt.invoice_id}/edit`}>
                          {receipt.invoice_number}
                        </Link>
                      ) : (
                        "—"
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <Button
                        type="button"
                        size="sm"
                        variant="secondary"
                        disabled={printLoadingId === receipt.id}
                        onClick={() => handlePrint(receipt)}
                      >
                        Print
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </StateView>
      </Card>
      {printModal ? (
        <GoodsReceiptPrintModal
          receipt={printModal.receipt}
          company={printModal.company}
          onClose={() => setPrintModal(null)}
        />
      ) : null}
    </div>
  );
};

export default GoodsReceiptsPage;
