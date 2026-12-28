import axiosInstance from "../axiosInstance";

class GoLiveService {
  async readiness() {
    const response = await axiosInstance.get("/go-live/readiness/");
    return response.data.data || response.data;
  }
}

export default new GoLiveService();