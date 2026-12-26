import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Card from "../../../components/ui/Card";
import Button from "../../../components/ui/Button";
import FormInput from "../../../components/ui/FormInput";
import StateView from "../../../components/StateView";
import salesCrmService from "../../../api/services/salesCrmService";
import { usePersistedListState } from "../../../hooks/usePersistedListState";
import { useAuth } from "../../../context/AuthContext";
import { parseApiError } from "../../../utils/apiErrors";
import { formatMoney } from "../../../utils/format";

const STATUS_TONE = {
  DRAFT: "bg-slate-100 text-slate-700 border-slate-200",
  PENDING_APPROVAL: "bg-amber-50 text-amber-800 border-amber-200",
  NEGOTIATING: "bg-sky-50 text-sky-800 border-sky-200",
  APPROVED: "bg-emerald-50 text-emerald-800 border-emerald-200",
  REJECTED: "bg-rose-50 text-rose-800 border-rose-200",
  CONVERTED: "bg-indigo-50 text-indigo-800 border-indigo-200",
};

const QuotationsPage = () => {
  const { createTenantIds } = useAuth();
  const viewScope = Array.isArray(createTenantIds) ? createTenantIds.join("|") : "";
  const { search, page, limit, setSearch, setPage } = usePersistedListState("sales-quotations");
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [total, setTotal] = useState(0);
  const [status, setStatus] = useState("");

  const load = async (nextPage = page, nextSearch = search, nextStatus = status) => {
    setLoading(true);
    setError("");
    try {
      const response = await salesCrmService.listQuotations({
        page: nextPage,
        limit,
        search: nextSearch,
        status: nextStatus,
      });
      setRecords(response.data || []);
      setTotal(response.total || 0);
      setPage(response.page || nextPage);
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load quotations");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(1, search, status);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [viewScope, status]);

  const totalPages = Math.max(1, Math.ceil(total / limit));

  return (
    <Card className="space-y-4">
      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div>
          <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">Quotations</h2>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Revise, negotiate, approve, then convert to a sales order and project.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Link to="/sales/quotations/create">
            <Button type="button">New quotation</Button>
          </Link>
          <select
            className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
            value={status}
            onChange={(event) => setStatus(event.target.value)}
          >
            <option value="">All statuses</option>
            <option value="DRAFT">Draft</option>
            <option value="PENDING_APPROVAL">Pending approval</option>
            <option value="NEGOTIATING">Negotiating</option>
            <option value="APPROVED">Approved</option>
            <option value="REJECTED">Rejected</option>
            <option value="CONVERTED">Converted</option>
          </select>
          <FormInput
            placeholder="Search quotation or customer"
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
        emptyMessage="No quotations yet."
      >
        <div className="overflow-x-auto rounded-[24px] border border-slate-200 dark:border-slate-700">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-[0.2em] text-slate-500 dark:bg-slate-900/60">
              <tr>
                <th className="px-4 py-3">Quotation</th>
                <th className="px-4 py-3">Date</th>
                <th className="px-4 py-3">Party</th>
                <th className="px-4 py-3">Amount</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white dark:divide-slate-700 dark:bg-slate-800">
              {records.map((record) => (
                <tr key={record.id}>
                  <td className="px-4 py-3 font-semibold">
                    {record.quotation_number} · R{record.revision_number}
                  </td>
                  <td className="px-4 py-3">{record.date}</td>
                  <td className="px-4 py-3">{record.party_name}</td>
                  <td className="px-4 py-3">{formatMoney(record.net_amount)}</td>
                  <td className="px-4 py-3">
                    <span
                      className={`inline-flex rounded-full border px-2 py-0.5 text-xs font-semibold ${
                        STATUS_TONE[record.status] || STATUS_TONE.DRAFT
                      }`}
                    >
                      {record.status.replaceAll("_", " ")}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <Link to={`/sales/quotations/${record.id}`}>
                      <Button type="button" variant="secondary">
                        Open
                      </Button>
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </StateView>
      <div className="flex items-center justify-between text-sm text-slate-500">
        <span>{total} quotations</span>
        <div className="flex gap-2">
          <Button
            variant="secondary"
            disabled={page <= 1}
            onClick={() => load(page - 1, search, status)}
          >
            Prev
          </Button>
          <span>
            Page {page} / {totalPages}
          </span>
          <Button
            variant="secondary"
            disabled={page >= totalPages}
            onClick={() => load(page + 1, search, status)}
          >
            Next
          </Button>
        </div>
      </div>
    </Card>
  );
};

export default QuotationsPage;
