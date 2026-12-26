import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import StateView from "../../components/StateView";
import inventoryOpsService from "../../api/services/inventoryOpsService";
import { parseApiError } from "../../utils/apiErrors";

const LowStockPage = () => {
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const rows = await inventoryOpsService.listLowStock();
      setRecords(rows || []);
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load low-stock items");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  return (
    <Card className="space-y-4">
      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div>
          <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">
            Low-stock alerts
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Items at or below their reorder level across all stores.
          </p>
        </div>
        <Button variant="secondary" onClick={load}>
          Refresh
        </Button>
      </div>
      <StateView
        loading={loading}
        error={error}
        isEmpty={!loading && !error && records.length === 0}
        emptyMessage="No items are below reorder level."
      >
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead className="text-left text-xs font-bold uppercase tracking-[0.2em] text-slate-500">
              <tr>
                <th className="px-3 py-2">Item</th>
                <th className="px-3 py-2">Type</th>
                <th className="px-3 py-2">On hand</th>
                <th className="px-3 py-2">Reorder level</th>
                <th className="px-3 py-2">History</th>
              </tr>
            </thead>
            <tbody>
              {records.map((record) => (
                <tr key={`${record.item_type}-${record.id}`} className="border-t border-slate-100">
                  <td className="px-3 py-3 font-semibold">{record.name}</td>
                  <td className="px-3 py-3">{record.item_type_label}</td>
                  <td className="px-3 py-3">
                    {record.quantity} {record.unit}
                  </td>
                  <td className="px-3 py-3">{record.reorder_level}</td>
                  <td className="px-3 py-3">
                    <Link
                      className="font-semibold text-blue-700 underline-offset-2 hover:underline"
                      to={`/inventory/history?item_type=${
                        record.item_type === "RAW_MATERIAL"
                          ? "raw_materials"
                          : "finished_goods"
                      }&item_id=${record.id}`}
                    >
                      View history
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </StateView>
    </Card>
  );
};

export default LowStockPage;
