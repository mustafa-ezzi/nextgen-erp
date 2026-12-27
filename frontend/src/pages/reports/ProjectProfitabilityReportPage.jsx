import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import StateView from "../../components/StateView";
import ReportPrintWrapper from "../../components/print/ReportPrintWrapper";
import nextgenReportService from "../../api/services/nextgenReportService";
import { formatDecimal } from "../../utils/format";
import { parseApiError } from "../../utils/apiErrors";

const ProjectProfitabilityReportPage = () => {
  const [data, setData] = useState(null);
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const response = await nextgenReportService.projectProfitability(
        status ? { status } : {},
      );
      setData(response);
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load report");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status]);

  const rows = data?.rows || [];

  return (
    <section className="space-y-5">
      <Card className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">Project profitability</h1>
          <p className="mt-1 text-sm text-slate-500">
            Budget vs actual cost vs billed amount for each project.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <select
            className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
            value={status}
            onChange={(event) => setStatus(event.target.value)}
          >
            <option value="">All statuses</option>
            <option value="ACTIVE">Active</option>
            <option value="ON_HOLD">On hold</option>
            <option value="COMPLETED">Completed</option>
          </select>
          <Button type="button" variant="secondary" onClick={load}>
            Refresh
          </Button>
        </div>
      </Card>
      <ReportPrintWrapper
        title="Project profitability"
        subtitle={data?.tenant_id || ""}
        metaRight={`${rows.length} projects`}
        documentTitle="Project profitability"
      >
        <StateView
          loading={loading}
          error={error}
          isEmpty={!loading && !error && rows.length === 0}
          emptyMessage="No projects found."
        >
          <div className="overflow-x-auto rounded-2xl border border-slate-200">
            <table className="min-w-full text-sm">
              <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-3 py-2">Project</th>
                  <th className="px-3 py-2">Customer</th>
                  <th className="px-3 py-2 text-right">Budget</th>
                  <th className="px-3 py-2 text-right">Actual</th>
                  <th className="px-3 py-2 text-right">Billed</th>
                  <th className="px-3 py-2 text-right">Profit</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => (
                  <tr key={row.id} className="border-t border-slate-100">
                    <td className="px-3 py-2">
                      <Link className="font-semibold text-blue-700" to={`/projects/${row.id}`}>
                        {row.project_number} · {row.name}
                      </Link>
                      <p className="text-xs text-slate-400">{row.status}</p>
                    </td>
                    <td className="px-3 py-2">{row.customer_name || "—"}</td>
                    <td className="px-3 py-2 text-right">{formatDecimal(row.budget_amount)}</td>
                    <td className="px-3 py-2 text-right">{formatDecimal(row.actual_cost)}</td>
                    <td className="px-3 py-2 text-right">{formatDecimal(row.billed_amount)}</td>
                    <td className="px-3 py-2 text-right font-semibold">
                      {formatDecimal(row.profit)}
                    </td>
                  </tr>
                ))}
              </tbody>
              {data?.totals ? (
                <tfoot className="border-t-2 border-slate-200 bg-slate-50 font-bold">
                  <tr>
                    <td className="px-3 py-2" colSpan={2}>
                      Totals
                    </td>
                    <td className="px-3 py-2 text-right">{formatDecimal(data.totals.budget_amount)}</td>
                    <td className="px-3 py-2 text-right">{formatDecimal(data.totals.actual_cost)}</td>
                    <td className="px-3 py-2 text-right">{formatDecimal(data.totals.billed_amount)}</td>
                    <td className="px-3 py-2 text-right">{formatDecimal(data.totals.profit)}</td>
                  </tr>
                </tfoot>
              ) : null}
            </table>
          </div>
        </StateView>
      </ReportPrintWrapper>
    </section>
  );
};

export default ProjectProfitabilityReportPage;