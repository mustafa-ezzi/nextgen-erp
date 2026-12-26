import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import StateView from "../../components/StateView";
import projectService from "../../api/services/projectService";
import { parseApiError } from "../../utils/apiErrors";

const ProjectsPage = () => {
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const response = await projectService.list({ page: 1, limit: 50 });
      setRecords(response.data || []);
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load projects");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="space-y-6">
      <Card className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div>
          <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">
            Projects
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Create projects, assign teams, track cost, and record site progress.
          </p>
        </div>
        <Link to="/projects/create">
          <Button>New project</Button>
        </Link>
      </Card>
      <StateView
        loading={loading}
        error={error}
        isEmpty={!loading && !error && records.length === 0}
        emptyMessage="No projects yet."
      >
        <Card className="overflow-hidden p-0">
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="text-left text-xs font-bold uppercase tracking-[0.2em] text-slate-500">
                <tr>
                  <th className="px-4 py-3">Project</th>
                  <th className="px-4 py-3">Client</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Progress</th>
                  <th className="px-4 py-3">Budget</th>
                  <th className="px-4 py-3">Actual</th>
                  <th className="px-4 py-3">Billed</th>
                </tr>
              </thead>
              <tbody>
                {records.map((record) => (
                  <tr key={record.id} className="border-t border-slate-100">
                    <td className="px-4 py-3">
                      <Link
                        className="font-semibold text-blue-700 underline-offset-2 hover:underline"
                        to={`/projects/${record.id}`}
                      >
                        {record.project_number} · {record.name}
                      </Link>
                    </td>
                    <td className="px-4 py-3">{record.customer_name || "—"}</td>
                    <td className="px-4 py-3">{record.status}</td>
                    <td className="px-4 py-3">{record.progress_percent}%</td>
                    <td className="px-4 py-3">{record.budget_amount}</td>
                    <td className="px-4 py-3">{record.actual_cost}</td>
                    <td className="px-4 py-3">{record.billed_amount}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </StateView>
    </div>
  );
};

export default ProjectsPage;
