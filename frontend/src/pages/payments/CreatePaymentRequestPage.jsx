import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import FormInput from "../../components/ui/FormInput";
import accountService from "../../api/services/accountService";
import dimensionService from "../../api/services/dimensionService";
import paymentRequestService from "../../api/services/paymentRequestService";
import {
  flattenAccountTree,
  formatAccountLabel,
  mergeAccountsById,
  uniqueAccountsByCode,
} from "../../utils/accounts";
import { useToast } from "../../context/ToastContext";
import { useAuth } from "../../context/AuthContext";
import { parseApiError } from "../../utils/apiErrors";

const selectClassName =
  "w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800 outline-none transition focus:border-blue-400 focus:ring-2 focus:ring-blue-100 dark:border-slate-700 dark:bg-slate-800/90 dark:text-slate-100";

const filterCashBankAccounts = (flatAccounts, dimensionCode = "") =>
  flatAccounts.filter(
    (account) =>
      account.is_postable &&
      account.is_active &&
      account.account_group === "ASSET" &&
      (account.account_type === "BANK" || account.account_type === "CASH") &&
      (!dimensionCode || !account.tenant_id || account.tenant_id === dimensionCode),
  );

const filterExpenseAccounts = (flatAccounts) =>
  flatAccounts.filter(
    (account) =>
      account.is_postable &&
      account.is_active &&
      account.account_group === "EXPENSE",
  );

const CreatePaymentRequestPage = () => {
  const navigate = useNavigate();
  const toast = useToast();
  const { tenantId, allowedDimensions } = useAuth();
  const [dimensions, setDimensions] = useState([]);
  const [bankAccounts, setBankAccounts] = useState([]);
  const [expenseAccounts, setExpenseAccounts] = useState([]);
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({
    tenantId: "",
    date: new Date().toISOString().slice(0, 10),
    payeeName: "",
    purpose: "",
    amount: "",
    bankAccountId: "",
    expenseAccountId: "",
  });

  const accountDimensionCodes = useMemo(() => {
    const fromAuth = (allowedDimensions || [])
      .map((dimension) => dimension?.code)
      .filter(Boolean);
    const fromList = (dimensions || []).map((dimension) => dimension.code).filter(Boolean);
    return [...new Set([...fromAuth, ...fromList])];
  }, [allowedDimensions, dimensions]);

  const loadAccounts = async (dimensionCode) => {
    if (!dimensionCode) {
      setBankAccounts([]);
      setExpenseAccounts([]);
      return;
    }
    try {
      const codes = accountDimensionCodes.length ? accountDimensionCodes : [dimensionCode];
      const accountTrees = await Promise.all(
        codes.map((code) => accountService.list(undefined, code).catch(() => [])),
      );
      const flatByDimension = codes.map((code, codeIndex) => {
        const response = accountTrees[codeIndex];
        return {
          code,
          flat: flattenAccountTree(
            Array.isArray(response) ? response : response?.data || [],
          ),
        };
      });
      const selectedFlat =
        flatByDimension.find((item) => item.code === dimensionCode)?.flat ||
        flatByDimension[0]?.flat ||
        [];
      const allFlat = mergeAccountsById(flatByDimension.map((item) => item.flat));
      setBankAccounts(filterCashBankAccounts(selectedFlat, dimensionCode));
      setExpenseAccounts(
        uniqueAccountsByCode(filterExpenseAccounts(allFlat), dimensionCode),
      );
    } catch {
      toast.error("Failed to load accounts");
    }
  };

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const dimensionItems = await dimensionService.list();
        if (cancelled) return;
        setDimensions(dimensionItems || []);
        const defaultTenant = tenantId || dimensionItems?.[0]?.code || "";
        setForm((current) => ({ ...current, tenantId: current.tenantId || defaultTenant }));
      } catch {
        if (!cancelled) toast.error("Failed to load divisions");
      }
    };
    load();
    return () => {
      cancelled = true;
    };
  }, [tenantId, toast]);

  useEffect(() => {
    if (form.tenantId) loadAccounts(form.tenantId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [form.tenantId, accountDimensionCodes.join("|")]);

  const update = (patch) => setForm((current) => ({ ...current, ...patch }));

  const submit = async (event) => {
    event.preventDefault();
    setSubmitting(true);
    try {
      const response = await paymentRequestService.create({
        tenant_id: form.tenantId,
        date: form.date,
        payee_name: form.payeeName,
        purpose: form.purpose,
        amount: form.amount,
        bank_account_id: form.bankAccountId,
        expense_account_id: form.expenseAccountId,
      });
      toast.success(response.message);
      navigate("/payments/requests");
    } catch (submitError) {
      toast.error(parseApiError(submitError).message || "Failed to submit request");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Card className="space-y-5">
      <div>
        <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">
          New payment request
        </h2>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          The request stays pending until Super Admin or General Manager approves it.
        </p>
      </div>
      <form className="grid gap-4 md:grid-cols-2" onSubmit={submit}>
        <label className="space-y-2 text-sm font-semibold text-slate-700 dark:text-slate-200">
          Division
          <select
            className={selectClassName}
            value={form.tenantId}
            onChange={(event) =>
              update({
                tenantId: event.target.value,
                bankAccountId: "",
                expenseAccountId: "",
              })
            }
            required
          >
            <option value="">Select division</option>
            {dimensions.map((dimension) => (
              <option key={dimension.code} value={dimension.code}>
                {dimension.name}
              </option>
            ))}
          </select>
        </label>
        <FormInput
          label="Date"
          type="date"
          required
          value={form.date}
          onChange={(event) => update({ date: event.target.value })}
        />
        <FormInput
          label="Payee"
          required
          value={form.payeeName}
          onChange={(event) => update({ payeeName: event.target.value })}
        />
        <FormInput
          label="Amount"
          type="number"
          min="0.01"
          step="0.0001"
          required
          value={form.amount}
          onChange={(event) => update({ amount: event.target.value })}
        />
        <label className="space-y-2 text-sm font-semibold text-slate-700 dark:text-slate-200">
          Cash / bank account
          <select
            className={selectClassName}
            value={form.bankAccountId}
            onChange={(event) => update({ bankAccountId: event.target.value })}
            required
          >
            <option value="">Select account</option>
            {bankAccounts.map((account) => (
              <option key={account.id} value={account.id}>
                {formatAccountLabel(account)}
              </option>
            ))}
          </select>
        </label>
        <label className="space-y-2 text-sm font-semibold text-slate-700 dark:text-slate-200">
          Expense account
          <select
            className={selectClassName}
            value={form.expenseAccountId}
            onChange={(event) => update({ expenseAccountId: event.target.value })}
            required
          >
            <option value="">Select account</option>
            {expenseAccounts.map((account) => (
              <option key={account.id} value={account.id}>
                {formatAccountLabel(account)}
              </option>
            ))}
          </select>
        </label>
        <div className="md:col-span-2">
          <FormInput
            as="textarea"
            label="Purpose"
            required
            rows={4}
            value={form.purpose}
            onChange={(event) => update({ purpose: event.target.value })}
          />
        </div>
        <div className="flex gap-2 md:col-span-2">
          <Button type="submit" disabled={submitting}>
            {submitting ? "Submitting..." : "Submit request"}
          </Button>
          <Button type="button" variant="secondary" onClick={() => navigate("/payments/requests")}>
            Back
          </Button>
        </div>
      </form>
    </Card>
  );
};

export default CreatePaymentRequestPage;
