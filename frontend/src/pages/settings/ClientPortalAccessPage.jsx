import { useEffect, useState } from "react";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import FormInput from "../../components/ui/FormInput";
import StateView from "../../components/StateView";
import customerService from "../../api/services/customerService";
import portalService from "../../api/services/portalService";
import { useToast } from "../../context/ToastContext";
import { parseApiError } from "../../utils/apiErrors";

const ClientPortalAccessPage = () => {
  const toast = useToast();
  const [records, setRecords] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [form, setForm] = useState({
    customerId: "",
    email: "",
    password: "",
    phoneNumber: "",
  });

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const [access, customerRows] = await Promise.all([
        portalService.listAccess({ limit: 100 }),
        customerService.list({ page: 1, limit: 200, search: "" }),
      ]);
      setRecords(access.data || []);
      setCustomers(customerRows.data || []);
    } catch (loadError) {
      setError(parseApiError(loadError).message || "Failed to load portal access");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const onCreate = async (event) => {
    event.preventDefault();
    try {
      await portalService.createAccess({
        customer_id: form.customerId,
        email: form.email,
        password: form.password,
        phone_number: form.phoneNumber,
      });
      toast.success("Client portal access created");
      setForm({ customerId: "", email: "", password: "", phoneNumber: "" });
      await load();
    } catch (createError) {
      toast.error(parseApiError(createError).message || "Failed to create portal access");
    }
  };

  return (
    <section className="space-y-6">
      <Card>
        <h2 className="text-2xl font-extrabold text-slate-900">Client portal access</h2>
        <p className="mt-1 text-sm text-slate-500">
          Link a customer to email/password and mobile OTP login for the client portal.
        </p>
      </Card>
      <Card>
        <form className="grid gap-3 md:grid-cols-2" onSubmit={onCreate}>
          <div className="space-y-1 md:col-span-2">
            <label className="text-sm font-semibold text-slate-700">Customer</label>
            <select
              className="w-full rounded-2xl border border-slate-200 px-4 py-3 text-sm"
              value={form.customerId}
              onChange={(e) => setForm((prev) => ({ ...prev, customerId: e.target.value }))}
              required
            >
              <option value="">Select customer</option>
              {customers.map((customer) => (
                <option key={customer.id} value={customer.id}>
                  {customer.business_name}
                </option>
              ))}
            </select>
          </div>
          <FormInput
            label="Login email"
            value={form.email}
            onChange={(e) => setForm((prev) => ({ ...prev, email: e.target.value }))}
            required
          />
          <FormInput
            label="Temporary password"
            type="password"
            value={form.password}
            onChange={(e) => setForm((prev) => ({ ...prev, password: e.target.value }))}
            required
          />
          <FormInput
            label="Mobile (for OTP)"
            value={form.phoneNumber}
            onChange={(e) => setForm((prev) => ({ ...prev, phoneNumber: e.target.value }))}
            required
          />
          <div className="md:col-span-2">
            <Button type="submit">Enable portal</Button>
          </div>
        </form>
      </Card>
      <StateView loading={loading} error={error} isEmpty={!records.length} emptyMessage="No portal accounts yet.">
        <Card className="overflow-x-auto p-0">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left">
              <tr>
                <th className="px-4 py-3">Customer</th>
                <th className="px-4 py-3">Email</th>
                <th className="px-4 py-3">Phone</th>
                <th className="px-4 py-3">Active</th>
              </tr>
            </thead>
            <tbody>
              {records.map((row) => (
                <tr key={row.id} className="border-t border-slate-100">
                  <td className="px-4 py-3">{row.customer_name}</td>
                  <td className="px-4 py-3">{row.email}</td>
                  <td className="px-4 py-3">{row.phone_number}</td>
                  <td className="px-4 py-3">{row.is_active ? "Yes" : "No"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      </StateView>
    </section>
  );
};

export default ClientPortalAccessPage;