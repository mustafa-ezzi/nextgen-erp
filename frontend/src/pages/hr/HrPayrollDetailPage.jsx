import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import hrService from "../../api/services/hrService";
import { formatMoney } from "../../utils/format";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { parseApiError } from "../../utils/apiErrors";

const HrPayrollDetailPage = () => {
  const { id } = useParams();
  const toast = useToast();
  const { companyRole } = useAuth();
  const canPost =
    companyRole === "SUPER_ADMIN" || companyRole === "GENERAL_MANAGER";
  const [payroll, setPayroll] = useState(null);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      setPayroll(await hrService.getPayroll(id));
    } catch {
      toast.error("Failed to load payroll");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  if (loading) return <p className="text-sm text-slate-500">Loading payroll…</p>;
  if (!payroll) return <p className="text-sm text-rose-600">Payroll not found.</p>;

  return (
    <section className="space-y-6">
      <Card>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <h2 className="text-2xl font-extrabold text-slate-900">{payroll.payroll_number}</h2>
            <p className="text-sm text-slate-500">
              Period {payroll.period_year}-{String(payroll.period_month).padStart(2, "0")} ·{" "}
              {payroll.status}
            </p>
            <p className="mt-2 text-lg font-semibold tabular-nums text-slate-900">
              Net {formatMoney(payroll.total_net)}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link to="/hr/payroll">
              <Button variant="secondary" type="button">
                Back
              </Button>
            </Link>
            {payroll.status === "DRAFT" ? (
              <Button
                type="button"
                variant="secondary"
                onClick={async () => {
                  await hrService.rebuildPayroll(id);
                  toast.success("Payroll rebuilt");
                  load();
                }}
              >
                Rebuild lines
              </Button>
            ) : null}
            {canPost && payroll.status === "DRAFT" ? (
              <Button
                type="button"
                onClick={async () => {
                  try {
                    await hrService.postPayroll(id);
                    toast.success("Payroll posted to ledger");
                    load();
                  } catch (postError) {
                    toast.error(parseApiError(postError).message || "Post failed");
                  }
                }}
              >
                Post payroll
              </Button>
            ) : null}
            {canPost && payroll.status === "POSTED" ? (
              <Button
                type="button"
                variant="secondary"
                onClick={async () => {
                  await hrService.unpostPayroll(id);
                  toast.success("Payroll unposted");
                  load();
                }}
              >
                Unpost
              </Button>
            ) : null}
          </div>
        </div>
      </Card>

      <Card className="overflow-hidden p-0">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left">
            <tr>
              {["Employee", "Paid days", "Basic", "Allowance", "Deduction", "Net", "Slip"].map(
                (h) => (
                  <th key={h} className="px-4 py-3 font-bold text-slate-700">
                    {h}
                  </th>
                ),
              )}
            </tr>
          </thead>
          <tbody>
            {(payroll.lines || []).map((line) => (
              <tr key={line.id} className="border-t border-slate-100">
                <td className="px-4 py-3">{line.employee_name}</td>
                <td className="px-4 py-3 tabular-nums">{line.paid_days}</td>
                <td className="px-4 py-3 tabular-nums">{formatMoney(line.basic_salary)}</td>
                <td className="px-4 py-3 tabular-nums">{formatMoney(line.allowances)}</td>
                <td className="px-4 py-3 tabular-nums">{formatMoney(line.deductions)}</td>
                <td className="px-4 py-3 tabular-nums font-semibold">
                  {formatMoney(line.net_pay)}
                </td>
                <td className="px-4 py-3">
                  <Link to={`/hr/payroll/${id}/slip/${line.id}`}>
                    <Button variant="secondary" type="button">
                      Print
                    </Button>
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </section>
  );
};

export default HrPayrollDetailPage;