import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Card from "../../components/ui/Card";
import StateView from "../../components/StateView";
import portalService from "../../api/services/portalService";
import { formatMoney } from "../../utils/format";
import { parseApiError } from "../../utils/apiErrors";

const PortalQuotationsPage = () => {
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    setLoading(true);
    portalService
      .listQuotations({ limit: 50 })
      .then((response) => setRecords(response.data || []))
      .catch((loadError) => {
        setError(parseApiError(loadError).message || "Failed to load quotations");
      })
      .finally(() => setLoading(false));
  }, []);

  return (
    <section className="space-y-4">
      <Card>
        <h2 className="text-xl font-extrabold text-slate-900">Quotations</h2>
        <p className="mt-1 text-sm text-slate-500">Approved and active quotations shared with you.</p>
      </Card>
      <StateView loading={loading} error={error} isEmpty={!records.length} emptyMessage="No quotations yet.">
        <div className="space-y-3">
          {records.map((row) => (
            <Card key={row.id} className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p className="font-bold text-slate-900">
                  {row.quotation_number} · R{row.revision_number}
                </p>
                <p className="text-sm text-slate-600">
                  {row.date} · {row.status} · {formatMoney(row.net_amount)}
                </p>
              </div>
              <Link
                to={`/portal/quotations/${row.id}`}
                className="text-sm font-semibold text-blue-700"
              >
                View
              </Link>
            </Card>
          ))}
        </div>
      </StateView>
    </section>
  );
};

export default PortalQuotationsPage;