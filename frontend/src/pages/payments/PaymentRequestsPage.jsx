import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import FormInput from "../../components/ui/FormInput";
import ConfirmModal from "../../components/ui/ConfirmModal";
import StateView from "../../components/StateView";
import paymentRequestService from "../../api/services/paymentRequestService";
import { formatDecimal } from "../../utils/format";
import { usePersistedListState } from "../../hooks/usePersistedListState";
import { useToast } from "../../context/ToastContext";
import { useAuth } from "../../context/AuthContext";
import { parseApiError } from "../../utils/apiErrors";

const STATUS_TONE = {
  PENDING: "bg-amber-50 text-amber-800 border-amber-200",
  APPROVED: "bg-emerald-50 text-emerald-800 border-emerald-200",
  REJECTED: "bg-rose-50 text-rose-800 border-rose-200",
  CANCELLED: "bg-slate-100 text-slate-700 border-slate-200",
};

const PaymentRequestsPage = () => {
  const toast = useToast();
  const { createTenantIds, companyRole } = useAuth();
  const canApprovePayments =
    companyRole === "SUPER_ADMIN" || companyRole === "GENERAL_MANAGER";
  const viewScope = Array.isArray(createTenantIds) ? createTenantIds.join("|") : "";
  const { search, page, limit, setSearch, setPage } = usePersistedListState("payment-requests");
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [total, setTotal] = useState(0);
  const [status, setStatus] = useState("");
  const [cancelId, setCancelId] = useState("");
  const [rejectId, setRejectId] = useState("");
  const [reason, setReason] = useState("");
  const [busyId, setBusyId] = useState("");

  const load = async (nextPage = page, nextSearch = search, nextStatus = status) => {
    setLoading(true);
    setError("");
    try {
      const response = await paymentRequestService.list({
        page: nextPage,
        limit,
        search: nextSearch,
        status: nextStatus,
      });
      setRecords(response.data || []);
      setTotal(response.total || 0);
      setPage(response.page || nextPage);
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load payment requests");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(1, search, status);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [viewScope, status]);

  const confirmCancel = async () => {
    try {
      const response = await paymentRequestService.cancel(cancelId);
      toast.success(response.message);
      setCancelId("");
      await load(page, search, status);
    } catch (cancelError) {
      toast.error(parseApiError(cancelError).message || "Failed to cancel request");
    }
  };

  const approve = async (id) => {
    setBusyId(id);
    try {
      const response = await paymentRequestService.approve(id);
      toast.success(response.message);
      await load(page, search, status);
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
      await load(page, search, status);
    } catch (rejectError) {
      toast.error(parseApiError(rejectError).message || "Rejection failed");
    } finally {
      setBusyId("");
    }
  };

  return (
    <div className="space-y-6">
      <Card className="space-y-4">
        <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
          <div>
            <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">
              Payment requests
            </h2>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              {canApprovePayments
                ? "Approve or reject pending requests. You cannot approve your own request."
                : "Submit a payment for Super Admin or General Manager approval."}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Link to="/payments/requests/create">
              <Button type="button">New request</Button>
            </Link>
            {canApprovePayments ? (
              <Link to="/payments/approvals">
                <Button type="button" variant="secondary">
                  Approvals queue
                </Button>
              </Link>
            ) : null}
            <select
              className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
              value={status}
              onChange={(event) => setStatus(event.target.value)}
            >
              <option value="">All statuses</option>
              <option value="PENDING">Pending</option>
              <option value="APPROVED">Approved</option>
              <option value="REJECTED">Rejected</option>
              <option value="CANCELLED">Cancelled</option>
            </select>
            <FormInput
              placeholder="Search request, payee, purpose"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter") {
                  event.preventDefault();
                  setPage(1);
                  load(1, search, status);
                }
              }}
            />
            <Button
              variant="secondary"
              onClick={() => {
                setPage(1);
                load(1, search, status);
              }}
            >
              Search
            </Button>
          </div>
        </div>
        <StateView
          loading={loading}
          error={error}
          isEmpty={!loading && !error && records.length === 0}
          emptyMessage="No payment requests yet."
        >
          <div className="overflow-x-auto rounded-[24px] border border-slate-200 dark:border-slate-700">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-[0.2em] text-slate-500 dark:bg-slate-900/60">
                <tr>
                  <th className="px-4 py-3">Request</th>
                  <th className="px-4 py-3">Date</th>
                  <th className="px-4 py-3">Payee</th>
                  <th className="px-4 py-3">Requested by</th>
                  <th className="px-4 py-3">Amount</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Voucher</th>
                  <th className="px-4 py-3">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 bg-white dark:divide-slate-700 dark:bg-slate-800">
                {records.map((record) => (
                  <tr key={record.id}>
                    <td className="px-4 py-3 font-semibold">{record.request_number}</td>
                    <td className="px-4 py-3">{record.date}</td>
                    <td className="px-4 py-3">{record.payee_name}</td>
                    <td className="px-4 py-3">{record.requested_by_name || "—"}</td>
                    <td className="px-4 py-3">{formatDecimal(record.amount)}</td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex rounded-full border px-2 py-0.5 text-xs font-semibold ${
                          STATUS_TONE[record.status] || STATUS_TONE.CANCELLED
                        }`}
                      >
                        {record.status}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      {record.voucher_id ? (
                        <Link
                          className="font-semibold text-[#0B1F3A] underline dark:text-[#E8C547]"
                          to={`/payments/vouchers/${record.voucher_id}`}
                        >
                          {record.voucher_number}
                        </Link>
                      ) : (
                        "—"
                      )}
                    </td>
                    <td className="px-4 py-3">
                      {record.status === "PENDING" ? (
                        <div className="flex flex-wrap gap-2">
                          {record.can_approve ? (
                            <>
                              <Button
                                disabled={busyId === record.id}
                                onClick={() => approve(record.id)}
                              >
                                Approve
                              </Button>
                              <Button
                                variant="danger"
                                disabled={busyId === record.id}
                                onClick={() => {
                                  setRejectId(record.id);
                                  setReason("");
                                }}
                              >
                                Reject
                              </Button>
                            </>
                          ) : null}
                          {canApprovePayments && !record.can_approve ? (
                            <span className="text-xs text-amber-700">
                              You cannot approve your own request.
                            </span>
                          ) : null}
                          {!record.can_approve ? (
                            <Button
                              variant="secondary"
                              onClick={() => setCancelId(record.id)}
                            >
                              Cancel
                            </Button>
                          ) : null}
                        </div>
                      ) : (
                        record.decision_comment || "—"
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {total > limit ? (
            <div className="flex justify-end gap-2">
              <Button
                variant="secondary"
                disabled={page <= 1}
                onClick={() => load(page - 1, search, status)}
              >
                Previous
              </Button>
              <Button
                variant="secondary"
                disabled={page * limit >= total}
                onClick={() => load(page + 1, search, status)}
              >
                Next
              </Button>
            </div>
          ) : null}
        </StateView>
      </Card>
      <ConfirmModal
        open={Boolean(cancelId)}
        title="Cancel payment request"
        description="This pending request will be cancelled and cannot be approved."
        onConfirm={confirmCancel}
        onCancel={() => setCancelId("")}
      />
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
            <Button
              variant="danger"
              disabled={!reason.trim() || busyId === rejectId}
              onClick={reject}
            >
              Confirm reject
            </Button>
            <Button
              variant="secondary"
              onClick={() => {
                setRejectId("");
                setReason("");
              }}
            >
              Close
            </Button>
          </div>
        </Card>
      ) : null}
    </div>
  );
};

export default PaymentRequestsPage;
