import axiosInstance from "../axiosInstance";

const unwrapList = (payload, page, limit) => {
  const items = payload.data || payload.results || [];
  return {
    data: items,
    total: payload.total || items.length,
    page: payload.page || page,
    limit: payload.limit || limit,
  };
};

class InventoryOpsService {
  async listTransfers({ page = 1, limit = 20, search = "" } = {}) {
    const response = await axiosInstance.get("/inventory/stock-transfers/", {
      params: { page, limit, search },
    });
    return unwrapList(response.data, page, limit);
  }

  async createTransfer(payload) {
    const response = await axiosInstance.post("/inventory/stock-transfers/", payload);
    return {
      data: response.data.data,
      message: response.data.message || "Stock transfer posted",
    };
  }

  async listIssues({ page = 1, limit = 20, search = "" } = {}) {
    const response = await axiosInstance.get("/inventory/material-issues/", {
      params: { page, limit, search },
    });
    return unwrapList(response.data, page, limit);
  }

  async createIssue(payload) {
    const response = await axiosInstance.post("/inventory/material-issues/", payload);
    return {
      data: response.data.data,
      message: response.data.message || "Material issue posted",
    };
  }

  async listAdjustments({ page = 1, limit = 20, search = "", status = "" } = {}) {
    const response = await axiosInstance.get("/inventory/stock-adjustments/", {
      params: { page, limit, search, status },
    });
    return unwrapList(response.data, page, limit);
  }

  async createAdjustment(payload) {
    const response = await axiosInstance.post("/inventory/stock-adjustments/", payload);
    return {
      data: response.data.data,
      message: response.data.message || "Stock adjustment submitted",
    };
  }

  async approveAdjustment(id, comment = "") {
    const response = await axiosInstance.post(
      `/inventory/stock-adjustments/${id}/approve/`,
      { comment },
    );
    return {
      data: response.data.data,
      message: response.data.message || "Stock adjustment approved",
    };
  }

  async rejectAdjustment(id, comment = "") {
    const response = await axiosInstance.post(
      `/inventory/stock-adjustments/${id}/reject/`,
      { comment },
    );
    return {
      data: response.data.data,
      message: response.data.message || "Stock adjustment rejected",
    };
  }

  async cancelAdjustment(id) {
    const response = await axiosInstance.post(
      `/inventory/stock-adjustments/${id}/cancel/`,
      {},
    );
    return {
      data: response.data.data,
      message: response.data.message || "Stock adjustment cancelled",
    };
  }

  async listLowStock() {
    const response = await axiosInstance.get("/inventory/low-stock/");
    return response.data.data || [];
  }

  async getStockOnHand({ warehouseId, itemType, itemId }) {
    const response = await axiosInstance.get("/inventory/stock-on-hand/", {
      params: {
        warehouse_id: warehouseId,
        item_type: itemType,
        item_id: itemId,
      },
    });
    return response.data.data || { quantity: "0" };
  }

  async getStockHistory({ itemType, itemId, warehouseId = "" }) {
    const response = await axiosInstance.get("/inventory/stock-history/", {
      params: {
        item_type: itemType,
        item_id: itemId,
        warehouse_id: warehouseId || undefined,
      },
    });
    return response.data.data || {};
  }
}

const inventoryOpsService = new InventoryOpsService();
export default inventoryOpsService;
