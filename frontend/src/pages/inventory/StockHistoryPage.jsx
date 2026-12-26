import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import StateView from "../../components/StateView";
import inventoryOpsService from "../../api/services/inventoryOpsService";
import warehouseService from "../../api/services/warehouseService";
import productService from "../../api/services/productService";
import rawMaterialService from "../../api/services/rawMaterialService";
import { parseApiError } from "../../utils/apiErrors";

const selectClassName =
  "w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800 outline-none dark:border-slate-700 dark:bg-slate-800/90 dark:text-slate-100";

const StockHistoryPage = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [warehouses, setWarehouses] = useState([]);
  const [products, setProducts] = useState([]);
  const [materials, setMaterials] = useState([]);
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [form, setForm] = useState({
    itemType: searchParams.get("item_type") || "finished_goods",
    itemId: searchParams.get("item_id") || "",
    warehouseId: searchParams.get("warehouse_id") || "",
  });

  useEffect(() => {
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
      .catch(() => setError("Failed to load items or stores"));
  }, []);

  const loadHistory = async (nextForm = form) => {
    if (!nextForm.itemId) {
      setError("Select an item to view stock history.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const payload = await inventoryOpsService.getStockHistory({
        itemType: nextForm.itemType,
        itemId: nextForm.itemId,
        warehouseId: nextForm.warehouseId,
      });
      setReport(payload);
      const params = new URLSearchParams();
      params.set("item_type", nextForm.itemType);
      params.set("item_id", nextForm.itemId);
      if (nextForm.warehouseId) params.set("warehouse_id", nextForm.warehouseId);
      setSearchParams(params);
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load stock history");
      setReport(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (form.itemId) {
      loadHistory(form);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const items = form.itemType === "raw_materials" ? materials : products;
  const rows = report?.rows || [];

  return (
    <div className="space-y-6">
      <Card className="space-y-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">
            Stock history
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Full movement history for purchases, receipts, transfers, issues, and
            adjustments.
          </p>
        </div>
        <div className="grid gap-4 md:grid-cols-4">
          <label className="space-y-1 text-sm">
            <span className="font-medium">Item type</span>
            <select
              className={selectClassName}
              value={form.itemType}
              onChange={(event) =>
                setForm((current) => ({
                  ...current,
                  itemType: event.target.value,
                  itemId: "",
                }))
              }
            >
              <option value="finished_goods">Finished goods</option>
              <option value="raw_materials">Raw materials</option>
            </select>
          </label>
          <label className="space-y-1 text-sm">
            <span className="font-medium">Item</span>
            <select
              className={selectClassName}
              value={form.itemId}
              onChange={(event) =>
                setForm((current) => ({ ...current, itemId: event.target.value }))
              }
            >
              <option value="">Select item</option>
              {items.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name}
                </option>
              ))}
            </select>
          </label>
          <label className="space-y-1 text-sm">
            <span className="font-medium">Store</span>
            <select
              className={selectClassName}
              value={form.warehouseId}
              onChange={(event) =>
                setForm((current) => ({
                  ...current,
                  warehouseId: event.target.value,
                }))
              }
            >
              <option value="">All stores</option>
              {warehouses.map((warehouse) => (
                <option key={warehouse.id} value={warehouse.id}>
                  {warehouse.name}
                </option>
              ))}
            </select>
          </label>
          <Button className="md:mt-6" onClick={() => loadHistory()}>
            Show history
          </Button>
        </div>
      </Card>
      <Card>
        <StateView
          loading={loading}
          error={error}
          isEmpty={!loading && !error && (!report || rows.length === 0)}
          emptyMessage="No stock movements for this item yet."
        >
          <div className="mb-4 text-sm text-slate-600">
            {report?.item?.name} · On hand {report?.item?.current_quantity}
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="text-left text-xs font-bold uppercase tracking-[0.2em] text-slate-500">
                <tr>
                  <th className="px-3 py-2">Date</th>
                  <th className="px-3 py-2">Document</th>
                  <th className="px-3 py-2">Type</th>
                  <th className="px-3 py-2">Store</th>
                  <th className="px-3 py-2">In</th>
                  <th className="px-3 py-2">Out</th>
                  <th className="px-3 py-2">Balance</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row, index) => (
                  <tr key={`${row.source_id}-${index}`} className="border-t border-slate-100">
                    <td className="px-3 py-3">{row.date}</td>
                    <td className="px-3 py-3 font-semibold">{row.voucher_number}</td>
                    <td className="px-3 py-3">{row.document_type}</td>
                    <td className="px-3 py-3">{row.warehouse_name || "—"}</td>
                    <td className="px-3 py-3">{row.qty_in}</td>
                    <td className="px-3 py-3">{row.qty_out}</td>
                    <td className="px-3 py-3">{row.running_quantity}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </StateView>
      </Card>
    </div>
  );
};

export default StockHistoryPage;
