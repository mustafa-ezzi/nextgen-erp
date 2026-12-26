import { useEffect, useState } from "react";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import FormInput from "../../components/ui/FormInput";
import ConfirmModal from "../../components/ui/ConfirmModal";
import StateView from "../../components/StateView";
import inventoryOpsService from "../../api/services/inventoryOpsService";
import warehouseService from "../../api/services/warehouseService";
import productService from "../../api/services/productService";
import rawMaterialService from "../../api/services/rawMaterialService";
import { useToast } from "../../context/ToastContext";
import { useAuth } from "../../context/AuthContext";
import { parseApiError } from "../../utils/apiErrors";

const selectClassName =
  "w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800 outline-none dark:border-slate-700 dark:bg-slate-800/90 dark:text-slate-100";

const STATUS_TONE = {
  PENDING: "bg-amber-50 text-amber-800 border-amber-200",
  APPROVED: "bg-emerald-50 text-emerald-800 border-emerald-200",
  REJECTED: "bg-rose-50 text-rose-800 border-rose-200",
  CANCELLED: "bg-slate-100 text-slate-700 border-slate-200",
};

const emptyLine = () => ({
  itemType: "FINISHED_GOOD",
  itemId: "",
  direction: "DECREASE",
  quantity: "1",
});

const StockAdjustmentsPage = () => {
  const toast = useToast();
  const { companyRole } = useAuth();
  const canApprove =
    companyRole === "SUPER_ADMIN" || companyRole === "GENERAL_MANAGER";
  const [records, setRecords] = useState([]);
  const [warehouses, setWarehouses] = useState([]);
  const [products, setProducts] = useState([]);
  const [materials, setMaterials] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [busyId, setBusyId] = useState("");
  const [cancelId, setCancelId] = useState("");
  const [form, setForm] = useState({
    date: new Date().toISOString().slice(0, 10),
    warehouseId: "",
    reason: "",
    lines: [emptyLine()],
  });

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const response = await inventoryOpsService.listAdjustments({
        page: 1,
        limit: 50,
      });
      setRecords(response.data || []);
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load adjustments");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    Promise.all([
      warehouseService.options(),
      productService.options(),
      rawMaterialService.options(),
    ])
      .then(([warehouseRows, productRows, materialRows]) => {
        setWarehouses(warehouseRows || []);
        setProducts(productRows || []);
        setMaterials(materialRows || []);
      })
      .catch(() => toast.error("Failed to load stores or items"));
  }, [toast]);

  const updateLine = (index, patch) => {
    setForm((current) => ({
      ...current,
      lines: current.lines.map((line, lineIndex) =>
        lineIndex === index ? { ...line, ...patch } : line,
      ),
    }));
  };

  const submit = async (event) => {
    event.preventDefault();
    setSubmitting(true);
    try {
      const response = await inventoryOpsService.createAdjustment({
        date: form.date,
        warehouse_id: form.warehouseId,
        reason: form.reason,
        lines: form.lines.map((line) => ({
          item_type: line.itemType,
          product_id: line.itemType === "FINISHED_GOOD" ? line.itemId : null,
          raw_material_id: line.itemType === "RAW_MATERIAL" ? line.itemId : null,
          direction: line.direction,
          quantity: line.quantity,
        })),
      });
      toast.success(response.message);
      setForm((current) => ({ ...current, reason: "", lines: [emptyLine()] }));
      await load();
    } catch (submitError) {
      toast.error(parseApiError(submitError).message || "Failed to submit adjustment");
    } finally {
      setSubmitting(false);
    }
  };

  const approve = async (id) => {
    setBusyId(id);
    try {
      const response = await inventoryOpsService.approveAdjustment(id);
      toast.success(response.message);
      await load();
    } catch (approveError) {
      toast.error(parseApiError(approveError).message || "Approval failed");
    } finally {
      setBusyId("");
    }
  };

  const reject = async (id) => {
    setBusyId(id);
    try {
      const response = await inventoryOpsService.rejectAdjustment(id, "Rejected");
      toast.success(response.message);
      await load();
    } catch (rejectError) {
      toast.error(parseApiError(rejectError).message || "Rejection failed");
    } finally {
      setBusyId("");
    }
  };

  const confirmCancel = async () => {
    try {
      const response = await inventoryOpsService.cancelAdjustment(cancelId);
      toast.success(response.message);
      setCancelId("");
      await load();
    } catch (cancelError) {
      toast.error(parseApiError(cancelError).message || "Cancel failed");
    }
  };

  return (
    <div className="space-y-6">
      <Card className="space-y-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">
            Stock adjustments
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            {canApprove
              ? "Approve or reject pending adjustments. You cannot approve your own adjustment."
              : "Submit a stock correction for Super Admin or General Manager approval."}
          </p>
        </div>
        <form className="space-y-4" onSubmit={submit}>
          <div className="grid gap-4 md:grid-cols-2">
            <FormInput
              label="Date"
              type="date"
              required
              value={form.date}
              onChange={(event) =>
                setForm((current) => ({ ...current, date: event.target.value }))
              }
            />
            <label className="space-y-1 text-sm">
              <span className="font-medium">Store</span>
              <select
                className={selectClassName}
                required
                value={form.warehouseId}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    warehouseId: event.target.value,
                  }))
                }
              >
                <option value="">Select store</option>
                {warehouses.map((warehouse) => (
                  <option key={warehouse.id} value={warehouse.id}>
                    {warehouse.name}
                  </option>
                ))}
              </select>
            </label>
            <FormInput
              label="Reason"
              required
              value={form.reason}
              onChange={(event) =>
                setForm((current) => ({ ...current, reason: event.target.value }))
              }
            />
          </div>
          {form.lines.map((line, index) => (
            <div
              key={index}
              className="grid gap-3 rounded-2xl border border-slate-200 p-3 md:grid-cols-5"
            >
              <select
                className={selectClassName}
                value={line.itemType}
                onChange={(event) =>
                  updateLine(index, { itemType: event.target.value, itemId: "" })
                }
              >
                <option value="FINISHED_GOOD">Finished good</option>
                <option value="RAW_MATERIAL">Raw material</option>
              </select>
              <select
                className={selectClassName}
                required
                value={line.itemId}
                onChange={(event) => updateLine(index, { itemId: event.target.value })}
              >
                <option value="">Select item</option>
                {(line.itemType === "FINISHED_GOOD" ? products : materials).map(
                  (item) => (
                    <option key={item.id} value={item.id}>
                      {item.name}
                    </option>
                  ),
                )}
              </select>
              <select
                className={selectClassName}
                value={line.direction}
                onChange={(event) =>
                  updateLine(index, { direction: event.target.value })
                }
              >
                <option value="INCREASE">Increase</option>
                <option value="DECREASE">Decrease</option>
              </select>
              <FormInput
                label="Quantity"
                type="number"
                min="0.0001"
                step="0.0001"
                required
                value={line.quantity}
                onChange={(event) =>
                  updateLine(index, { quantity: event.target.value })
                }
              />
              <Button
                type="button"
                variant="secondary"
                className="md:mt-6"
                onClick={() =>
                  setForm((current) => ({
                    ...current,
                    lines:
                      current.lines.length === 1
                        ? current.lines
                        : current.lines.filter((_, lineIndex) => lineIndex !== index),
                  }))
                }
              >
                Remove
              </Button>
            </div>
          ))}
          <div className="flex gap-2">
            <Button
              type="button"
              variant="secondary"
              onClick={() =>
                setForm((current) => ({
                  ...current,
                  lines: [...current.lines, emptyLine()],
                }))
              }
            >
              Add line
            </Button>
            <Button type="submit" disabled={submitting}>
              Submit adjustment
            </Button>
          </div>
        </form>
      </Card>

      <Card>
        <StateView
          loading={loading}
          error={error}
          isEmpty={!loading && !error && records.length === 0}
          emptyMessage="No stock adjustments yet."
        >
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="text-left text-xs font-bold uppercase tracking-[0.2em] text-slate-500">
                <tr>
                  <th className="px-3 py-2">Adjustment</th>
                  <th className="px-3 py-2">Date</th>
                  <th className="px-3 py-2">Store</th>
                  <th className="px-3 py-2">Reason</th>
                  <th className="px-3 py-2">Status</th>
                  <th className="px-3 py-2">Actions</th>
                </tr>
              </thead>
              <tbody>
                {records.map((record) => (
                  <tr key={record.id} className="border-t border-slate-100">
                    <td className="px-3 py-3 font-semibold">
                      {record.adjustment_number}
                    </td>
                    <td className="px-3 py-3">{record.date}</td>
                    <td className="px-3 py-3">{record.warehouse_name}</td>
                    <td className="px-3 py-3">{record.reason}</td>
                    <td className="px-3 py-3">
                      <span
                        className={`inline-flex rounded-full border px-2 py-0.5 text-xs font-semibold ${
                          STATUS_TONE[record.status] || STATUS_TONE.CANCELLED
                        }`}
                      >
                        {record.status}
                      </span>
                    </td>
                    <td className="px-3 py-3">
                      {record.status === "PENDING" ? (
                        <div className="flex flex-wrap gap-2">
                          {record.can_decide ? (
                            <>
                              <Button
                                disabled={busyId === record.id}
                                onClick={() => approve(record.id)}
                              >
                                Approve
                              </Button>
                              <Button
                                variant="danger"
                                disabled={busyId === record.id}
                                onClick={() => reject(record.id)}
                              >
                                Reject
                              </Button>
                            </>
                          ) : (
                            <Button
                              variant="secondary"
                              onClick={() => setCancelId(record.id)}
                            >
                              Cancel
                            </Button>
                          )}
                        </div>
                      ) : (
                        record.decision_comment || "—"
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </StateView>
      </Card>
      <ConfirmModal
        open={Boolean(cancelId)}
        title="Cancel stock adjustment"
        description="This pending adjustment will be cancelled and will not change stock."
        onConfirm={confirmCancel}
        onCancel={() => setCancelId("")}
      />
    </div>
  );
};

export default StockAdjustmentsPage;
