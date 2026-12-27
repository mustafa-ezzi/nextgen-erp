import { useEffect, useState } from "react";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import StateView from "../../components/StateView";
import ReportPrintWrapper from "../../components/print/ReportPrintWrapper";
import nextgenReportService from "../../api/services/nextgenReportService";
import { formatDecimal } from "../../utils/format";
import { parseApiError } from "../../utils/apiErrors";
import { useAuth } from "../../context/AuthContext";

const ConsolidatedPackReportPage = () => {
  const { isSuperAdmin, companyRole } = useAuth();
  const canView = isSuperAdmin || companyRole === "GENERAL_MANAGER";
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      setData(await nextgenReportService.consolidatedPack({ tenant_scope: "all" }));
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load consolidated pack");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (canView) load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [canView]);

  if (!canView) {
    return (
      <Card>
        <p className="text-sm text-slate-600">
          The Super Admin consolidated pack is available to Super Admin and General Manager only.
        </p>
      </Card>
    );
  }

  return (
    <section className="space-y-5">
      <Card className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">Super Admin consolidated pack</h1>
          <p className="mt-1 text-sm text-slate-500">
            Cross-division snapshot: operations, finance, and project profitability.
          </p>
        </div>
        <Button type="button" variant="secondary" onClick={load}>
          Refresh
        </Button>
      </Card>
      <ReportPrintWrapper
        title="NextGen consolidated pack"
        subtitle={`Generated ${data?.generated_at || ""}`}
        documentTitle="NextGen consolidated pack"
      >
        <StateView loading={loading} error={error} isEmpty={!loading && !error && !data}>
          {data ? (
            <div className="space-y-6">
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                {[
                  ["Sales (all divisions)", data.totals?.sales_total],
                  ["Purchases", data.totals?.purchase_total],
                  ["Active projects", data.totals?.projects_active],
                  ["Pending approvals", data.totals?.pending_approvals],
                ].map(([label, value]) => (
                  <div key={label} className="rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3">
                    <p className="text-xs font-bold uppercase text-slate-400">{label}</p>
                    <p className="mt-1 text-xl font-extrabold text-slate-900">
                      {typeof value === "number" ? value : formatDecimal(value)}
                    </p>
                  </div>
                ))}
              </div>
              <p className="text-xs text-slate-500">{data.hierarchy_note}</p>
              {(data.divisions || []).map((division) => (
                <Card key={division.tenant_id} className="space-y-2">
                  <h2 className="text-lg font-bold text-slate-900">{division.tenant_id}</h2>
                  <p className="text-sm text-slate-600">
                    Sales {formatDecimal(division.financial_snapshot?.sales_total)} · Purchases{" "}
                    {formatDecimal(division.financial_snapshot?.purchase_total)} · Low stock{" "}
                    {division.operations?.inventory_alerts?.low_stock_count}
                  </p>
                  <p className="text-sm text-slate-600">
                    Projects active: {division.operations?.projects?.active} · Pending approvals:{" "}
                    {division.operations?.pending_approvals?.total}
                  </p>
                </Card>
              ))}
            </div>
          ) : null}
        </StateView>
      </ReportPrintWrapper>
    </section>
  );
};

export default ConsolidatedPackReportPage;