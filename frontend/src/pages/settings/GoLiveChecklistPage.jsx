import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import StateView from "../../components/StateView";
import goLiveService from "../../api/services/goLiveService";
import { useAuth } from "../../context/AuthContext";
import { parseApiError } from "../../utils/apiErrors";

const statusStyles = {
  pass: "border-emerald-200 bg-emerald-50 text-emerald-900",
  warn: "border-amber-200 bg-amber-50 text-amber-950",
  fail: "border-rose-200 bg-rose-50 text-rose-950",
};

const MANUAL_CHECKS = [
  {
    id: "mobile",
    title: "Mobile layout",
    detail: "Log in on a phone: dashboard, approvals, and project detail are usable.",
  },
  {
    id: "division",
    title: "Division switcher",
    detail: "Switch NextGen Engineering ↔ AL ABBAS; ledgers and stock stay separate.",
  },
  {
    id: "railway",
    title: "Railway deploy",
    detail: "Latest backend/frontend deploy green; migrations applied; env vars set.",
  },
];

const FLOW_LINKS = [
  { id: "flow_1", paths: ["/projects", "/procurement/requests", "/inventory/issues"] },
  { id: "flow_2", paths: ["/sales/enquiries", "/sales/quotations", "/portal/login"] },
  { id: "flow_3", paths: ["/payments/requests", "/payments/approvals", "/reports/day-book"] },
];

const GoLiveChecklistPage = () => {
  const { isSuperAdmin, companyRole } = useAuth();
  const canView = isSuperAdmin || companyRole === "GENERAL_MANAGER";
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [manualDone, setManualDone] = useState({});

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      setReport(await goLiveService.readiness());
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load readiness");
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
          Go-live checklist is available to Super Admin and General Manager only.
        </p>
      </Card>
    );
  }

  return (
    <section className="space-y-6">
      <Card className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">Go-live checklist</h1>
          <p className="mt-1 text-sm text-slate-500">
            Phase 10 — security, deployment, and the three core business flows.
          </p>
        </div>
        <Button type="button" variant="secondary" onClick={load}>
          Refresh
        </Button>
      </Card>

      <StateView loading={loading} error={error} isEmpty={!loading && !error && !report}>
        {report ? (
          <>
            <Card className="space-y-3">
              <p className="text-xs font-bold uppercase tracking-wide text-slate-400">
                Environment readiness
              </p>
              <p className="text-sm text-slate-600">
                {report.summary?.pass} pass · {report.summary?.warn} warn ·{" "}
                {report.summary?.fail} fail
              </p>
              <ul className="space-y-2">
                {(report.checks || []).map((row) => (
                  <li
                    key={row.id}
                    className={`rounded-xl border px-4 py-3 text-sm ${statusStyles[row.status] || statusStyles.warn}`}
                  >
                    <p className="font-semibold">{row.label}</p>
                    {row.detail ? <p className="mt-1 opacity-90">{row.detail}</p> : null}
                  </li>
                ))}
              </ul>
            </Card>

            <Card className="space-y-4">
              <p className="text-xs font-bold uppercase tracking-wide text-slate-400">
                Automated UAT (backend)
              </p>
              <p className="text-sm text-slate-600">
                Run on the server or locally with Railway database configured:
              </p>
              <pre className="overflow-x-auto rounded-xl bg-slate-900 p-4 text-sm text-slate-100">
                {report.automated_tests_command}
              </pre>
              <ul className="space-y-3">
                {(report.flows || []).map((flow) => {
                  const links = FLOW_LINKS.find((item) => item.id === flow.id)?.paths || [];
                  return (
                    <li
                      key={flow.id}
                      className="rounded-xl border border-slate-200 px-4 py-3 text-sm"
                    >
                      <p className="font-semibold text-slate-900">{flow.title}</p>
                      <p className="mt-1 text-xs text-slate-500">{flow.automated_test}</p>
                      <div className="mt-2 flex flex-wrap gap-2">
                        {links.map((path) => (
                          <Link
                            key={path}
                            to={path}
                            className="text-xs font-semibold text-blue-700 hover:underline"
                          >
                            {path}
                          </Link>
                        ))}
                      </div>
                    </li>
                  );
                })}
              </ul>
            </Card>

            <Card className="space-y-3">
              <p className="text-xs font-bold uppercase tracking-wide text-slate-400">
                Manual smoke (tick when done)
              </p>
              {MANUAL_CHECKS.map((item) => (
                <label
                  key={item.id}
                  className="flex cursor-pointer gap-3 rounded-xl border border-slate-200 px-4 py-3"
                >
                  <input
                    type="checkbox"
                    className="mt-1"
                    checked={Boolean(manualDone[item.id])}
                    onChange={(event) =>
                      setManualDone((current) => ({
                        ...current,
                        [item.id]: event.target.checked,
                      }))
                    }
                  />
                  <span>
                    <span className="font-semibold text-slate-900">{item.title}</span>
                    <p className="text-sm text-slate-500">{item.detail}</p>
                  </span>
                </label>
              ))}
            </Card>
          </>
        ) : null}
      </StateView>
    </section>
  );
};

export default GoLiveChecklistPage;