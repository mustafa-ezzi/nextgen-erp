import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import StateView from "../../components/StateView";
import portalService from "../../api/services/portalService";
import { parseApiError } from "../../utils/apiErrors";

const PortalNotificationsPage = () => {
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const load = () => {
    setLoading(true);
    portalService
      .listNotifications({ limit: 100 })
      .then((response) => setRecords(response.data || []))
      .catch((loadError) => {
        setError(parseApiError(loadError).message || "Failed to load notifications");
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const markAll = async () => {
    await portalService.markAllNotificationsRead();
    load();
  };

  return (
    <section className="space-y-4">
      <Card className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-xl font-extrabold text-slate-900">Notifications</h2>
        <Button type="button" variant="secondary" onClick={markAll}>
          Mark all read
        </Button>
      </Card>
      <StateView loading={loading} error={error} isEmpty={!records.length} emptyMessage="No notifications.">
        <div className="space-y-3">
          {records.map((item) => (
            <Card key={item.id} className={item.read_at ? "opacity-80" : ""}>
              <p className="font-bold text-slate-900">{item.title}</p>
              {item.body ? <p className="mt-1 text-sm text-slate-600">{item.body}</p> : null}
              {item.link_path ? (
                <Link to={item.link_path} className="mt-2 inline-block text-sm font-semibold text-blue-700">
                  Open
                </Link>
              ) : null}
            </Card>
          ))}
        </div>
      </StateView>
    </section>
  );
};

export default PortalNotificationsPage;