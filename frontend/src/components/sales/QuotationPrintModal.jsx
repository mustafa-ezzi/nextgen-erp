import PrintPreviewShell from "../print/PrintPreviewShell";
import QuotationPrintLayout, {
  quotationDownloadFilename,
} from "../print/QuotationPrintLayout";

const QuotationPrintModal = ({ quotation, company, onClose }) => {
  if (!quotation) return null;
  const title = `${quotation.quotation_number} R${quotation.revision_number}`;
  return (
    <PrintPreviewShell
      title={`Print preview · ${title}`}
      documentTitle={quotationDownloadFilename(company?.name, quotation.quotation_number)}
      onClose={onClose}
    >
      <QuotationPrintLayout quotation={quotation} company={company} />
    </PrintPreviewShell>
  );
};

export default QuotationPrintModal;
