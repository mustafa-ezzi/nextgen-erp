import PrintPreviewShell from "../print/PrintPreviewShell";
import PurchaseOrderPrintLayout, {
  purchaseOrderDownloadFilename,
} from "../print/PurchaseOrderPrintLayout";

const PurchaseOrderPrintModal = ({ order, company, onClose }) => {
  const title = order?.order_number || "PO";
  const filename = purchaseOrderDownloadFilename(company?.name, title);

  return (
    <PrintPreviewShell
      title={`Print preview · ${title}`}
      downloadFilename={filename}
      onClose={onClose}
    >
      <PurchaseOrderPrintLayout order={order} company={company} />
    </PrintPreviewShell>
  );
};

export default PurchaseOrderPrintModal;