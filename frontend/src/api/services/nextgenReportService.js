import axiosInstance from "../axiosInstance";

const base = "/reports";

class NextgenReportService {
  async projectProfitability(params = {}) {
    const response = await axiosInstance.get(`${base}/project-profitability/`, { params });
    return response.data.data || response.data;
  }

  async procurementPipeline() {
    const response = await axiosInstance.get(`${base}/procurement-pipeline/`);
    return response.data.data || response.data;
  }

  async payrollSummary(params = {}) {
    const response = await axiosInstance.get(`${base}/payroll-summary/`, { params });
    return response.data.data || response.data;
  }

  async approvalsAudit(params = {}) {
    const response = await axiosInstance.get(`${base}/approvals-audit/`, { params });
    return response.data.data || response.data;
  }

  async consolidatedPack(params = {}) {
    const response = await axiosInstance.get(`${base}/consolidated-pack/`, { params });
    return response.data.data || response.data;
  }
}

export default new NextgenReportService();