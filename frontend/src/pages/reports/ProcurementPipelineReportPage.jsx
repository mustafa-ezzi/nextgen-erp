import { useEffect, useState } from "react";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import StateView from "../../components/StateView";
import ReportPrintWrapper from "../../components/print/ReportPrintWrapper";
import nextgenReportService from "../../api/services/nextgenReportService";
import { formatDecimal } from "../../utils/format";
import { parseApiError } from "../../utils/apiErrors";

const StatusPills = ({ label, counts = {} }) => (
  <div className="rounded-2xl border border-slate-200 bg-white p-4">
    <p className="text-xs font-bold uppercase tracking-wide text-slate-400">{label}</p>
    <div className="mt-2 flex flex-wrap gap-2">
      {Object.entries(counts).map(([key, value]) => (
        <span
          key={key}
          className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-700"
        >
          {key}: {value}
        </span>
      ))}
      {!Object.keys(counts).length ? (
        <span className="text-sm text-slate-400">No records</span>
      ) : null}
    </div>
  </div>
);

const ProcurementPipelineReportPage = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      setData(await nextgenReportService.procurementPipeline());
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load report");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  return (
    <section className="space-y-5">
      <Card className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">Procurement pipeline</h1>
          <p className="mt-1 text-sm text-slate-500">
            Requests, RFQs, purchase orders, and open POs awaiting goods receipt.
          </p>
        </div>
        <Button type="button" variant="secondary" onClick={load}>
          Refresh
        </Button>
      </Card>
      <ReportPrintWrapper title="Procurement pipeline" documentTitle="Procurement pipeline">
        <StateView loading={loading} error={error} isEmpty={!loading && !error && !data}>
          {data ? (
            <div className="space-y-5">
              <div className="grid gap-3 md:grid-cols-3">
                <StatusPills label="Purchase requests" counts={data.purchase_requests} />
                <StatusPills label="RFQs" counts={data.rfqs} />
                <StatusPills label="Purchase orders" counts={data.purchase_orders} />
              </div>
              <p className="text-sm text-slate-600">
                Goods receipts posted: <strong>{data.goods_receipts}</strong>
              </p>
              <div className="overflow-x-auto rounded-2xl border border-slate-200">
                <table className="min-w-full text-sm">
                  <thead className="bg-slate-50 text-left text-xs font-bold uppercase text-slate-500">
                    <tr>
                      <th className="px-3 py-2">PO</th>
                      <th className="px-3 py-2">Request</th>
                      <th className="px-3 py-2">Supplier</th>
                      <th className="px-3 py-2">Status</th>
                      <th className="px-3 py-2 text-right">Amount</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(data.open_orders || []).map((row) => (
                      <tr key={row.id} className="border-t border-slate-100">
                        <td className="px-3 py-2 font-semibold">{row.order_number}</td>
                        <td className="px-3 py-2">{row.request_number}</td>
                        <td className="px-3 py-2">{row.supplier_name}</td>
                        <td className="px-3 py-2">{row.status}</td>
                        <td className="px-3 py-2 text-right">{formatDecimal(row.gross_amount)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ) : null}
        </StateView>
      </ReportPrintWrapper>
    </section>
  );
};

export default ProcurementPipelineReportPage;