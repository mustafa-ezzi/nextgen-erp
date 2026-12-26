import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import StateView from "../../components/StateView";
import hrService from "../../api/services/hrService";
import accountService from "../../api/services/accountService";
import { flattenAccountTree, formatAccountLabel } from "../../utils/accounts";
import { formatMoney } from "../../utils/format";
import { useToast } from "../../context/ToastContext";
import { parseApiError } from "../../utils/apiErrors";

const selectClass =
  "w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm outline-none focus:border-blue-400 focus:ring-4 focus:ring-blue-100";

const HrPayrollPage = () => {
  const toast = useToast();
  const now = new Date();
  const [records, setRecords] = useState([]);
  const [accounts, setAccounts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [form, setForm] = useState({
    period_year: now.getFullYear(),
    period_month: now.getMonth() + 1,
    payment_date: now.toISOString().slice(0, 10),
    salary_expense_account_id: "",
    payment_bank_account_id: "",
    remarks: "",
  });

  const expenseOptions = useMemo(
    () =>
      flattenAccountTree(accounts).filter(
        (a) => a.account_group === "EXPENSE" && a.is_postable,
      ),
    [accounts],
  );
  const bankOptions = useMemo(
    () =>
      flattenAccountTree(accounts).filter(
        (a) => ["BANK", "CASH"].includes(a.account_type) && a.is_postable,
      ),
    [accounts],
  );

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const response = await hrService.listPayrolls({ page: 1, limit: 50 });
      setRecords(response.data || []);
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load payrolls");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    accountService.list().then(setAccounts).catch(() => {});
    load();
  }, []);

  const createPayroll = async (event) => {
    event.preventDefault();
    try {
      const row = await hrService.createPayroll({
        ...form,
        period_year: Number(form.period_year),
        period_month: Number(form.period_month),
      });
      toast.success(`Payroll ${row.payroll_number} created`);
      await load();
    } catch (createError) {
      toast.error(parseApiError(createError).message || "Create failed");
    }
  };

  return (
    <section className="space-y-6">
      <Card>
        <h2 className="text-2xl font-extrabold text-slate-900">Payroll runs</h2>
        <p className="mt-1 text-sm text-slate-500">
          Build monthly payroll from attendance, then post to the ledger.
        </p>
        <form className="mt-4 grid gap-3 md:grid-cols-3" onSubmit={createPayroll}>
          <input
            type="number"
            className={selectClass}
            placeholder="Year"
            value={form.period_year}
            onChange={(e) => setForm((c) => ({ ...c, period_year: e.target.value }))}
          />
          <input
            type="number"
            min="1"
            max="12"
            className={selectClass}
            placeholder="Month"
            value={form.period_month}
            onChange={(e) => setForm((c) => ({ ...c, period_month: e.target.value }))}
          />
          <input
            type="date"
            className={selectClass}
            value={form.payment_date}
            onChange={(e) => setForm((c) => ({ ...c, payment_date: e.target.value }))}
          />
          <select
            className={selectClass}
            required
            value={form.salary_expense_account_id}
            onChange={(e) =>
              setForm((c) => ({ ...c, salary_expense_account_id: e.target.value }))
            }
          >
            <option value="">Salary expense account</option>
            {expenseOptions.map((account) => (
              <option key={account.id} value={account.id}>
                {formatAccountLabel(account)}
              </option>
            ))}
          </select>
          <select
            className={selectClass}
            required
            value={form.payment_bank_account_id}
            onChange={(e) =>
              setForm((c) => ({ ...c, payment_bank_account_id: e.target.value }))
            }
          >
            <option value="">Payment bank</option>
            {bankOptions.map((account) => (
              <option key={account.id} value={account.id}>
                {formatAccountLabel(account)}
              </option>
            ))}
          </select>
          <input
            className={selectClass}
            placeholder="Remarks"
            value={form.remarks}
            onChange={(e) => setForm((c) => ({ ...c, remarks: e.target.value }))}
          />
          <Button type="submit">Create payroll run</Button>
        </form>
      </Card>

      <StateView loading={loading} error={error} isEmpty={!records.length} emptyMessage="No payroll runs yet.">
        <Card className="overflow-hidden p-0">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left">
              <tr>
                {["Number", "Period", "Net pay", "Status", ""].map((h) => (
                  <th key={h || "actions"} className="px-4 py-3 font-bold text-slate-700">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {records.map((row) => (
                <tr key={row.id} className="border-t border-slate-100">
                  <td className="px-4 py-3 font-medium">{row.payroll_number}</td>
                  <td className="px-4 py-3">
                    {row.period_year}-{String(row.period_month).padStart(2, "0")}
                  </td>
                  <td className="px-4 py-3 tabular-nums">{formatMoney(row.total_net)}</td>
                  <td className="px-4 py-3">{row.status}</td>
                  <td className="px-4 py-3 text-right">
                    <Link to={`/hr/payroll/${row.id}`}>
                      <Button variant="secondary" type="button">
                        Open
                      </Button>
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      </StateView>
    </section>
  );
};

export default HrPayrollPage;