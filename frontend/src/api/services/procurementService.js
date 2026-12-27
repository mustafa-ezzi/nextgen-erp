import axiosInstance from "../axiosInstance";

const REQUEST_URL = "/purchase/purchase-requests/";
const RFQ_URL = "/purchase/rfqs/";
const ORDER_URL = "/purchase/purchase-orders/";
const RECEIPT_URL = "/purchase/goods-receipts/";

const unwrapList = (payload, page, limit) => {
  const items = payload.data || payload.results || [];
  return {
    data: items,
    total: payload.total || items.length,
    page: payload.page || page,
    limit: payload.limit || limit,
  };
};

class ProcurementService {
  async listRequests({ page = 1, limit = 20, search = "", status = "" } = {}) {
    const response = await axiosInstance.get(REQUEST_URL, {
      params: { page, limit, search, status },
    });
    return unwrapList(response.data, page, limit);
  }

  async getRequest(id) {
    const response = await axiosInstance.get(`${REQUEST_URL}${id}/`);
    return response.data.data || response.data;
  }

  async createRequest(payload) {
    const response = await axiosInstance.post(REQUEST_URL, payload);
    return {
      data: response.data.data,
      message: response.data.message || "Purchase request submitted",
    };
  }

  async approveRequest(id, payload = {}) {
    const response = await axiosInstance.post(`${REQUEST_URL}${id}/approve/`, payload);
    return {
      data: response.data.data,
      message: response.data.message || "Purchase request approved",
    };
  }

  async rejectRequest(id, reason) {
    const response = await axiosInstance.post(`${REQUEST_URL}${id}/reject/`, { reason });
    return {
      data: response.data.data,
      message: response.data.message || "Purchase request rejected",
    };
  }

  async cancelRequest(id) {
    const response = await axiosInstance.post(`${REQUEST_URL}${id}/cancel/`, {});
    return {
      data: response.data.data,
      message: response.data.message || "Purchase request cancelled",
    };
  }

  async getProductOptions(warehouseId, search = "") {
    const response = await axiosInstance.get(`${REQUEST_URL}product-options/`, {
      params: { warehouse_id: warehouseId || "", search },
    });
    return response.data.data || [];
  }

  async listRfqs({ page = 1, limit = 20, search = "" } = {}) {
    const response = await axiosInstance.get(RFQ_URL, {
      params: { page, limit, search },
    });
    return unwrapList(response.data, page, limit);
  }

  async getRfq(id) {
    const response = await axiosInstance.get(`${RFQ_URL}${id}/`);
    return response.data.data || response.data;
  }

  async createRfq(payload) {
    const response = await axiosInstance.post(RFQ_URL, payload);
    return {
      data: response.data.data,
      message: response.data.message || "RFQ created",
    };
  }

  async addQuote(rfqId, payload) {
    const response = await axiosInstance.post(`${RFQ_URL}${rfqId}/quotes/`, payload);
    return {
      data: response.data.data,
      message: response.data.message || "Supplier quote saved",
    };
  }

  async listOrders({ page = 1, limit = 20, search = "", status = "" } = {}) {
    const response = await axiosInstance.get(ORDER_URL, {
      params: { page, limit, search, status },
    });
    return unwrapList(response.data, page, limit);
  }

  async getOrder(id) {
    const response = await axiosInstance.get(`${ORDER_URL}${id}/`);
    return response.data.data || response.data;
  }

  async createOrder(payload) {
    const response = await axiosInstance.post(ORDER_URL, payload);
    return {
      data: response.data.data,
      message: response.data.message || "Purchase order issued",
    };
  }

  async listReceipts({ page = 1, limit = 20, search = "" } = {}) {
    const response = await axiosInstance.get(RECEIPT_URL, {
      params: { page, limit, search },
    });
    return unwrapList(response.data, page, limit);
  }

  async getReceipt(id) {
    const response = await axiosInstance.get(`${RECEIPT_URL}${id}/`);
    return response.data.data || response.data;
  }

  async createReceipt(payload) {
    const response = await axiosInstance.post(RECEIPT_URL, payload);
    return {
      data: response.data.data,
      invoice: response.data.invoice,
      message: response.data.message || "Goods receipt posted",
    };
  }
}

export default new ProcurementService();
