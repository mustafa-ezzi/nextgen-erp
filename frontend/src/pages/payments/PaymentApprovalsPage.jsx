import { useEffect, useState } from "react";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import FormInput from "../../components/ui/FormInput";
import StateView from "../../components/StateView";
import paymentRequestService from "../../api/services/paymentRequestService";
import { formatDecimal } from "../../utils/format";
import { useToast } from "../../context/ToastContext";
import { useAuth } from "../../context/AuthContext";
import { parseApiError } from "../../utils/apiErrors";

const PaymentApprovalsPage = () => {
  const toast = useToast();
  const { createTenantIds } = useAuth();
  const viewScope = Array.isArray(createTenantIds) ? createTenantIds.join("|") : "";
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [rejectId, setRejectId] = useState("");
  const [reason, setReason] = useState("");
  const [busyId, setBusyId] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const response = await paymentRequestService.list({
        page: 1,
        limit: 50,
        status: "PENDING",
      });
      setRecords(response.data || []);
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load approvals");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [viewScope]);

  const approve = async (id) => {
    setBusyId(id);
    try {
      const response = await paymentRequestService.approve(id);
      toast.success(response.message);
      await load();
    } catch (approveError) {
      toast.error(parseApiError(approveError).message || "Approval failed");
    } finally {
      setBusyId("");
    }
  };

  const reject = async () => {
    if (!rejectId) return;
    setBusyId(rejectId);
    try {
      const response = await paymentRequestService.reject(rejectId, reason);
      toast.success(response.message);
      setRejectId("");
      setReason("");
      await load();
    } catch (rejectError) {
      toast.error(parseApiError(rejectError).message || "Rejection failed");
    } finally {
      setBusyId("");
    }
  };

  return (
    <div className="space-y-6">
      <Card className="space-y-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">
            Payment approvals
          </h2>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Super Admin and General Manager can approve. You cannot approve your own request.
          </p>
        </div>
        <StateView
          loading={loading}
          error={error}
          isEmpty={!loading && !error && records.length === 0}
          emptyMessage="No pending payment requests."
        >
          <div className="space-y-3">
            {records.map((record) => (
              <div
                key={record.id}
                className="rounded-2xl border border-slate-200 p-4 dark:border-slate-700"
              >
                <div className="flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
                  <div>
                    <p className="font-semibold text-slate-900 dark:text-slate-100">
                      {record.request_number} · {record.payee_name}
                    </p>
                    <p className="mt-1 text-sm text-slate-500">
                      {record.date} · {record.dimension_name} · requested by {record.requested_by_name}
                    </p>
                    <p className="mt-2 text-sm text-slate-700 dark:text-slate-300">
                      {record.purpose}
                    </p>
                    <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
                      {record.expenseLabel} from {record.bankLabel}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="text-lg font-bold">{formatDecimal(record.amount)}</p>
                    <div className="mt-3 flex justify-end gap-2">
                      <Button
                        disabled={!record.can_approve || busyId === record.id}
                        onClick={() => approve(record.id)}
                      >
                        Approve
                      </Button>
                      <Button
                        variant="danger"
                        disabled={!record.can_approve || busyId === record.id}
                        onClick={() => {
                          setRejectId(record.id);
                          setReason("");
                        }}
                      >
                        Reject
                      </Button>
                    </div>
                    {!record.can_approve ? (
                      <p className="mt-2 text-xs text-amber-700">
                        You cannot approve your own request.
                      </p>
                    ) : null}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </StateView>
      </Card>
      {rejectId ? (
        <Card className="space-y-3">
          <h3 className="font-semibold">Reject request</h3>
          <FormInput
            as="textarea"
            label="Reason"
            required
            rows={3}
            value={reason}
            onChange={(event) => setReason(event.target.value)}
          />
          <div className="flex gap-2">
            <Button variant="danger" disabled={!reason.trim() || busyId === rejectId} onClick={reject}>
              Confirm reject
            </Button>
            <Button variant="secondary" onClick={() => setRejectId("")}>
              Close
            </Button>
          </div>
        </Card>
      ) : null}
    </div>
  );
};

export default PaymentApprovalsPage;
