import axiosInstance from "../axiosInstance";

const ENQUIRY_URL = "/sales/enquiries/";
const QUOTATION_URL = "/sales/quotations/";

const unwrapList = (payload, page, limit) => {
  const items = payload.data || payload.results || [];
  return {
    data: items,
    total: payload.total || items.length,
    page: payload.page || page,
    limit: payload.limit || limit,
  };
};

class SalesCrmService {
  async listEnquiries({ page = 1, limit = 20, search = "", status = "" } = {}) {
    const response = await axiosInstance.get(ENQUIRY_URL, {
      params: { page, limit, search, status },
    });
    return unwrapList(response.data, page, limit);
  }

  async getEnquiry(id) {
    const response = await axiosInstance.get(`${ENQUIRY_URL}${id}/`);
    return response.data.data || response.data;
  }

  async createEnquiry(payload) {
    const response = await axiosInstance.post(ENQUIRY_URL, payload);
    return {
      data: response.data.data,
      message: response.data.message || "Enquiry created",
    };
  }

  async updateEnquiry(id, payload) {
    const response = await axiosInstance.put(`${ENQUIRY_URL}${id}/`, payload);
    return {
      data: response.data.data || response.data,
      message: response.data.message || "Enquiry updated",
    };
  }

  async loseEnquiry(id) {
    const response = await axiosInstance.post(`${ENQUIRY_URL}${id}/lose/`, {});
    return {
      data: response.data.data,
      message: response.data.message || "Enquiry marked lost",
    };
  }

  async cancelEnquiry(id) {
    const response = await axiosInstance.post(`${ENQUIRY_URL}${id}/cancel/`, {});
    return {
      data: response.data.data,
      message: response.data.message || "Enquiry cancelled",
    };
  }

  async listQuotations({
    page = 1,
    limit = 20,
    search = "",
    status = "",
    enquiryId = "",
  } = {}) {
    const response = await axiosInstance.get(QUOTATION_URL, {
      params: { page, limit, search, status, enquiry_id: enquiryId },
    });
    return unwrapList(response.data, page, limit);
  }

  async getQuotation(id) {
    const response = await axiosInstance.get(`${QUOTATION_URL}${id}/`);
    return response.data.data || response.data;
  }

  async createQuotation(payload) {
    const response = await axiosInstance.post(QUOTATION_URL, payload);
    return {
      data: response.data.data,
      message: response.data.message || "Quotation created",
    };
  }

  async updateQuotation(id, payload) {
    const response = await axiosInstance.put(`${QUOTATION_URL}${id}/`, payload);
    return {
      data: response.data.data,
      message: response.data.message || "Quotation updated",
    };
  }

  async submitQuotation(id) {
    const response = await axiosInstance.post(`${QUOTATION_URL}${id}/submit/`, {});
    return {
      data: response.data.data,
      message: response.data.message || "Quotation submitted",
    };
  }

  async negotiateQuotation(id, payload) {
    const response = await axiosInstance.post(
      `${QUOTATION_URL}${id}/negotiate/`,
      payload,
    );
    return {
      data: response.data.data,
      message: response.data.message || "Negotiation note added",
    };
  }

  async reviseQuotation(id) {
    const response = await axiosInstance.post(`${QUOTATION_URL}${id}/revise/`, {});
    return {
      data: response.data.data,
      message: response.data.message || "Quotation revised",
    };
  }

  async approveQuotation(id, comment = "") {
    const response = await axiosInstance.post(`${QUOTATION_URL}${id}/approve/`, {
      comment,
    });
    return {
      data: response.data.data,
      message: response.data.message || "Quotation approved",
    };
  }

  async rejectQuotation(id, reason) {
    const response = await axiosInstance.post(`${QUOTATION_URL}${id}/reject/`, {
      reason,
    });
    return {
      data: response.data.data,
      message: response.data.message || "Quotation rejected",
    };
  }

  async convertQuotation(id, warehouseId) {
    const response = await axiosInstance.post(`${QUOTATION_URL}${id}/convert/`, {
      warehouse_id: warehouseId || null,
    });
    return {
      data: response.data.data,
      message: response.data.message || "Sales order created",
    };
  }

  async createProject(id) {
    const response = await axiosInstance.post(
      `${QUOTATION_URL}${id}/create-project/`,
      {},
    );
    return {
      data: response.data.data,
      message: response.data.message || "Project created",
    };
  }
}

const salesCrmService = new SalesCrmService();
export default salesCrmService;
