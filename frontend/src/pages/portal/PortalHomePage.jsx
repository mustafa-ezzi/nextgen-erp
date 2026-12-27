import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Card from "../../components/ui/Card";
import portalService from "../../api/services/portalService";
import { parseApiError } from "../../utils/apiErrors";

const PortalHomePage = () => {
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      portalService.me(),
      portalService.listProjects({ limit: 3 }),
      portalService.listNotifications({ limit: 5 }),
    ])
      .then(([me, projects, notifications]) => {
        setSummary({
          me,
          projects: projects.data || [],
          notifications: notifications.data || [],
        });
      })
      .catch((loadError) => {
        setError(parseApiError(loadError).message || "Failed to load portal home");
      });
  }, []);

  if (error) {
    return <p className="text-sm text-rose-600">{error}</p>;
  }
  if (!summary) {
    return <p className="text-sm text-slate-500">Loading your portal…</p>;
  }

  const { me, projects, notifications } = summary;

  return (
    <section className="space-y-6">
      <Card className="bg-[linear-gradient(135deg,rgba(255,255,255,0.95),rgba(224,242,254,0.9))]">
        <h2 className="text-2xl font-extrabold text-slate-900">
          Hello, {me.customer?.name}
        </h2>
        <p className="mt-1 text-sm text-slate-600">
          Track site progress, review quotations, and open shared documents.
        </p>
        {me.unread_notifications > 0 ? (
          <p className="mt-3 text-sm font-semibold text-amber-700">
            {me.unread_notifications} unread notification
            {me.unread_notifications === 1 ? "" : "s"}
          </p>
        ) : null}
      </Card>
      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <h3 className="font-bold text-slate-900">Projects</h3>
          <p className="mt-2 text-3xl font-extrabold text-[#0B1F3A]">{projects.length}</p>
          <Link to="/portal/projects" className="mt-3 inline-block text-sm font-semibold text-blue-700">
            View all
          </Link>
        </Card>
        <Card>
          <h3 className="font-bold text-slate-900">Quotations</h3>
          <Link to="/portal/quotations" className="mt-3 inline-block text-sm font-semibold text-blue-700">
            Open quotations
          </Link>
        </Card>
        <Card>
          <h3 className="font-bold text-slate-900">Documents</h3>
          <Link to="/portal/documents" className="mt-3 inline-block text-sm font-semibold text-blue-700">
            Shared files
          </Link>
        </Card>
      </div>
      <Card className="space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="font-bold text-slate-900">Recent notifications</h3>
          <Link to="/portal/notifications" className="text-sm font-semibold text-blue-700">
            See all
          </Link>
        </div>
        {notifications.length === 0 ? (
          <p className="text-sm text-slate-500">No notifications yet.</p>
        ) : (
          notifications.map((item) => (
            <div key={item.id} className="rounded-xl border border-slate-100 px-4 py-3">
              <p className="font-semibold text-slate-800">{item.title}</p>
              {item.body ? <p className="mt-1 text-sm text-slate-600">{item.body}</p> : null}
            </div>
          ))
        )}
      </Card>
    </section>
  );
};

export default PortalHomePage;