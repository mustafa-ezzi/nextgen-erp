import { useEffect, useState } from "react";
import Card from "../../components/ui/Card";
import StateView from "../../components/StateView";
import portalService from "../../api/services/portalService";
import { parseApiError } from "../../utils/apiErrors";

const PortalDocumentsPage = () => {
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    setLoading(true);
    portalService
      .listDocuments()
      .then((response) => setRecords(response.data || []))
      .catch((loadError) => {
        setError(parseApiError(loadError).message || "Failed to load documents");
      })
      .finally(() => setLoading(false));
  }, []);

  return (
    <section className="space-y-4">
      <Card>
        <h2 className="text-xl font-extrabold text-slate-900">Shared documents</h2>
      </Card>
      <StateView loading={loading} error={error} isEmpty={!records.length} emptyMessage="No documents yet.">
        <div className="space-y-3">
          {records.map((doc) => (
            <Card key={doc.id} className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p className="font-bold text-slate-900">{doc.title}</p>
                <p className="text-sm text-slate-600">{doc.document_type}</p>
                {doc.notes ? <p className="mt-1 text-sm text-slate-500">{doc.notes}</p> : null}
              </div>
              {doc.file_url ? (
                <a
                  href={doc.file_url}
                  target="_blank"
                  rel="noreferrer"
                  className="text-sm font-semibold text-blue-700"
                >
                  Open
                </a>
              ) : null}
            </Card>
          ))}
        </div>
      </StateView>
    </section>
  );
};

export default PortalDocumentsPage;