import axiosInstance from "../axiosInstance";

const REQUEST_URL = "/accounts/payment-requests/";
const VOUCHER_URL = "/accounts/payment-vouchers/";

const accountLabel = (account) =>
  account ? `${account.code} - ${account.name}` : "";

const mapRequest = (item) => ({
  ...item,
  bankLabel: accountLabel(item.bank_account),
  expenseLabel: accountLabel(item.expense_account),
  bankAccountId: item.bank_account?.id || item.bank_account_id || "",
  expenseAccountId: item.expense_account?.id || item.expense_account_id || "",
});

const mapVoucher = (item) => ({
  ...item,
  bankLabel: accountLabel(item.bank_account),
  expenseLabel: accountLabel(item.expense_account),
});

const unwrap = (payload) => payload?.data || payload;

class PaymentRequestService {
  async list({ page = 1, limit = 20, search = "", ordering = "", status = "" }) {
    const response = await axiosInstance.get(REQUEST_URL, {
      params: { page, limit, search, ordering, status },
    });
    const items = response.data.data || response.data.results || [];
    return {
      data: items.map(mapRequest),
      total: response.data.total || 0,
      page: response.data.page || page,
      limit: response.data.limit || limit,
    };
  }

  async getById(id) {
    const response = await axiosInstance.get(`${REQUEST_URL}${id}/`);
    return mapRequest(unwrap(response.data));
  }

  async create(payload) {
    const response = await axiosInstance.post(REQUEST_URL, payload);
    return {
      data: mapRequest(unwrap(response.data)),
      message: response.data.message || "Payment request submitted",
    };
  }

  async approve(id, payload = {}) {
    const response = await axiosInstance.post(`${REQUEST_URL}${id}/approve/`, payload);
    return {
      data: mapRequest(unwrap(response.data)),
      voucher: response.data.voucher ? mapVoucher(response.data.voucher) : null,
      message: response.data.message || "Payment approved",
    };
  }

  async reject(id, reason) {
    const response = await axiosInstance.post(`${REQUEST_URL}${id}/reject/`, {
      reason,
    });
    return {
      data: mapRequest(unwrap(response.data)),
      message: response.data.message || "Payment request rejected",
    };
  }

  async cancel(id) {
    const response = await axiosInstance.post(`${REQUEST_URL}${id}/cancel/`, {});
    return {
      data: mapRequest(unwrap(response.data)),
      message: response.data.message || "Payment request cancelled",
    };
  }

  async listVouchers({ page = 1, limit = 20, search = "", ordering = "" }) {
    const response = await axiosInstance.get(VOUCHER_URL, {
      params: { page, limit, search, ordering },
    });
    const items = response.data.data || response.data.results || [];
    return {
      data: items.map(mapVoucher),
      total: response.data.total || 0,
      page: response.data.page || page,
      limit: response.data.limit || limit,
    };
  }

  async getVoucher(id) {
    const response = await axiosInstance.get(`${VOUCHER_URL}${id}/`);
    return mapVoucher(unwrap(response.data));
  }
}

export default new PaymentRequestService();
