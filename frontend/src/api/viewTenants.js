const uniqueCodes = (codes) => [
  ...new Set((codes || []).map((item) => String(item || "").trim()).filter(Boolean)),
];

/** All dimension codes the signed-in user is allowed to access. */
export const codesFromDimensions = (dimensions, fallbackTenantId = "") => {
  const codes = uniqueCodes((dimensions || []).map((item) => item?.code));
  if (codes.length) return codes;
  return fallbackTenantId ? [fallbackTenantId] : [];
};

const readStoredCreateTenantIds = () => {
  try {
    const parsed = JSON.parse(localStorage.getItem("createTenantIds") || "[]");
    return uniqueCodes(parsed);
  } catch {
    return [];
  }
};

/** Keep a saved division selection when it is still allowed; otherwise view every allowed division. */
export const resolveViewTenantIds = (
  dimensions,
  fallbackTenantId = "",
  storedIds = readStoredCreateTenantIds(),
) => {
  const allowed = codesFromDimensions(dimensions, fallbackTenantId);
  const selected = uniqueCodes(storedIds).filter((code) => allowed.includes(code));
  if (selected.length) return selected;
  return allowed;
};

export const getViewTenantIds = () => {
  try {
    const parsed = JSON.parse(localStorage.getItem("allowedDimensions") || "[]");
    return resolveViewTenantIds(
      parsed,
      localStorage.getItem("tenantId") || "",
    );
  } catch {
    const tenantId = localStorage.getItem("tenantId") || "";
    return tenantId ? [tenantId] : [];
  }
};
