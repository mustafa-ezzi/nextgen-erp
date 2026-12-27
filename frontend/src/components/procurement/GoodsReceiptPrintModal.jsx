import PrintPreviewShell from "../print/PrintPreviewShell";
import GoodsReceiptPrintLayout, {
  goodsReceiptDownloadFilename,
} from "../print/GoodsReceiptPrintLayout";

const GoodsReceiptPrintModal = ({ receipt, company, onClose }) => {
  const title = receipt?.receipt_number || "GRN";
  const filename = goodsReceiptDownloadFilename(company?.name, title);

  return (
    <PrintPreviewShell
      title={`Print preview · ${title}`}
      downloadFilename={filename}
      onClose={onClose}
    >
      <GoodsReceiptPrintLayout receipt={receipt} company={company} />
    </PrintPreviewShell>
  );
};

export default GoodsReceiptPrintModal;