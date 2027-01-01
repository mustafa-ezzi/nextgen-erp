import { letterheadSrcForCompany } from "../../constants/branding";

/**
 * Full A4 sheet with division letterhead as background; body sits in the printable safe area.
 */
const LetterheadPrintFrame = ({
  company,
  children,
  className = "",
  contentClassName = "",
}) => {
  const letterheadSrc = letterheadSrcForCompany(company);

  return (
    <div
      className={`letterhead-print-frame relative mx-auto min-h-[297mm] w-full max-w-[210mm] bg-white text-slate-800 print:max-w-none ${className}`}
    >
      <img
        src={letterheadSrc}
        alt=""
        className="pointer-events-none absolute inset-0 h-full w-full object-cover object-top print:object-cover print:object-top"
        style={{ WebkitPrintColorAdjust: "exact", printColorAdjust: "exact" }}
      />
      <div
        className={`relative z-10 px-[12mm] pb-[16mm] pt-[44mm] print:px-[12mm] print:pb-[16mm] print:pt-[44mm] ${contentClassName}`}
      >
        {children}
      </div>
    </div>
  );
};

export default LetterheadPrintFrame;