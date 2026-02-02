import axios from 'axios';

const API_BASE = '/api';

const api = axios.create({
  baseURL: API_BASE,
  timeout: 600000, // 10 minute timeout for renders
});

export const apiService = {
  // Health check
  async healthCheck() {
    const response = await api.get('/health');
    return response.data;
  },

  // Get presets
  async getPresets() {
    const response = await api.get('/presets');
    return response.data;
  },

  // Upload image
  async uploadImage(file) {
    const formData = new FormData();
    formData.append('file', file);
    const response = await api.post('/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  },

  // Start render
  async startRender(options) {
    const formData = new FormData();
    Object.entries(options).forEach(([key, value]) => {
      if (value !== null && value !== undefined) {
        formData.append(key, value);
      }
    });
    const response = await api.post('/render', formData);
    return response.data;
  },

  // Get render status
  async getRenderStatus(jobId) {
    const response = await api.get(`/render/${jobId}`);
    return response.data;
  },

  // Get download URL
  getDownloadUrl(jobId) {
    return `${API_BASE}/render/${jobId}/download`;
  },

  // Get uploaded image URL
  getUploadUrl(filename) {
    return `${API_BASE}/uploads/${filename}`;
  },

  // Get rendered image URL
  getRenderUrl(filename) {
    return `${API_BASE}/renders/${filename}`;
  },

  // Remove background only
  async removeBackground(file) {
    const formData = new FormData();
    formData.append('file', file);
    const response = await api.post('/rembg', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  },

  // Delete job
  async deleteJob(jobId) {
    const response = await api.delete(`/jobs/${jobId}`);
    return response.data;
  },

  // List all jobs
  async listJobs() {
    const response = await api.get('/jobs');
    return response.data;
  },
};

export default apiService;
