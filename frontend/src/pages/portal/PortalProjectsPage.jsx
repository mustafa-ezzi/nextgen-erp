import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Card from "../../components/ui/Card";
import FormInput from "../../components/ui/FormInput";
import Button from "../../components/ui/Button";
import StateView from "../../components/StateView";
import portalService from "../../api/services/portalService";
import { parseApiError } from "../../utils/apiErrors";

const PortalProjectsPage = () => {
  const [records, setRecords] = useState([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const load = async (nextSearch = search) => {
    setLoading(true);
    setError("");
    try {
      const response = await portalService.listProjects({ search: nextSearch, limit: 50 });
      setRecords(response.data || []);
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load projects");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load("");
  }, []);

  return (
    <section className="space-y-4">
      <Card className="flex flex-col gap-3 sm:flex-row sm:items-end">
        <div className="flex-1">
          <h2 className="text-xl font-extrabold text-slate-900">Your projects</h2>
        </div>
        <FormInput
          placeholder="Search project"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <Button type="button" variant="secondary" onClick={() => load(search)}>
          Search
        </Button>
      </Card>
      <StateView loading={loading} error={error} isEmpty={!records.length} emptyMessage="No projects yet.">
        <div className="grid gap-4 md:grid-cols-2">
          {records.map((project) => (
            <Card key={project.id}>
              <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
                {project.project_number}
              </p>
              <h3 className="mt-1 text-lg font-bold text-slate-900">{project.name}</h3>
              <p className="mt-1 text-sm text-slate-600">{project.site_location || "—"}</p>
              <p className="mt-3 text-sm text-slate-600">
                Progress: <span className="font-semibold">{project.progress_percent || 0}%</span> ·{" "}
                {project.status}
              </p>
              <Link
                to={`/portal/projects/${project.id}`}
                className="mt-4 inline-block text-sm font-semibold text-blue-700"
              >
                View details
              </Link>
            </Card>
          ))}
        </div>
      </StateView>
    </section>
  );
};

export default PortalProjectsPage;