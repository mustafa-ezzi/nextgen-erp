import { useEffect, useState } from "react";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import StateView from "../../components/StateView";
import hrService from "../../api/services/hrService";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { parseApiError } from "../../utils/apiErrors";

const HrLeavePage = () => {
  const toast = useToast();
  const { companyRole } = useAuth();
  const canApprove =
    companyRole === "SUPER_ADMIN" || companyRole === "GENERAL_MANAGER";
  const [records, setRecords] = useState([]);
  const [employees, setEmployees] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [form, setForm] = useState({
    employee: "",
    leave_type: "ANNUAL",
    start_date: "",
    end_date: "",
    reason: "",
  });

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const [leaveRows, employeeRows] = await Promise.all([
        hrService.listLeave({ page: 1, limit: 100 }),
        hrService.listEmployees({ page: 1, limit: 200 }),
      ]);
      setRecords(leaveRows.data || []);
      setEmployees(employeeRows.data || []);
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load leave");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const submit = async (event) => {
    event.preventDefault();
    try {
      await hrService.createLeave(form);
      toast.success("Leave request submitted");
      setForm((c) => ({ ...c, reason: "" }));
      await load();
    } catch (submitError) {
      toast.error(parseApiError(submitError).message || "Submit failed");
    }
  };

  return (
    <section className="space-y-6">
      <Card>
        <h2 className="text-2xl font-extrabold text-slate-900">Leave requests</h2>
        <form className="mt-4 grid gap-3 md:grid-cols-3" onSubmit={submit}>
          <select
            className="rounded-2xl border border-slate-200 px-3 py-2 text-sm"
            required
            value={form.employee}
            onChange={(e) => setForm((c) => ({ ...c, employee: e.target.value }))}
          >
            <option value="">Employee</option>
            {employees.map((row) => (
              <option key={row.id} value={row.id}>
                {row.full_name}
              </option>
            ))}
          </select>
          <select
            className="rounded-2xl border border-slate-200 px-3 py-2 text-sm"
            value={form.leave_type}
            onChange={(e) => setForm((c) => ({ ...c, leave_type: e.target.value }))}
          >
            <option value="ANNUAL">Annual</option>
            <option value="SICK">Sick</option>
            <option value="UNPAID">Unpaid</option>
            <option value="OTHER">Other</option>
          </select>
          <input
            type="date"
            className="rounded-2xl border border-slate-200 px-3 py-2 text-sm"
            required
            value={form.start_date}
            onChange={(e) => setForm((c) => ({ ...c, start_date: e.target.value }))}
          />
          <input
            type="date"
            className="rounded-2xl border border-slate-200 px-3 py-2 text-sm"
            required
            value={form.end_date}
            onChange={(e) => setForm((c) => ({ ...c, end_date: e.target.value }))}
          />
          <input
            className="rounded-2xl border border-slate-200 px-3 py-2 text-sm md:col-span-2"
            placeholder="Reason"
            value={form.reason}
            onChange={(e) => setForm((c) => ({ ...c, reason: e.target.value }))}
          />
          <Button type="submit">Submit leave</Button>
        </form>
      </Card>

      <StateView loading={loading} error={error} isEmpty={!records.length} emptyMessage="No leave requests.">
        <Card className="overflow-hidden p-0">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left">
              <tr>
                {["Employee", "Type", "Dates", "Status", "Actions"].map((h) => (
                  <th key={h} className="px-4 py-3 font-bold text-slate-700">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {records.map((row) => (
                <tr key={row.id} className="border-t border-slate-100">
                  <td className="px-4 py-3">{row.employee_name}</td>
                  <td className="px-4 py-3">{row.leave_type}</td>
                  <td className="px-4 py-3">
                    {row.start_date} → {row.end_date}
                  </td>
                  <td className="px-4 py-3">{row.status}</td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap gap-2">
                      {canApprove && row.status === "PENDING" ? (
                        <>
                          <Button
                            type="button"
                            variant="secondary"
                            onClick={async () => {
                              await hrService.approveLeave(row.id);
                              toast.success("Leave approved");
                              load();
                            }}
                          >
                            Approve
                          </Button>
                          <Button
                            type="button"
                            variant="secondary"
                            onClick={async () => {
                              await hrService.rejectLeave(row.id);
                              toast.success("Leave rejected");
                              load();
                            }}
                          >
                            Reject
                          </Button>
                        </>
                      ) : null}
                      {row.status === "PENDING" ? (
                        <Button
                          type="button"
                          variant="secondary"
                          onClick={async () => {
                            await hrService.cancelLeave(row.id);
                            toast.success("Leave cancelled");
                            load();
                          }}
                        >
                          Cancel
                        </Button>
                      ) : null}
                    </div>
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

export default HrLeavePage;