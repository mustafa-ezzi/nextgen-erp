import { useEffect, useState } from "react";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import StateView from "../../components/StateView";
import hrService from "../../api/services/hrService";
import { parseApiError } from "../../utils/apiErrors";
import { useToast } from "../../context/ToastContext";

const STATUSES = ["PRESENT", "WORK_FROM_HOME", "ABSENT", "HALF_DAY", "ON_LEAVE"];

const formatStatus = (status) =>
  String(status || "")
    .replace(/_/g, " ")
    .toLowerCase()
    .replace(/\b\w/g, (ch) => ch.toUpperCase());

const HrAttendancePage = () => {
  const toast = useToast();
  const [month, setMonth] = useState(() => {
    const now = new Date();
    return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
  });
  const [employees, setEmployees] = useState([]);
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [form, setForm] = useState({
    employee: "",
    date: "",
    status: "PRESENT",
    remarks: "",
  });

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const [employeeRows, attendanceRows] = await Promise.all([
        hrService.listEmployees({ page: 1, limit: 200 }),
        hrService.listAttendance({ page: 1, limit: 200, month }),
      ]);
      setEmployees(employeeRows.data || []);
      setRecords(attendanceRows.data || []);
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load attendance");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [month]);

  const save = async (event) => {
    event.preventDefault();
    try {
      await hrService.saveAttendance(form);
      toast.success("Attendance saved");
      setForm((c) => ({ ...c, remarks: "" }));
      await load();
    } catch (saveError) {
      toast.error(parseApiError(saveError).message || "Save failed");
    }
  };

  return (
    <section className="space-y-6">
      <Card>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h2 className="text-2xl font-extrabold text-slate-900">Attendance</h2>
            <p className="text-sm text-slate-500">Mark daily presence for payroll.</p>
          </div>
          <input
            type="month"
            className="rounded-2xl border border-slate-200 px-4 py-2 text-sm"
            value={month}
            onChange={(e) => setMonth(e.target.value)}
          />
        </div>
        <form className="mt-4 grid gap-3 md:grid-cols-5" onSubmit={save}>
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
          <input
            type="date"
            className="rounded-2xl border border-slate-200 px-3 py-2 text-sm"
            required
            value={form.date}
            onChange={(e) => setForm((c) => ({ ...c, date: e.target.value }))}
          />
          <select
            className="rounded-2xl border border-slate-200 px-3 py-2 text-sm"
            value={form.status}
            onChange={(e) => setForm((c) => ({ ...c, status: e.target.value }))}
          >
            {STATUSES.map((status) => (
              <option key={status} value={status}>
                {formatStatus(status)}
              </option>
            ))}
          </select>
          <input
            className="rounded-2xl border border-slate-200 px-3 py-2 text-sm md:col-span-2"
            placeholder="Remarks"
            value={form.remarks}
            onChange={(e) => setForm((c) => ({ ...c, remarks: e.target.value }))}
          />
          <Button type="submit">Save mark</Button>
        </form>
      </Card>

      <StateView loading={loading} error={error} isEmpty={!records.length} emptyMessage="No attendance for this month.">
        <Card className="overflow-hidden p-0">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left">
              <tr>
                {["Date", "Employee", "Status", "Remarks"].map((h) => (
                  <th key={h} className="px-4 py-3 font-bold text-slate-700">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {records.map((row) => (
                <tr key={row.id} className="border-t border-slate-100">
                  <td className="px-4 py-3">{row.date}</td>
                  <td className="px-4 py-3">{row.employee_name}</td>
                  <td className="px-4 py-3">{formatStatus(row.status)}</td>
                  <td className="px-4 py-3 text-slate-600">{row.remarks || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      </StateView>
    </section>
  );
};

export default HrAttendancePage;