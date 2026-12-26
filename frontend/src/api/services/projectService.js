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

class ProjectService {
  async list({ page = 1, limit = 20, search = "", status = "" } = {}) {
    const response = await axiosInstance.get("/projects/projects/", {
      params: { page, limit, search, status },
    });
    return unwrapList(response.data, page, limit);
  }

  async options() {
    const response = await axiosInstance.get("/projects/projects/options/");
    return response.data || [];
  }

  async lookups(kind) {
    const response = await axiosInstance.get("/projects/lookups/", {
      params: { kind },
    });
    return response.data || [];
  }

  async getById(id) {
    const response = await axiosInstance.get(`/projects/projects/${id}/`);
    return response.data.data;
  }

  async create(payload) {
    const response = await axiosInstance.post("/projects/projects/", payload);
    return {
      data: response.data.data,
      message: response.data.message || "Project created",
    };
  }

  async update(id, payload) {
    const response = await axiosInstance.patch(`/projects/projects/${id}/`, payload);
    return {
      data: response.data.data,
      message: response.data.message || "Project updated",
    };
  }

  async addExpense(id, payload) {
    const response = await axiosInstance.post(
      `/projects/projects/${id}/expenses/`,
      payload,
    );
    return {
      data: response.data.data,
      message: response.data.message || "Project expense saved",
    };
  }

  async addUpdate(id, payload) {
    const response = await axiosInstance.post(
      `/projects/projects/${id}/updates/`,
      payload,
    );
    return {
      data: response.data.data,
      message: response.data.message || "Daily update saved",
    };
  }

  async addPhoto(id, payload) {
    const response = await axiosInstance.post(
      `/projects/projects/${id}/photos/`,
      payload,
    );
    return {
      data: response.data.data,
      message: response.data.message || "Photo uploaded",
    };
  }

  async addStage(id, payload) {
    const response = await axiosInstance.post(
      `/projects/projects/${id}/stages/`,
      payload,
    );
    return {
      data: response.data.data,
      message: response.data.message || "Stage saved",
    };
  }

  async addBudgetLine(id, payload) {
    const response = await axiosInstance.post(
      `/projects/projects/${id}/budget-lines/`,
      payload,
    );
    return {
      data: response.data.data,
      message: response.data.message || "Budget line saved",
    };
  }

  async addTeamMember(id, payload) {
    const response = await axiosInstance.post(
      `/projects/projects/${id}/team/`,
      payload,
    );
    return {
      data: response.data.data,
      message: response.data.message || "Team member saved",
    };
  }
}

const projectService = new ProjectService();
export default projectService;
