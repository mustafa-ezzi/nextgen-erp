import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import Card from "../../../components/ui/Card";
import Button from "../../../components/ui/Button";
import FormInput from "../../../components/ui/FormInput";
import salesCrmService from "../../../api/services/salesCrmService";
import customerService from "../../../api/services/customerService";
import { useToast } from "../../../context/ToastContext";
import { parseApiError } from "../../../utils/apiErrors";

const selectClassName =
  "w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800 outline-none dark:border-slate-700 dark:bg-slate-800/90 dark:text-slate-100";

const CreateEnquiryPage = () => {
  const navigate = useNavigate();
  const toast = useToast();
  const [customers, setCustomers] = useState([]);
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({
    date: new Date().toISOString().slice(0, 10),
    title: "",
    customerId: "",
    prospectName: "",
    prospectBusinessName: "",
    prospectPhone: "",
    prospectEmail: "",
    prospectAddress: "",
    source: "",
    remarks: "",
  });

  useEffect(() => {
    customerService
      .options()
      .then((rows) => setCustomers(rows || []))
      .catch(() => toast.error("Failed to load customers"));
  }, [toast]);

  const update = (key, value) => setForm((current) => ({ ...current, [key]: value }));

  const submit = async (event) => {
    event.preventDefault();
    setSubmitting(true);
    try {
      const response = await salesCrmService.createEnquiry({
        date: form.date,
        title: form.title,
        customer_id: form.customerId || null,
        prospect_name: form.prospectName,
        prospect_business_name: form.prospectBusinessName,
        prospect_phone: form.prospectPhone,
        prospect_email: form.prospectEmail,
        prospect_address: form.prospectAddress,
        source: form.source,
        remarks: form.remarks,
      });
      toast.success(response.message);
      navigate("/sales/enquiries");
    } catch (error) {
      toast.error(parseApiError(error).message || "Failed to create enquiry");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Card className="space-y-4">
      <div className="flex items-center justify-between gap-3">
        <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">New enquiry</h2>
        <Button type="button" variant="secondary" onClick={() => navigate("/sales/enquiries")}>
          Back
        </Button>
      </div>
      <form className="grid gap-4 md:grid-cols-2" onSubmit={submit}>
        <FormInput
          label="Date"
          type="date"
          required
          value={form.date}
          onChange={(event) => update("date", event.target.value)}
        />
        <FormInput
          label="Title"
          required
          value={form.title}
          onChange={(event) => update("title", event.target.value)}
        />
        <div className="space-y-2">
          <label className="block text-sm font-semibold text-slate-700">Customer</label>
          <select
            className={selectClassName}
            value={form.customerId}
            onChange={(event) => update("customerId", event.target.value)}
          >
            <option value="">Prospect / new party</option>
            {customers.map((customer) => (
              <option key={customer.id} value={customer.id}>
                {customer.business_name || customer.name}
              </option>
            ))}
          </select>
        </div>
        <FormInput
          label="Source"
          value={form.source}
          onChange={(event) => update("source", event.target.value)}
        />
        {!form.customerId ? (
          <>
            <FormInput
              label="Prospect name"
              value={form.prospectName}
              onChange={(event) => update("prospectName", event.target.value)}
            />
            <FormInput
              label="Prospect business"
              value={form.prospectBusinessName}
              onChange={(event) => update("prospectBusinessName", event.target.value)}
            />
            <FormInput
              label="Phone"
              value={form.prospectPhone}
              onChange={(event) => update("prospectPhone", event.target.value)}
            />
            <FormInput
              label="Email"
              value={form.prospectEmail}
              onChange={(event) => update("prospectEmail", event.target.value)}
            />
            <FormInput
              label="Address"
              as="textarea"
              rows={3}
              value={form.prospectAddress}
              onChange={(event) => update("prospectAddress", event.target.value)}
            />
          </>
        ) : null}
        <FormInput
          label="Remarks"
          as="textarea"
          rows={3}
          value={form.remarks}
          onChange={(event) => update("remarks", event.target.value)}
        />
        <div className="md:col-span-2">
          <Button type="submit" disabled={submitting}>
            {submitting ? "Saving..." : "Save enquiry"}
          </Button>
        </div>
      </form>
    </Card>
  );
};

export default CreateEnquiryPage;
