import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import Card from "../../components/ui/Card";
import Button from "../../components/ui/Button";
import hrService from "../../api/services/hrService";
import { formatMoney } from "../../utils/format";

const PrintBar = () => (
  <div className="flex justify-end print:hidden">
    <Button type="button" onClick={() => window.print()}>
      Print slip
    </Button>
  </div>
);

const DetailRow = ({ label, value, strong = false }) => (
  <>
    <dt className="text-slate-500">{label}</dt>
    <dd className={strong ? "font-bold text-slate-900" : "text-slate-800"}>{value}</dd>
  </>
);

const HrSalarySlipPage = () => {
  const { id, lineId } = useParams();
  const [payroll, setPayroll] = useState(null);
  const line = (payroll?.lines || []).find((row) => row.id === lineId);

  useEffect(() => {
    hrService.getPayroll(id).then(setPayroll);
  }, [id]);

  if (!payroll || !line) {
    return <p className="text-sm text-slate-500">Loading salary slip…</p>;
  }

  return (
    <section className="mx-auto max-w-2xl space-y-4 print:max-w-none">
      <PrintBar />
      <Card className="space-y-4 print:border-0 print:shadow-none">
        <header className="border-b border-slate-200 pb-4 text-center">
          <p className="text-xs font-bold uppercase tracking-widest text-slate-500">
            NextGen ERP · Salary slip
          </p>
          <h1 className="mt-1 text-2xl font-extrabold text-slate-900">{line.employee_name}</h1>
          <p className="text-sm text-slate-600">
            {payroll.payroll_number} · {payroll.period_year}-
            {String(payroll.period_month).padStart(2, "0")}
          </p>
        </header>
        <dl className="grid grid-cols-2 gap-3 text-sm">
          <DetailRow label="Employee code" value={line.employee_number} />
          <DetailRow label="Department" value={line.department || "—"} />
          <DetailRow label="Designation" value={line.designation || "—"} />
          <DetailRow label="Paid days" value={line.paid_days} />
          <DetailRow label="Basic salary" value={formatMoney(line.basic_salary)} />
          <DetailRow label="Allowances" value={formatMoney(line.allowances)} />
          <DetailRow label="Deductions" value={formatMoney(line.deductions)} />
          <DetailRow label="Net pay" value={formatMoney(line.net_pay)} strong />
        </dl>
        {line.bank_account_number ? (
          <p className="text-sm text-slate-600">
            Bank: {line.bank_name} · {line.bank_account_number}
          </p>
        ) : null}
      </Card>
    </section>
  );
};

export default HrSalarySlipPage;