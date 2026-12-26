import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import paymentRequestService from "../../api/services/paymentRequestService";
import { formatDecimal } from "../../utils/format";
import { parseApiError } from "../../utils/apiErrors";
import { useToast } from "../../context/ToastContext";

const PaymentVoucherDetailPage = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const toast = useToast();
  const [voucher, setVoucher] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const data = await paymentRequestService.getVoucher(id);
        if (!cancelled) setVoucher(data);
      } catch (loadError) {
        if (!cancelled) {
          const message = parseApiError(loadError).message || "Failed to load voucher";
          setError(message);
          toast.error(message);
        }
      }
    };
    load();
    return () => {
      cancelled = true;
    };
  }, [id, toast]);

  if (error) {
    return <Card className="text-sm text-rose-700">{error}</Card>;
  }
  if (!voucher) {
    return <Card className="text-sm text-slate-500">Loading voucher...</Card>;
  }

  return (
    <Card className="space-y-5 print:shadow-none">
      <div className="flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#D4AF37]">
            NextGen ERP
          </p>
          <h2 className="text-2xl font-bold text-slate-900 dark:text-slate-100">
            Payment voucher {voucher.voucher_number}
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            {voucher.dimension_name} · issued against {voucher.request_number}
          </p>
        </div>
        <div className="flex gap-2 print:hidden">
          <Button variant="secondary" onClick={() => window.print()}>
            Print
          </Button>
          <Button variant="secondary" onClick={() => navigate("/payments/vouchers")}>
            Back
          </Button>
        </div>
      </div>
      <dl className="grid gap-4 md:grid-cols-2">
        <div>
          <dt className="text-xs uppercase tracking-wide text-slate-500">Date</dt>
          <dd className="font-semibold">{voucher.date}</dd>
        </div>
        <div>
          <dt className="text-xs uppercase tracking-wide text-slate-500">Amount</dt>
          <dd className="font-semibold">{formatDecimal(voucher.amount)}</dd>
        </div>
        <div>
          <dt className="text-xs uppercase tracking-wide text-slate-500">Payee</dt>
          <dd className="font-semibold">{voucher.payee_name}</dd>
        </div>
        <div>
          <dt className="text-xs uppercase tracking-wide text-slate-500">Requested by</dt>
          <dd className="font-semibold">{voucher.requested_by_name || "—"}</dd>
        </div>
        <div>
          <dt className="text-xs uppercase tracking-wide text-slate-500">Expense account</dt>
          <dd className="font-semibold">{voucher.expenseLabel}</dd>
        </div>
        <div>
          <dt className="text-xs uppercase tracking-wide text-slate-500">Paid from</dt>
          <dd className="font-semibold">{voucher.bankLabel}</dd>
        </div>
        <div className="md:col-span-2">
          <dt className="text-xs uppercase tracking-wide text-slate-500">Purpose</dt>
          <dd className="font-semibold">{voucher.purpose}</dd>
        </div>
        <div>
          <dt className="text-xs uppercase tracking-wide text-slate-500">Approved by</dt>
          <dd className="font-semibold">{voucher.issued_by_name || "—"}</dd>
        </div>
      </dl>
    </Card>
  );
};

export default PaymentVoucherDetailPage;
