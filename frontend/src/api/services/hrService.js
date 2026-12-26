import axiosInstance from "../axiosInstance";

const BASE = "/hr/";

const listResponse = (response, page) => {
  const items = response.data.data || response.data.results || [];
  return {
    data: items,
    total: response.data.total || 0,
    page: response.data.page || page,
    limit: response.data.limit || 20,
  };
};

class HrService {
  async listEmployees(params) {
    const response = await axiosInstance.get(`${BASE}employees/`, { params });
    return listResponse(response, params?.page || 1);
  }

  async getEmployee(id) {
    const response = await axiosInstance.get(`${BASE}employees/${id}/`);
    return response.data.data || response.data;
  }

  async createEmployee(payload) {
    const response = await axiosInstance.post(`${BASE}employees/`, payload);
    return response.data.data || response.data;
  }

  async updateEmployee(id, payload) {
    const response = await axiosInstance.patch(`${BASE}employees/${id}/`, payload);
    return response.data.data || response.data;
  }

  async linkUserOptions() {
    const response = await axiosInstance.get(`${BASE}employees/link-user-options/`);
    return response.data.data || response.data;
  }

  async listAttendance(params) {
    const response = await axiosInstance.get(`${BASE}attendance/`, { params });
    return listResponse(response, params?.page || 1);
  }

  async saveAttendance(payload) {
    if (payload.id) {
      const response = await axiosInstance.patch(
        `${BASE}attendance/${payload.id}/`,
        payload,
      );
      return response.data.data || response.data;
    }
    const response = await axiosInstance.post(`${BASE}attendance/`, payload);
    return response.data.data || response.data;
  }

  async listLeave(params) {
    const response = await axiosInstance.get(`${BASE}leave-requests/`, { params });
    return listResponse(response, params?.page || 1);
  }

  async createLeave(payload) {
    const response = await axiosInstance.post(`${BASE}leave-requests/`, payload);
    return response.data.data || response.data;
  }

  async approveLeave(id, decisionRemarks = "") {
    const response = await axiosInstance.post(`${BASE}leave-requests/${id}/approve/`, {
      decision_remarks: decisionRemarks,
    });
    return response.data.data || response.data;
  }

  async rejectLeave(id, decisionRemarks = "") {
    const response = await axiosInstance.post(`${BASE}leave-requests/${id}/reject/`, {
      decision_remarks: decisionRemarks,
    });
    return response.data.data || response.data;
  }

  async cancelLeave(id) {
    const response = await axiosInstance.post(`${BASE}leave-requests/${id}/cancel/`);
    return response.data.data || response.data;
  }

  async listPayrolls(params) {
    const response = await axiosInstance.get(`${BASE}payrolls/`, { params });
    return listResponse(response, params?.page || 1);
  }

  async getPayroll(id) {
    const response = await axiosInstance.get(`${BASE}payrolls/${id}/`);
    return response.data.data || response.data;
  }

  async createPayroll(payload) {
    const response = await axiosInstance.post(`${BASE}payrolls/`, payload);
    return response.data.data || response.data;
  }

  async rebuildPayroll(id) {
    const response = await axiosInstance.post(`${BASE}payrolls/${id}/rebuild/`);
    return response.data.data || response.data;
  }

  async postPayroll(id) {
    const response = await axiosInstance.post(`${BASE}payrolls/${id}/post_payroll/`);
    return response.data.data || response.data;
  }

  async unpostPayroll(id) {
    const response = await axiosInstance.post(`${BASE}payrolls/${id}/unpost/`);
    return response.data.data || response.data;
  }
}

export default new HrService();