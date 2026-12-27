import axiosInstance from "../axiosInstance";

const BASE = "/portal";

const unwrapList = (response, page, limit) => {
  const payload = response.data;
  const items = payload?.data || payload?.results || [];
  return {
    data: items,
    total: payload?.total || items.length,
    page: payload?.page || page,
    limit: payload?.limit || limit,
  };
};

const portalService = {
  async login({ email, password }) {
    const response = await axiosInstance.post(`${BASE}/auth/login/`, { email, password });
    return response.data;
  },

  async requestOtp(phoneNumber) {
    const response = await axiosInstance.post(`${BASE}/auth/otp/request/`, {
      phone_number: phoneNumber,
    });
    return response.data;
  },

  async verifyOtp(phoneNumber, code) {
    const response = await axiosInstance.post(`${BASE}/auth/otp/verify/`, {
      phone_number: phoneNumber,
      code,
    });
    return response.data;
  },

  async me() {
    const response = await axiosInstance.get(`${BASE}/me/`);
    return response.data;
  },

  async listProjects({ page = 1, limit = 20, search = "" } = {}) {
    const response = await axiosInstance.get(`${BASE}/projects/`, {
      params: { page, limit, search },
    });
    return unwrapList(response, page, limit);
  },

  async getProject(id) {
    const response = await axiosInstance.get(`${BASE}/projects/${id}/`);
    return response.data?.data || response.data;
  },

  async listQuotations({ page = 1, limit = 20, search = "" } = {}) {
    const response = await axiosInstance.get(`${BASE}/quotations/`, {
      params: { page, limit, search },
    });
    return unwrapList(response, page, limit);
  },

  async getQuotation(id) {
    const response = await axiosInstance.get(`${BASE}/quotations/${id}/`);
    return response.data?.data || response.data;
  },

  async listDocuments({ page = 1, limit = 50 } = {}) {
    const response = await axiosInstance.get(`${BASE}/documents/`, {
      params: { page, limit },
    });
    return unwrapList(response, page, limit);
  },

  async listNotifications({ page = 1, limit = 50 } = {}) {
    const response = await axiosInstance.get(`${BASE}/notifications/`, {
      params: { page, limit },
    });
    return unwrapList(response, page, limit);
  },

  async markNotificationRead(id) {
    const response = await axiosInstance.post(`${BASE}/notifications/${id}/read/`);
    return response.data;
  },

  async markAllNotificationsRead() {
    const response = await axiosInstance.post(`${BASE}/notifications/read-all/`);
    return response.data;
  },

  async listAccess({ page = 1, limit = 20, search = "" } = {}) {
    const response = await axiosInstance.get(`${BASE}/access/`, {
      params: { page, limit, search },
    });
    return unwrapList(response, page, limit);
  },

  async createAccess(payload) {
    const response = await axiosInstance.post(`${BASE}/access/`, payload);
    return response.data?.data || response.data;
  },

  async updateAccess(id, payload) {
    const response = await axiosInstance.patch(`${BASE}/access/${id}/`, payload);
    return response.data?.data || response.data;
  },

  async createStaffDocument(payload) {
    const response = await axiosInstance.post(`${BASE}/staff/documents/`, payload);
    return response.data?.data || response.data;
  },
};

export default portalService;