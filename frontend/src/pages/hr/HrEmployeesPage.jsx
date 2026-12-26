import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import StateView from "../../components/StateView";
import hrService from "../../api/services/hrService";
import { formatMoney } from "../../utils/format";
import { usePersistedListState } from "../../hooks/usePersistedListState";
import { parseApiError } from "../../utils/apiErrors";

const HrEmployeesPage = () => {
  const { search, page, limit, setSearch, setPage } = usePersistedListState("hr-employees");
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [total, setTotal] = useState(0);

  const load = async (nextPage = page, nextSearch = search) => {
    setLoading(true);
    setError("");
    try {
      const response = await hrService.listEmployees({
        page: nextPage,
        limit,
        search: nextSearch,
      });
      setRecords(response.data || []);
      setTotal(response.total || 0);
      setPage(response.page || nextPage);
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load employees");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(1, search);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <section className="space-y-6">
      <Card className="bg-[linear-gradient(135deg,rgba(255,255,255,0.92),rgba(224,242,254,0.96))]">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <h2 className="text-2xl font-extrabold tracking-tight text-slate-900">Employees</h2>
            <p className="mt-1 text-sm text-slate-500">
              HR profiles linked to login users, salary, and bank details.
            </p>
          </div>
          <div className="flex w-full flex-col gap-2 sm:flex-row lg:w-auto">
            <input
              className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm outline-none focus:border-blue-400 focus:ring-4 focus:ring-blue-100 sm:w-72"
              placeholder="Search employees"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  load(1, search);
                }
              }}
            />
            <Button variant="secondary" type="button" onClick={() => load(1, search)}>
              Search
            </Button>
            <Link to="/hr/employees/create">
              <Button type="button">Add employee</Button>
            </Link>
          </div>
        </div>
      </Card>

      <StateView
        loading={loading}
        error={error}
        isEmpty={!loading && !error && records.length === 0}
        emptyMessage="No employees yet."
      >
        <Card className="overflow-hidden p-0">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[900px] text-sm">
              <thead className="bg-slate-50 text-left">
                <tr>
                  {["Code", "Name", "Department", "Login", "Base salary", "Status", ""].map(
                    (label) => (
                      <th key={label || "actions"} className="px-4 py-3 font-bold text-slate-700">
                        {label}
                      </th>
                    ),
                  )}
                </tr>
              </thead>
              <tbody>
                {records.map((row) => (
                  <tr key={row.id} className="border-t border-slate-100">
                    <td className="px-4 py-3 font-medium">{row.employee_number}</td>
                    <td className="px-4 py-3">{row.full_name}</td>
                    <td className="px-4 py-3 text-slate-600">{row.department || "—"}</td>
                    <td className="px-4 py-3 text-slate-600">{row.user?.email || "—"}</td>
                    <td className="px-4 py-3 tabular-nums">{formatMoney(row.monthly_base_salary)}</td>
                    <td className="px-4 py-3">{row.status}</td>
                    <td className="px-4 py-3 text-right">
                      <Link to={`/hr/employees/${row.id}/edit`}>
                        <Button variant="secondary" type="button">
                          Edit
                        </Button>
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="border-t border-slate-100 px-4 py-3 text-sm text-slate-500">
            {total} employees
          </div>
        </Card>
      </StateView>
    </section>
  );
};

export default HrEmployeesPage;