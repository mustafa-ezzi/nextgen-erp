import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import StateView from "../../components/StateView";
import ReportPrintWrapper from "../../components/print/ReportPrintWrapper";
import nextgenReportService from "../../api/services/nextgenReportService";
import { formatDecimal } from "../../utils/format";
import { parseApiError } from "../../utils/apiErrors";

const PayrollSummaryReportPage = () => {
  const [data, setData] = useState(null);
  const [year, setYear] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const params = year ? { year } : {};
      setData(await nextgenReportService.payrollSummary(params));
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load report");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [year]);

  const rows = data?.rows || [];

  return (
    <section className="space-y-5">
      <Card className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">Payroll summary</h1>
          <p className="mt-1 text-sm text-slate-500">Payroll runs and net pay by period.</p>
        </div>
        <input
          className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
          placeholder="Year (optional)"
          value={year}
          onChange={(event) => setYear(event.target.value)}
        />
      </Card>
      <ReportPrintWrapper title="Payroll summary" documentTitle="Payroll summary">
        <StateView
          loading={loading}
          error={error}
          isEmpty={!loading && !error && rows.length === 0}
          emptyMessage="No payroll runs found."
        >
          <p className="mb-3 text-sm font-semibold text-slate-700">
            Total net pay: {formatDecimal(data?.net_pay_total)}
          </p>
          <div className="overflow-x-auto rounded-2xl border border-slate-200">
            <table className="min-w-full text-sm">
              <thead className="bg-slate-50 text-left text-xs font-bold uppercase text-slate-500">
                <tr>
                  <th className="px-3 py-2">Run</th>
                  <th className="px-3 py-2">Period</th>
                  <th className="px-3 py-2">Status</th>
                  <th className="px-3 py-2 text-right">Employees</th>
                  <th className="px-3 py-2 text-right">Net pay</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => (
                  <tr key={row.id} className="border-t border-slate-100">
                    <td className="px-3 py-2">
                      <Link className="font-semibold text-blue-700" to={`/hr/payroll/${row.id}`}>
                        {row.payroll_number}
                      </Link>
                    </td>
                    <td className="px-3 py-2">
                      {row.period_month}/{row.period_year}
                    </td>
                    <td className="px-3 py-2">{row.status}</td>
                    <td className="px-3 py-2 text-right">{row.employee_count}</td>
                    <td className="px-3 py-2 text-right">{formatDecimal(row.net_pay_total)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </StateView>
      </ReportPrintWrapper>
    </section>
  );
};

export default PayrollSummaryReportPage;