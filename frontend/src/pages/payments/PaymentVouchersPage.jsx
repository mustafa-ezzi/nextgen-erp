import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import FormInput from "../../components/ui/FormInput";
import StateView from "../../components/StateView";
import paymentRequestService from "../../api/services/paymentRequestService";
import { formatDecimal } from "../../utils/format";
import { usePersistedListState } from "../../hooks/usePersistedListState";
import { useAuth } from "../../context/AuthContext";
import { parseApiError } from "../../utils/apiErrors";

const PaymentVouchersPage = () => {
  const { createTenantIds } = useAuth();
  const viewScope = Array.isArray(createTenantIds) ? createTenantIds.join("|") : "";
  const { search, page, limit, setSearch, setPage } = usePersistedListState("payment-vouchers");
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [total, setTotal] = useState(0);

  const load = async (nextPage = page, nextSearch = search) => {
    setLoading(true);
    setError("");
    try {
      const response = await paymentRequestService.listVouchers({
        page: nextPage,
        limit,
        search: nextSearch,
      });
      setRecords(response.data || []);
      setTotal(response.total || 0);
      setPage(response.page || nextPage);
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load vouchers");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(1, search);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [viewScope]);

  return (
    <Card className="space-y-4">
      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div>
          <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">
            Payment vouchers
          </h2>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Issued after approval. Each voucher posts a journal entry.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <FormInput
            placeholder="Search voucher, payee, request"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter") {
                event.preventDefault();
                setPage(1);
                load(1, search);
              }
            }}
          />
          <Button
            variant="secondary"
            onClick={() => {
              setPage(1);
              load(1, search);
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
        emptyMessage="No payment vouchers issued yet."
      >
        <div className="overflow-x-auto rounded-[24px] border border-slate-200 dark:border-slate-700">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-[0.2em] text-slate-500 dark:bg-slate-900/60">
              <tr>
                <th className="px-4 py-3">Voucher</th>
                <th className="px-4 py-3">Request</th>
                <th className="px-4 py-3">Date</th>
                <th className="px-4 py-3">Payee</th>
                <th className="px-4 py-3">Amount</th>
                <th className="px-4 py-3">Bank</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white dark:divide-slate-700 dark:bg-slate-800">
              {records.map((record) => (
                <tr key={record.id}>
                  <td className="px-4 py-3 font-semibold">
                    <Link
                      className="text-[#0B1F3A] underline dark:text-[#E8C547]"
                      to={`/payments/vouchers/${record.id}`}
                    >
                      {record.voucher_number}
                    </Link>
                  </td>
                  <td className="px-4 py-3">{record.request_number}</td>
                  <td className="px-4 py-3">{record.date}</td>
                  <td className="px-4 py-3">{record.payee_name}</td>
                  <td className="px-4 py-3">{formatDecimal(record.amount)}</td>
                  <td className="px-4 py-3">{record.bankLabel}</td>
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
              onClick={() => load(page - 1, search)}
            >
              Previous
            </Button>
            <Button
              variant="secondary"
              disabled={page * limit >= total}
              onClick={() => load(page + 1, search)}
            >
              Next
            </Button>
          </div>
        ) : null}
      </StateView>
    </Card>
  );
};

export default PaymentVouchersPage;
