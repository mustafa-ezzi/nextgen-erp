import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import Card from "../../components/ui/Card";
import StateView from "../../components/StateView";
import portalService from "../../api/services/portalService";
import { formatMoney } from "../../utils/format";
import { parseApiError } from "../../utils/apiErrors";

const PortalQuotationDetailPage = () => {
  const { id } = useParams();
  const [record, setRecord] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    portalService
      .getQuotation(id)
      .then(setRecord)
      .catch((loadError) => {
        setError(parseApiError(loadError).message || "Failed to load quotation");
      })
      .finally(() => setLoading(false));
  }, [id]);

  return (
    <section className="space-y-4">
      <Link to="/portal/quotations" className="text-sm font-semibold text-blue-700">
        ← Back to quotations
      </Link>
      <StateView loading={loading} error={error} isEmpty={!record} emptyMessage="Quotation not found.">
        {record ? (
          <>
            <Card>
              <h2 className="text-2xl font-extrabold text-slate-900">
                {record.quotation_number} · R{record.revision_number}
              </h2>
              <p className="mt-2 text-sm text-slate-600">
                {record.date} · {record.status} · Total {formatMoney(record.net_amount)}
              </p>
              {record.valid_until ? (
                <p className="mt-1 text-sm text-slate-600">Valid until {record.valid_until}</p>
              ) : null}
            </Card>
            <Card className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-slate-500">
                    <th className="py-2">Item</th>
                    <th className="py-2">Qty</th>
                    <th className="py-2">Rate</th>
                    <th className="py-2 text-right">Amount</th>
                  </tr>
                </thead>
                <tbody>
                  {(record.lines || []).map((line, index) => (
                    <tr key={`${line.product_name}-${index}`} className="border-t border-slate-100">
                      <td className="py-2">{line.product_name || line.description}</td>
                      <td className="py-2">{line.quantity}</td>
                      <td className="py-2">{formatMoney(line.rate)}</td>
                      <td className="py-2 text-right">{formatMoney(line.total_amount)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card>
            {record.terms ? (
              <Card>
                <h3 className="font-bold text-slate-900">Terms</h3>
                <p className="mt-2 whitespace-pre-wrap text-sm text-slate-700">{record.terms}</p>
              </Card>
            ) : null}
          </>
        ) : null}
      </StateView>
    </section>
  );
};

export default PortalQuotationDetailPage;