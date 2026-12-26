import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import Card from "../../../components/ui/Card";
import Button from "../../../components/ui/Button";
import FormInput from "../../../components/ui/FormInput";
import StateView from "../../../components/StateView";
import QuotationPrintModal from "../../../components/sales/QuotationPrintModal";
import salesCrmService from "../../../api/services/salesCrmService";
import warehouseService from "../../../api/services/warehouseService";
import dimensionService from "../../../api/services/dimensionService";
import { dimensionToCompanyConfig } from "../../../utils/dimensionCompany";
import { useToast } from "../../../context/ToastContext";
import { useAuth } from "../../../context/AuthContext";
import { parseApiError } from "../../../utils/apiErrors";
import { formatMoney } from "../../../utils/format";

const QuotationDetailPage = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const toast = useToast();
  const { companyRole } = useAuth();
  const canApprove =
    companyRole === "SUPER_ADMIN" || companyRole === "GENERAL_MANAGER";
  const [quotation, setQuotation] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  const [offeredAmount, setOfferedAmount] = useState("");
  const [reason, setReason] = useState("");
  const [warehouseId, setWarehouseId] = useState("");
  const [warehouses, setWarehouses] = useState([]);
  const [printOpen, setPrintOpen] = useState(false);
  const [company, setCompany] = useState(null);

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const data = await salesCrmService.getQuotation(id);
      setQuotation(data);
      setWarehouseId(data.warehouse?.id || "");
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load quotation");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    warehouseService.options().then((rows) => setWarehouses(rows || [])).catch(() => {});
    dimensionService
      .list()
      .then((items) => {
        const selected = (items || []).find((item) => item.is_active) || items?.[0];
        setCompany(dimensionToCompanyConfig(selected));
      })
      .catch(() => setCompany(dimensionToCompanyConfig(null)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const run = async (action) => {
    setBusy(true);
    try {
      const response = await action();
      toast.success(response.message);
      if (response.data?.id && response.data.id !== id) {
        navigate(`/sales/quotations/${response.data.id}`);
        return;
      }
      setQuotation(response.data);
    } catch (actionError) {
      toast.error(parseApiError(actionError).message || "Action failed");
    } finally {
      setBusy(false);
    }
  };

  const editable = ["DRAFT", "NEGOTIATING", "REJECTED"].includes(quotation?.status);

  return (
    <div className="space-y-4">
      <StateView loading={loading} error={error} isEmpty={!loading && !error && !quotation}>
        {quotation ? (
          <>
            <Card className="space-y-4">
              <div className="flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
                <div>
                  <h2 className="text-xl font-bold">
                    {quotation.quotation_number} · R{quotation.revision_number}
                  </h2>
                  <p className="text-sm text-slate-500">
                    {quotation.party_name} · {quotation.status.replaceAll("_", " ")}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button type="button" variant="secondary" onClick={() => navigate("/sales/quotations")}>
                    Back
                  </Button>
                  <Button type="button" variant="secondary" onClick={() => setPrintOpen(true)}>
                    Print
                  </Button>
                  {editable ? (
                    <Link to={`/sales/quotations/${quotation.id}/edit`}>
                      <Button type="button" variant="secondary">
                        Edit
                      </Button>
                    </Link>
                  ) : null}
                </div>
              </div>
              <div className="grid gap-3 md:grid-cols-3 text-sm">
                <p>Date: {quotation.date}</p>
                <p>Valid until: {quotation.valid_until || "—"}</p>
                <p>Net: {formatMoney(quotation.net_amount)}</p>
                <p>Enquiry: {quotation.enquiry?.enquiry_number || "—"}</p>
                <p>Sales order: {quotation.sales_order_number || "—"}</p>
                <p>Project: {quotation.project_number || "—"}</p>
              </div>
              <div className="overflow-x-auto rounded-2xl border border-slate-200">
                <table className="min-w-full text-sm">
                  <thead className="bg-slate-50 text-left">
                    <tr>
                      <th className="px-4 py-2">Item</th>
                      <th className="px-4 py-2 text-right">Qty</th>
                      <th className="px-4 py-2 text-right">Rate</th>
                      <th className="px-4 py-2 text-right">Amount</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(quotation.lines || []).map((line) => (
                      <tr key={line.id} className="border-t border-slate-100">
                        <td className="px-4 py-2">{line.product_name || line.description}</td>
                        <td className="px-4 py-2 text-right">{line.quantity}</td>
                        <td className="px-4 py-2 text-right">{formatMoney(line.rate)}</td>
                        <td className="px-4 py-2 text-right">{formatMoney(line.total_amount)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="flex flex-wrap gap-2">
                {editable || quotation.status === "NEGOTIATING" ? (
                  <Button
                    disabled={busy}
                    onClick={() => run(() => salesCrmService.submitQuotation(quotation.id))}
                  >
                    Submit for approval
                  </Button>
                ) : null}
                {quotation.status !== "CONVERTED" && quotation.status !== "SUPERSEDED" ? (
                  <Button
                    variant="secondary"
                    disabled={busy}
                    onClick={() => run(() => salesCrmService.reviseQuotation(quotation.id))}
                  >
                    Revise
                  </Button>
                ) : null}
                {canApprove && quotation.can_approve ? (
                  <>
                    <Button
                      disabled={busy}
                      onClick={() => run(() => salesCrmService.approveQuotation(quotation.id))}
                    >
                      Approve
                    </Button>
                  </>
                ) : null}
                {quotation.status === "APPROVED" ? (
                  <>
                    <select
                      className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
                      value={warehouseId}
                      onChange={(event) => setWarehouseId(event.target.value)}
                    >
                      <option value="">Warehouse</option>
                      {warehouses.map((warehouse) => (
                        <option key={warehouse.id} value={warehouse.id}>
                          {warehouse.name}
                        </option>
                      ))}
                    </select>
                    <Button
                      disabled={busy}
                      onClick={() =>
                        run(() => salesCrmService.convertQuotation(quotation.id, warehouseId))
                      }
                    >
                      Convert to sales order
                    </Button>
                  </>
                ) : null}
                {["APPROVED", "CONVERTED"].includes(quotation.status) && !quotation.project ? (
                  <Button
                    variant="secondary"
                    disabled={busy}
                    onClick={() => run(() => salesCrmService.createProject(quotation.id))}
                  >
                    Create project
                  </Button>
                ) : null}
                {quotation.project ? (
                  <Link to={`/projects/${quotation.project}`}>
                    <Button type="button" variant="secondary">
                      Open project
                    </Button>
                  </Link>
                ) : null}
              </div>
              {canApprove && quotation.can_approve ? (
                <div className="grid gap-2 md:grid-cols-[1fr_auto]">
                  <FormInput
                    placeholder="Rejection reason"
                    value={reason}
                    onChange={(event) => setReason(event.target.value)}
                  />
                  <Button
                    variant="danger"
                    disabled={busy || !reason.trim()}
                    onClick={() =>
                      run(() => salesCrmService.rejectQuotation(quotation.id, reason))
                    }
                  >
                    Reject
                  </Button>
                </div>
              ) : null}
            </Card>

            <Card className="space-y-3">
              <h3 className="font-semibold">Negotiation</h3>
              {(quotation.notes || []).length === 0 ? (
                <p className="text-sm text-slate-500">No negotiation notes yet.</p>
              ) : (
                <ul className="space-y-2 text-sm">
                  {quotation.notes.map((item) => (
                    <li key={item.id} className="rounded-xl bg-slate-50 p-3">
                      <p>{item.note}</p>
                      <p className="mt-1 text-xs text-slate-500">
                        {item.created_by_email}
                        {item.offered_amount ? ` · offered ${formatMoney(item.offered_amount)}` : ""}
                      </p>
                    </li>
                  ))}
                </ul>
              )}
              {quotation.status !== "CONVERTED" && quotation.status !== "SUPERSEDED" ? (
                <div className="grid gap-2 md:grid-cols-[1fr_8rem_auto]">
                  <FormInput
                    placeholder="Negotiation note"
                    value={note}
                    onChange={(event) => setNote(event.target.value)}
                  />
                  <FormInput
                    placeholder="Offer"
                    value={offeredAmount}
                    onChange={(event) => setOfferedAmount(event.target.value)}
                  />
                  <Button
                    disabled={busy || !note.trim()}
                    onClick={() =>
                      run(() =>
                        salesCrmService.negotiateQuotation(quotation.id, {
                          note,
                          offered_amount: offeredAmount || null,
                        }),
                      ).then(() => {
                        setNote("");
                        setOfferedAmount("");
                      })
                    }
                  >
                    Add note
                  </Button>
                </div>
              ) : null}
            </Card>
          </>
        ) : null}
      </StateView>
      {printOpen ? (
        <QuotationPrintModal
          quotation={quotation}
          company={company}
          onClose={() => setPrintOpen(false)}
        />
      ) : null}
    </div>
  );
};

export default QuotationDetailPage;
