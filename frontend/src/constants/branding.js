export const BRAND_LOGO_MARK = "/branding/logo-mark.jpeg";
export const BRAND_LOGO_BANNER = "/branding/logo-banner.jpeg";
export const BRAND_LOGO_SPLASH = "/branding/logo-splash.jpeg";

export const LETTERHEAD_NEXTGEN = "/letterheads/nextgen.png";
export const LETTERHEAD_AL_ABBAS = "/letterheads/al-abbas.png";

/** Official print letterhead by division / company code. */
export const letterheadSrcForCode = (code) => {
  const normalized = String(code || "").trim().toUpperCase();
  if (normalized === "AL_ABBAS" || normalized.includes("ABBAS")) {
    return LETTERHEAD_AL_ABBAS;
  }
  return LETTERHEAD_NEXTGEN;
};

export const letterheadSrcForCompany = (company) =>
  letterheadSrcForCode(company?.code || company?.tenant_id || "");