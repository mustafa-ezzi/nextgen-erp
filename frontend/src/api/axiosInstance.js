import axios from "axios";
import { getViewTenantIds } from "./viewTenants";

const LOCAL_API_BASE_URL = "http://127.0.0.1:8000/api";
const PRODUCTION_API_BASE_URL = "https://backend-production-d32f.up.railway.app/api";

const axiosInstance = axios.create({
  baseURL:
    import.meta.env.VITE_API_BASE_URL ||
    (import.meta.env.DEV ? LOCAL_API_BASE_URL : PRODUCTION_API_BASE_URL),
});

axiosInstance.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  const tenantId = localStorage.getItem("tenantId");
  const selectedTenantIds = getViewTenantIds();

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  const hasRequestTenant =
    Boolean(config.headers?.["x-tenant-id"]) ||
    Boolean(config.headers?.["X-Tenant-Id"]) ||
    Boolean(config.headers?.get?.("x-tenant-id"));
  const hasRequestTenants =
    Boolean(config.headers?.["x-tenant-ids"]) ||
    Boolean(config.headers?.["X-Tenant-Ids"]) ||
    Boolean(config.headers?.get?.("x-tenant-ids"));

  if (tenantId && !hasRequestTenant) {
    config.headers["x-tenant-id"] = tenantId;
  }

  if (selectedTenantIds.length && !hasRequestTenants) {
    config.headers["x-tenant-ids"] = [...new Set(selectedTenantIds)].join(",");
  }

  return config;
});

// Response interceptor to handle 401 (token expired or invalid)
axiosInstance.interceptors.response.use(
  (response) => response,
  (error) => {
    const requestUrl = String(error.config?.url || "");
    const isLoginRequest = requestUrl.includes("/auth/login");
    if (error.response?.status === 401 && !isLoginRequest) {
      // Token expired or invalid - clear storage and redirect to login
      console.warn("Token expired or invalid. Logging out...");
      localStorage.removeItem("token");
      localStorage.removeItem("refreshToken");
      localStorage.removeItem("tenantId");
      localStorage.removeItem("createTenantIds");
      localStorage.removeItem("isTenantChild");
      localStorage.removeItem("uiPermissions");
      localStorage.removeItem("tenantRole");
      localStorage.removeItem("companyRole");
      localStorage.removeItem("isSuperAdmin");
      // Redirect to login page
      window.location.href = "/login";
    }
    return Promise.reject(error);
  }
);

export default axiosInstance;
