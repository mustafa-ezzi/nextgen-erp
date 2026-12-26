import { useEffect, useMemo, useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";
import Card from "../../../components/ui/Card";
import Button from "../../../components/ui/Button";
import FormInput from "../../../components/ui/FormInput";
import salesCrmService from "../../../api/services/salesCrmService";
import customerService from "../../../api/services/customerService";
import warehouseService from "../../../api/services/warehouseService";
import productService from "../../../api/services/productService";
import salesmanService from "../../../api/services/salesmanService";
import { useToast } from "../../../context/ToastContext";
import { parseApiError } from "../../../utils/apiErrors";
import { formatMoney } from "../../../utils/format";

const selectClassName =
  "w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800 outline-none dark:border-slate-700 dark:bg-slate-800/90 dark:text-slate-100";

const emptyLine = () => ({
  productId: "",
  description: "",
  quantity: "1",
  rate: "0",
  discount: "0",
});

const toNumber = (value) => {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : 0;
};

const QuotationFormPage = () => {
  const { id } = useParams();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const toast = useToast();
  const enquiryFromQuery = searchParams.get("enquiry") || "";
  const [customers, setCustomers] = useState([]);
  const [warehouses, setWarehouses] = useState([]);
  const [products, setProducts] = useState([]);
  const [salesmen, setSalesmen] = useState([]);
  const [enquiries, setEnquiries] = useState([]);
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({
    date: new Date().toISOString().slice(0, 10),
    validUntil: "",
    enquiryId: enquiryFromQuery,
    customerId: "",
    warehouseId: "",
    salesmanId: "",
    remarks: "",
    terms: "Prices are valid until the date shown. Payment terms as agreed.",
    discount: "0",
    lines: [emptyLine()],
  });

  useEffect(() => {
    Promise.all([
      customerService.options(),
      warehouseService.options(),
      productService.options(),
      salesmanService.options(),
      salesCrmService.listEnquiries({ page: 1, limit: 100 }),
    ])
      .then(([customerRows, warehouseRows, productRows, salesmanRows, enquiryRows]) => {
        setCustomers(customerRows || []);
        setWarehouses(warehouseRows || []);
        setProducts(productRows || []);
        setSalesmen(salesmanRows || []);
        setEnquiries(enquiryRows.data || []);
      })
      .catch(() => toast.error("Failed to load quotation options"));
  }, [toast]);

  useEffect(() => {
    if (!id) return;
    salesCrmService
      .getQuotation(id)
      .then((quotation) => {
        setForm({
          date: quotation.date,
          validUntil: quotation.valid_until || "",
          enquiryId: quotation.enquiry?.id || "",
          customerId: quotation.customer?.id || "",
          warehouseId: quotation.warehouse?.id || "",
          salesmanId: quotation.salesman?.id || "",
          remarks: quotation.remarks || "",
          terms: quotation.terms || "",
          discount: String(quotation.quotation_discount || 0),
          lines: (quotation.lines || []).map((line) => ({
            productId: line.product_id || "",
            description: line.description || "",
            quantity: String(line.quantity || 1),
            rate: String(line.rate || 0),
            discount: String(line.discount || 0),
          })),
        });
      })
      .catch(() => toast.error("Failed to load quotation"));
  }, [id, toast]);

  useEffect(() => {
    if (!form.enquiryId || id) return;
    const enquiry = enquiries.find((item) => item.id === form.enquiryId);
    if (enquiry?.customer?.id) {
      setForm((current) => ({ ...current, customerId: enquiry.customer.id }));
    }
  }, [form.enquiryId, enquiries, id]);

  const totals = useMemo(() => {
    const gross = form.lines.reduce((sum, line) => {
      const amount = toNumber(line.quantity) * toNumber(line.rate);
      return sum + Math.max(amount - toNumber(line.discount), 0);
    }, 0);
    const net = Math.max(gross - toNumber(form.discount), 0);
    return { gross, net };
  }, [form.lines, form.discount]);

  const updateLine = (index, patch) => {
    setForm((current) => ({
      ...current,
      lines: current.lines.map((line, lineIndex) =>
        lineIndex === index ? { ...line, ...patch } : line,
      ),
    }));
  };

  const submit = async (event) => {
    event.preventDefault();
    setSubmitting(true);
    const payload = {
      date: form.date,
      valid_until: form.validUntil || null,
      enquiry_id: form.enquiryId || null,
      customer_id: form.customerId || null,
      warehouse_id: form.warehouseId || null,
      salesman_id: form.salesmanId || null,
      remarks: form.remarks,
      terms: form.terms,
      quotation_discount: form.discount,
      lines: form.lines.map((line) => ({
        product_id: line.productId || null,
        description: line.description,
        quantity: line.quantity,
        rate: line.rate,
        discount: line.discount,
      })),
    };
    try {
      const response = id
        ? await salesCrmService.updateQuotation(id, payload)
        : await salesCrmService.createQuotation(payload);
      toast.success(response.message);
      navigate(`/sales/quotations/${response.data.id}`);
    } catch (error) {
      toast.error(parseApiError(error).message || "Failed to save quotation");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Card className="space-y-4">
      <div className="flex items-center justify-between gap-3">
        <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">
          {id ? "Edit quotation" : "New quotation"}
        </h2>
        <Button type="button" variant="secondary" onClick={() => navigate("/sales/quotations")}>
          Back
        </Button>
      </div>
      <form className="space-y-4" onSubmit={submit}>
        <div className="grid gap-4 md:grid-cols-3">
          <FormInput
            label="Date"
            type="date"
            required
            value={form.date}
            onChange={(event) => setForm((current) => ({ ...current, date: event.target.value }))}
          />
          <FormInput
            label="Valid until"
            type="date"
            value={form.validUntil}
            onChange={(event) =>
              setForm((current) => ({ ...current, validUntil: event.target.value }))
            }
          />
          <div className="space-y-2">
            <label className="block text-sm font-semibold text-slate-700">Enquiry</label>
            <select
              className={selectClassName}
              value={form.enquiryId}
              onChange={(event) =>
                setForm((current) => ({ ...current, enquiryId: event.target.value }))
              }
            >
              <option value="">No enquiry</option>
              {enquiries.map((enquiry) => (
                <option key={enquiry.id} value={enquiry.id}>
                  {enquiry.enquiry_number} · {enquiry.title}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-2">
            <label className="block text-sm font-semibold text-slate-700">Customer</label>
            <select
              className={selectClassName}
              value={form.customerId}
              onChange={(event) =>
                setForm((current) => ({ ...current, customerId: event.target.value }))
              }
            >
              <option value="">From enquiry / prospect</option>
              {customers.map((customer) => (
                <option key={customer.id} value={customer.id}>
                  {customer.business_name || customer.name}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-2">
            <label className="block text-sm font-semibold text-slate-700">Warehouse</label>
            <select
              className={selectClassName}
              value={form.warehouseId}
              onChange={(event) =>
                setForm((current) => ({ ...current, warehouseId: event.target.value }))
              }
            >
              <option value="">Select later</option>
              {warehouses.map((warehouse) => (
                <option key={warehouse.id} value={warehouse.id}>
                  {warehouse.name}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-2">
            <label className="block text-sm font-semibold text-slate-700">Salesman</label>
            <select
              className={selectClassName}
              value={form.salesmanId}
              onChange={(event) =>
                setForm((current) => ({ ...current, salesmanId: event.target.value }))
              }
            >
              <option value="">None</option>
              {salesmen.map((salesman) => (
                <option key={salesman.id} value={salesman.id}>
                  {salesman.name}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="space-y-3">
          {form.lines.map((line, index) => (
            <div key={index} className="grid gap-3 rounded-2xl border border-slate-200 p-3 md:grid-cols-6">
              <select
                className={selectClassName}
                value={line.productId}
                onChange={(event) => {
                  const product = products.find((item) => item.id === event.target.value);
                  updateLine(index, {
                    productId: event.target.value,
                    description: product?.name || line.description,
                    rate: product?.selling_price != null ? String(product.selling_price) : line.rate,
                  });
                }}
              >
                <option value="">Product</option>
                {products.map((product) => (
                  <option key={product.id} value={product.id}>
                    {product.name}
                  </option>
                ))}
              </select>
              <FormInput
                placeholder="Description"
                value={line.description}
                onChange={(event) => updateLine(index, { description: event.target.value })}
              />
              <FormInput
                placeholder="Qty"
                value={line.quantity}
                onChange={(event) => updateLine(index, { quantity: event.target.value })}
              />
              <FormInput
                placeholder="Rate"
                value={line.rate}
                onChange={(event) => updateLine(index, { rate: event.target.value })}
              />
              <FormInput
                placeholder="Discount"
                value={line.discount}
                onChange={(event) => updateLine(index, { discount: event.target.value })}
              />
              <Button
                type="button"
                variant="secondary"
                onClick={() =>
                  setForm((current) => ({
                    ...current,
                    lines: current.lines.filter((_, lineIndex) => lineIndex !== index),
                  }))
                }
              >
                Remove
              </Button>
            </div>
          ))}
          <Button
            type="button"
            variant="secondary"
            onClick={() =>
              setForm((current) => ({ ...current, lines: [...current.lines, emptyLine()] }))
            }
          >
            Add line
          </Button>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <FormInput
            label="Remarks"
            as="textarea"
            rows={3}
            value={form.remarks}
            onChange={(event) => setForm((current) => ({ ...current, remarks: event.target.value }))}
          />
          <FormInput
            label="Terms"
            as="textarea"
            rows={3}
            value={form.terms}
            onChange={(event) => setForm((current) => ({ ...current, terms: event.target.value }))}
          />
          <FormInput
            label="Quotation discount"
            value={form.discount}
            onChange={(event) =>
              setForm((current) => ({ ...current, discount: event.target.value }))
            }
          />
          <div className="rounded-2xl bg-slate-50 p-4 text-sm">
            <p>Gross: {formatMoney(totals.gross)}</p>
            <p className="mt-1 font-bold">Net: {formatMoney(totals.net)}</p>
          </div>
        </div>
        <Button type="submit" disabled={submitting}>
          {submitting ? "Saving..." : "Save quotation"}
        </Button>
      </form>
    </Card>
  );
};

export default QuotationFormPage;
