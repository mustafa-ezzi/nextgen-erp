import {
  CompanyLetterheadBanner,
  INVOICE_ACCENT,
  INVOICE_ACCENT_SOFT,
  invoiceDownloadFilename,
} from "./InvoicePrintLayout";
import { formatMoney } from "../../utils/format";

export const purchaseOrderDownloadFilename = invoiceDownloadFilename;

const PurchaseOrderPrintLayout = ({ order, company }) => {
  if (!order) return null;
  const lines = order.lines || [];

  return (
    <article
      className="inv-print-sheet mx-auto w-full max-w-[210mm] rounded-2xl border border-slate-200 bg-white p-6 text-slate-800 shadow-sm"
      style={{
        "--inv-accent": INVOICE_ACCENT,
        "--inv-accent-soft": INVOICE_ACCENT_SOFT,
      }}
    >
      <CompanyLetterheadBanner
        companyName={company?.name}
        logoSrc={company?.logoUrl || company?.logo || "/logo.png"}
        address={company?.address}
        phone={company?.phone}
        email={company?.email}
        ntn={company?.ntn}
      />
      <div className="mt-4 flex items-start justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-[color:var(--inv-accent)]">
            Purchase order
          </p>
          <h1 className="text-2xl font-black">{order.order_number}</h1>
          <p className="mt-1 text-sm text-slate-500">Date: {order.date}</p>
        </div>
        <div className="text-right text-sm">
          <p className="font-semibold">{order.supplier?.business_name}</p>
          <p className="text-slate-500">Request: {order.request_number}</p>
          <p className="text-slate-500">Status: {order.status}</p>
        </div>
      </div>
      <table className="mt-6 w-full border-collapse text-sm">
        <thead>
          <tr className="bg-[color:var(--inv-accent-soft)] text-left text-xs uppercase tracking-wide text-slate-600">
            <th className="border border-slate-200 px-2 py-2">Item</th>
            <th className="border border-slate-200 px-2 py-2 text-right">Qty</th>
            <th className="border border-slate-200 px-2 py-2 text-right">Rate</th>
            <th className="border border-slate-200 px-2 py-2 text-right">Amount</th>
          </tr>
        </thead>
        <tbody>
          {lines.map((line) => (
            <tr key={line.id}>
              <td className="border border-slate-200 px-2 py-2">{line.item_name}</td>
              <td className="border border-slate-200 px-2 py-2 text-right">{line.quantity}</td>
              <td className="border border-slate-200 px-2 py-2 text-right">
                {formatMoney(line.rate)}
              </td>
              <td className="border border-slate-200 px-2 py-2 text-right">
                {formatMoney(line.amount)}
              </td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr>
            <td
              colSpan={3}
              className="border border-slate-200 px-2 py-2 text-right font-bold"
            >
              Total
            </td>
            <td className="border border-slate-200 px-2 py-2 text-right font-bold">
              {formatMoney(order.gross_amount)}
            </td>
          </tr>
        </tfoot>
      </table>
      {order.remarks ? (
        <p className="mt-4 text-sm text-slate-600">
          <span className="font-semibold">Remarks:</span> {order.remarks}
        </p>
      ) : null}
    </article>
  );
};

export default PurchaseOrderPrintLayout;