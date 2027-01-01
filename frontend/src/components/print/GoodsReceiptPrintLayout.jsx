import {
  INVOICE_ACCENT,
  INVOICE_ACCENT_SOFT,
  invoiceDownloadFilename,
} from "./InvoicePrintLayout";
import LetterheadPrintFrame from "./LetterheadPrintFrame";
import { formatMoney } from "../../utils/format";

export const goodsReceiptDownloadFilename = invoiceDownloadFilename;

const GoodsReceiptPrintLayout = ({ receipt, company }) => {
  if (!receipt) return null;
  const lines = receipt.lines || [];

  return (
    <article
      className="inv-print-sheet mx-auto w-full max-w-[210mm] text-slate-800"
      style={{
        "--inv-accent": INVOICE_ACCENT,
        "--inv-accent-soft": INVOICE_ACCENT_SOFT,
      }}
    >
      <LetterheadPrintFrame company={company}>
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-[color:var(--inv-accent)]">
            Goods receipt note
          </p>
          <h1 className="text-2xl font-black">{receipt.receipt_number}</h1>
          <p className="mt-1 text-sm text-slate-500">Date: {receipt.date}</p>
        </div>
        <div className="text-right text-sm">
          <p className="font-semibold">{receipt.supplier_name}</p>
          <p className="text-slate-500">PO: {receipt.order_number}</p>
          {receipt.invoice_number ? (
            <p className="text-slate-500">Supplier bill: {receipt.invoice_number}</p>
          ) : null}
        </div>
      </div>
      <table className="mt-6 w-full border-collapse text-sm">
        <thead>
          <tr className="bg-[color:var(--inv-accent-soft)] text-left text-xs uppercase tracking-wide text-slate-600">
            <th className="border border-slate-200 px-2 py-2">Item</th>
            <th className="border border-slate-200 px-2 py-2 text-right">Received</th>
            <th className="border border-slate-200 px-2 py-2 text-right">Accepted</th>
            <th className="border border-slate-200 px-2 py-2 text-right">Rejected</th>
            <th className="border border-slate-200 px-2 py-2 text-right">Amount</th>
          </tr>
        </thead>
        <tbody>
          {lines.map((line) => (
            <tr key={line.id}>
              <td className="border border-slate-200 px-2 py-2">{line.item_name}</td>
              <td className="border border-slate-200 px-2 py-2 text-right">
                {line.received_quantity}
              </td>
              <td className="border border-slate-200 px-2 py-2 text-right">
                {line.accepted_quantity}
              </td>
              <td className="border border-slate-200 px-2 py-2 text-right">
                {line.rejected_quantity}
              </td>
              <td className="border border-slate-200 px-2 py-2 text-right">
                {formatMoney(line.amount)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      </LetterheadPrintFrame>
    </article>
  );
};

export default GoodsReceiptPrintLayout;