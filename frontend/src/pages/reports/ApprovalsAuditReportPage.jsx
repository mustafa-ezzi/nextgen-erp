import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import StateView from "../../components/StateView";
import ReportPrintWrapper from "../../components/print/ReportPrintWrapper";
import nextgenReportService from "../../api/services/nextgenReportService";
import { parseApiError } from "../../utils/apiErrors";

const ApprovalsAuditReportPage = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      setData(await nextgenReportService.approvalsAudit());
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load report");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const pending = data?.pending_approvals || {};
  const audit = data?.audit_log || [];

  return (
    <section className="space-y-5">
      <Card className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">Approvals &amp; audit</h1>
          <p className="mt-1 text-sm text-slate-500">
            Pending approval queues and recent activity from the audit log.
          </p>
        </div>
        <Button type="button" variant="secondary" onClick={load}>
          Refresh
        </Button>
      </Card>
      <ReportPrintWrapper title="Approvals and audit" documentTitle="Approvals audit">
        <StateView loading={loading} error={error} isEmpty={!loading && !error && !data}>
          {data ? (
            <div className="space-y-6">
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {[
                  ["Payments", pending.payment_requests, "/payments/approvals"],
                  ["Purchase requests", pending.purchase_requests, "/procurement/requests"],
                  ["Quotations", pending.quotations, "/sales/quotations"],
                  ["Stock adjustments", pending.stock_adjustments, "/inventory/adjustments"],
                  ["Leave", pending.leave_requests, "/hr/leave"],
                ].map(([label, count, link]) => (
                  <Link
                    key={label}
                    to={link}
                    className="rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 hover:border-blue-300"
                  >
                    <p className="text-xs font-bold uppercase text-slate-400">{label}</p>
                    <p className="mt-1 text-2xl font-extrabold text-slate-900">{count || 0}</p>
                    <p className="text-xs text-blue-700">Open queue →</p>
                  </Link>
                ))}
              </div>
              <div>
                <h2 className="mb-2 font-bold text-slate-900">Recent audit entries</h2>
                <div className="overflow-x-auto rounded-2xl border border-slate-200">
                  <table className="min-w-full text-sm">
                    <thead className="bg-slate-50 text-left text-xs font-bold uppercase text-slate-500">
                      <tr>
                        <th className="px-3 py-2">When</th>
                        <th className="px-3 py-2">User</th>
                        <th className="px-3 py-2">Action</th>
                        <th className="px-3 py-2">Summary</th>
                      </tr>
                    </thead>
                    <tbody>
                      {audit.map((row) => (
                        <tr key={row.id} className="border-t border-slate-100">
                          <td className="px-3 py-2 whitespace-nowrap text-xs text-slate-500">
                            {row.created_at?.slice(0, 16) || "—"}
                          </td>
                          <td className="px-3 py-2">{row.actor_username || "—"}</td>
                          <td className="px-3 py-2">
                            {row.action} · {row.entity_type}
                          </td>
                          <td className="px-3 py-2">{row.summary}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <Link className="mt-2 inline-block text-sm font-semibold text-blue-700" to="/settings/activity-log">
                  Full activity log →
                </Link>
              </div>
            </div>
          ) : null}
        </StateView>
      </ReportPrintWrapper>
    </section>
  );
};

export default ApprovalsAuditReportPage;