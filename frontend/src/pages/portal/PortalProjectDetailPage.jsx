import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import Card from "../../components/ui/Card";
import StateView from "../../components/StateView";
import portalService from "../../api/services/portalService";
import { parseApiError } from "../../utils/apiErrors";

const PortalProjectDetailPage = () => {
  const { id } = useParams();
  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    portalService
      .getProject(id)
      .then(setProject)
      .catch((loadError) => {
        setError(parseApiError(loadError).message || "Failed to load project");
      })
      .finally(() => setLoading(false));
  }, [id]);

  return (
    <section className="space-y-4">
      <Link to="/portal/projects" className="text-sm font-semibold text-blue-700">
        ← Back to projects
      </Link>
      <StateView loading={loading} error={error} isEmpty={!project} emptyMessage="Project not found.">
        {project ? (
          <>
            <Card>
              <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
                {project.project_number}
              </p>
              <h2 className="mt-1 text-2xl font-extrabold text-slate-900">{project.name}</h2>
              <p className="mt-2 text-sm text-slate-600">{project.description || "—"}</p>
              <p className="mt-3 text-sm text-slate-600">
                Site: {project.site_location || "—"} · Progress: {project.progress_percent || 0}%
              </p>
            </Card>
            <Card className="space-y-3">
              <h3 className="font-bold text-slate-900">Stages</h3>
              {(project.stages || []).length === 0 ? (
                <p className="text-sm text-slate-500">No stages listed yet.</p>
              ) : (
                project.stages.map((stage) => (
                  <div key={stage.id} className="rounded-xl border border-slate-100 px-4 py-3">
                    <p className="font-semibold text-slate-800">{stage.name}</p>
                    <p className="text-sm text-slate-600">
                      {stage.status} · {stage.progress_percent || 0}%
                    </p>
                  </div>
                ))
              )}
            </Card>
            <Card className="space-y-4">
              <h3 className="font-bold text-slate-900">Site updates</h3>
              {(project.daily_updates || []).map((update) => (
                <div key={update.id} className="rounded-xl border border-slate-100 px-4 py-3">
                  <p className="text-xs font-semibold text-slate-500">{update.date}</p>
                  <p className="mt-1 text-sm text-slate-800">{update.work_done}</p>
                  {update.photos?.length ? (
                    <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-3">
                      {update.photos.map((photo) => (
                        <a key={photo.id} href={photo.image_url} target="_blank" rel="noreferrer">
                          <img
                            src={photo.image_url}
                            alt={photo.caption || "Site photo"}
                            className="h-28 w-full rounded-xl object-cover"
                          />
                        </a>
                      ))}
                    </div>
                  ) : null}
                </div>
              ))}
            </Card>
          </>
        ) : null}
      </StateView>
    </section>
  );
};

export default PortalProjectDetailPage;