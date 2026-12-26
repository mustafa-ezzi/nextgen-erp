import {
  CompanyLetterheadBanner,
  INVOICE_ACCENT,
  INVOICE_ACCENT_SOFT,
  invoiceDownloadFilename,
} from "./InvoicePrintLayout";
import { formatMoney } from "../../utils/format";

export const quotationDownloadFilename = invoiceDownloadFilename;

const QuotationPrintLayout = ({ quotation, company }) => {
  if (!quotation) return null;
  const lines = quotation.lines || [];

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
            Quotation
          </p>
          <h1 className="text-2xl font-black">
            {quotation.quotation_number} · R{quotation.revision_number}
          </h1>
          <p className="mt-1 text-sm text-slate-500">Status: {quotation.status}</p>
        </div>
        <div className="text-right text-sm">
          <p>Date: {quotation.date}</p>
          {quotation.valid_until ? <p>Valid until: {quotation.valid_until}</p> : null}
        </div>
      </div>
      <div className="mt-4 grid gap-3 rounded-2xl bg-slate-50 p-4 text-sm md:grid-cols-2">
        <div>
          <p className="text-xs font-bold uppercase tracking-wide text-slate-500">Quoted to</p>
          <p className="font-semibold">{quotation.party_name}</p>
          {quotation.customer?.address ? (
            <p className="whitespace-pre-wrap text-slate-600">{quotation.customer.address}</p>
          ) : null}
        </div>
        <div>
          {quotation.enquiry ? (
            <p>
              Enquiry: {quotation.enquiry.enquiry_number} · {quotation.enquiry.title}
            </p>
          ) : null}
          {quotation.sales_order_number ? <p>Sales order: {quotation.sales_order_number}</p> : null}
          {quotation.project_number ? <p>Project: {quotation.project_number}</p> : null}
        </div>
      </div>
      <table className="mt-4 w-full text-sm">
        <thead>
          <tr className="border-b border-slate-200 text-left text-xs uppercase tracking-wide text-slate-500">
            <th className="py-2">Item</th>
            <th className="py-2 text-right">Qty</th>
            <th className="py-2 text-right">Rate</th>
            <th className="py-2 text-right">Amount</th>
          </tr>
        </thead>
        <tbody>
          {lines.map((line) => (
            <tr key={line.id} className="border-b border-slate-100">
              <td className="py-2">{line.product_name || line.description}</td>
              <td className="py-2 text-right">{line.quantity}</td>
              <td className="py-2 text-right">{formatMoney(line.rate)}</td>
              <td className="py-2 text-right">{formatMoney(line.total_amount)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="mt-4 ml-auto w-full max-w-xs space-y-1 text-sm">
        <p className="flex justify-between">
          <span>Gross</span>
          <span>{formatMoney(quotation.gross_amount)}</span>
        </p>
        <p className="flex justify-between">
          <span>Discount</span>
          <span>{formatMoney(quotation.quotation_discount)}</span>
        </p>
        <p className="flex justify-between text-base font-black">
          <span>Net</span>
          <span>{formatMoney(quotation.net_amount)}</span>
        </p>
      </div>
      {quotation.remarks ? (
        <p className="mt-4 whitespace-pre-wrap text-sm text-slate-600">{quotation.remarks}</p>
      ) : null}
      {quotation.terms ? (
        <p className="mt-2 whitespace-pre-wrap text-sm text-slate-600">{quotation.terms}</p>
      ) : null}
    </article>
  );
};

export default QuotationPrintLayout;
