import { useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import FormInput from "../../components/ui/FormInput";
import hrService from "../../api/services/hrService";
import accountService from "../../api/services/accountService";
import { flattenAccountTree, formatAccountLabel } from "../../utils/accounts";
import { useToast } from "../../context/ToastContext";
import { parseApiError } from "../../utils/apiErrors";

const selectClass =
  "w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm outline-none focus:border-blue-400 focus:ring-4 focus:ring-blue-100";

const HrEmployeeFormPage = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const toast = useToast();
  const [loading, setLoading] = useState(Boolean(id));
  const [saving, setSaving] = useState(false);
  const [userOptions, setUserOptions] = useState([]);
  const [accounts, setAccounts] = useState([]);
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    phone_number: "",
    department: "",
    designation: "",
    join_date: "",
    status: "ACTIVE",
    monthly_base_salary: "",
    default_allowance: "",
    default_deduction: "",
    bank_name: "",
    bank_account_number: "",
    user_id: "",
    salary_expense_account_id: "",
    payment_bank_account_id: "",
  });

  const expenseOptions = useMemo(
    () =>
      flattenAccountTree(accounts).filter(
        (a) => a.account_group === "EXPENSE" && a.is_postable,
      ),
    [accounts],
  );
  const bankOptions = useMemo(
    () =>
      flattenAccountTree(accounts).filter(
        (a) => ["BANK", "CASH"].includes(a.account_type) && a.is_postable,
      ),
    [accounts],
  );

  useEffect(() => {
    Promise.all([accountService.list(), hrService.linkUserOptions()])
      .then(([accountRows, users]) => {
        setAccounts(accountRows || []);
        setUserOptions(users || []);
      })
      .catch(() => toast.error("Failed to load form options"));
  }, [toast]);

  useEffect(() => {
    if (!id) return;
    hrService
      .getEmployee(id)
      .then((row) => {
        setForm({
          full_name: row.full_name || "",
          email: row.email || "",
          phone_number: row.phone_number || "",
          department: row.department || "",
          designation: row.designation || "",
          join_date: row.join_date || "",
          status: row.status || "ACTIVE",
          monthly_base_salary: String(row.monthly_base_salary ?? ""),
          default_allowance: String(row.default_allowance ?? ""),
          default_deduction: String(row.default_deduction ?? ""),
          bank_name: row.bank_name || "",
          bank_account_number: row.bank_account_number || "",
          user_id: row.user?.id || "",
          salary_expense_account_id: row.salary_expense_account?.id || "",
          payment_bank_account_id: row.payment_bank_account?.id || "",
        });
      })
      .catch(() => toast.error("Failed to load employee"))
      .finally(() => setLoading(false));
  }, [id, toast]);

  const handleChange = (key, value) => setForm((c) => ({ ...c, [key]: value }));

  const onSubmit = async (event) => {
    event.preventDefault();
    setSaving(true);
    try {
      const payload = {
        ...form,
        user_id: form.user_id || null,
        salary_expense_account_id: form.salary_expense_account_id || null,
        payment_bank_account_id: form.payment_bank_account_id || null,
      };
      if (id) {
        await hrService.updateEmployee(id, payload);
        toast.success("Employee updated");
      } else {
        await hrService.createEmployee(payload);
        toast.success("Employee created");
      }
      navigate("/hr/employees");
    } catch (submitError) {
      toast.error(parseApiError(submitError).message || "Save failed");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <p className="text-sm text-slate-500">Loading employee…</p>;
  }

  return (
    <Card>
      <div className="mb-4 flex items-center justify-between gap-3">
        <h2 className="text-xl font-bold text-slate-900">
          {id ? "Edit employee" : "Add employee"}
        </h2>
        <Button variant="secondary" type="button" onClick={() => navigate("/hr/employees")}>
          Back
        </Button>
      </div>
      <form className="grid gap-4 md:grid-cols-2" onSubmit={onSubmit}>
        <FormInput label="Full name" required value={form.full_name} onChange={(e) => handleChange("full_name", e.target.value)} />
        <FormInput label="Email" type="email" value={form.email} onChange={(e) => handleChange("email", e.target.value)} />
        <FormInput label="Phone" value={form.phone_number} onChange={(e) => handleChange("phone_number", e.target.value)} />
        <FormInput label="Department" value={form.department} onChange={(e) => handleChange("department", e.target.value)} />
        <FormInput label="Designation" value={form.designation} onChange={(e) => handleChange("designation", e.target.value)} />
        <FormInput label="Join date" type="date" value={form.join_date} onChange={(e) => handleChange("join_date", e.target.value)} />
        <div className="space-y-2">
          <label className="text-sm font-semibold text-slate-700">Status</label>
          <select className={selectClass} value={form.status} onChange={(e) => handleChange("status", e.target.value)}>
            <option value="ACTIVE">Active</option>
            <option value="ON_LEAVE">On leave</option>
            <option value="EXITED">Exited</option>
          </select>
        </div>
        <FieldGroup label="Linked login user">
          <select className={selectClass} value={form.user_id} onChange={(e) => handleChange("user_id", e.target.value)}>
            <option value="">No login link</option>
            {userOptions.map((user) => (
              <option key={user.id} value={user.id}>
                {user.label || user.email}
              </option>
            ))}
          </select>
        </FieldGroup>
        <FormInput label="Monthly base salary" type="number" step="0.01" value={form.monthly_base_salary} onChange={(e) => handleChange("monthly_base_salary", e.target.value)} />
        <FormInput label="Default allowance" type="number" step="0.01" value={form.default_allowance} onChange={(e) => handleChange("default_allowance", e.target.value)} />
        <FormInput label="Default deduction" type="number" step="0.01" value={form.default_deduction} onChange={(e) => handleChange("default_deduction", e.target.value)} />
        <FormInput label="Bank name" value={form.bank_name} onChange={(e) => handleChange("bank_name", e.target.value)} />
        <FormInput label="Bank account number" value={form.bank_account_number} onChange={(e) => handleChange("bank_account_number", e.target.value)} />
        <FieldGroup label="Salary expense account">
          <select className={selectClass} value={form.salary_expense_account_id} onChange={(e) => handleChange("salary_expense_account_id", e.target.value)}>
            <option value="">Select account</option>
            {expenseOptions.map((account) => (
              <option key={account.id} value={account.id}>
                {formatAccountLabel(account)}
              </option>
            ))}
          </select>
        </FieldGroup>
        <FieldGroup label="Payment bank account">
          <select className={selectClass} value={form.payment_bank_account_id} onChange={(e) => handleChange("payment_bank_account_id", e.target.value)}>
            <option value="">Select bank</option>
            {bankOptions.map((account) => (
              <option key={account.id} value={account.id}>
                {formatAccountLabel(account)}
              </option>
            ))}
          </select>
        </FieldGroup>
        <div className="md:col-span-2">
          <Button type="submit" disabled={saving} className="w-full sm:w-auto">
            {saving ? "Saving…" : id ? "Update" : "Create"}
          </Button>
        </div>
      </form>
    </Card>
  );
};

const FieldGroup = ({ label, children }) => (
  <div className="space-y-2">
    <label className="text-sm font-semibold text-slate-700">{label}</label>
    {children}
  </div>
);

export default HrEmployeeFormPage;