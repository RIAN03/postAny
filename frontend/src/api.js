import axios from 'axios';

const API_BASE = 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE,
  headers: { 'Content-Type': 'application/json' },
});

// Auth
export const googleLogin = (idToken) =>
  api.post('/auth/google', { id_token: idToken });

// Platforms
export const getAvailablePlatforms = () => api.get('/platforms/available');
export const getConnectedPlatforms = () => api.get('/platforms/connected');
export const connectPlatform = (data) => api.post('/platforms/connect', data);
export const disconnectPlatform = (platform) => api.delete(`/platforms/disconnect/${platform}`);

// Campaigns
export const createCampaign = (data) => api.post('/campaigns/', data);
export const getCampaigns = () => api.get('/campaigns/');
export const getCampaign = (id) => api.get(`/campaigns/${id}`);
export const getCampaignPosts = (id) => api.get(`/campaigns/${id}/posts`);
export const startCampaign = (id) => api.post(`/campaigns/${id}/start`);
export const cancelCampaign = (id) => api.post(`/campaigns/${id}/cancel`);
export const deleteAllPosts = (id) => api.post(`/campaigns/${id}/delete-posts`);
export const previewDistribution = (count) => api.get(`/campaigns/preview/distribution?target_count=${count}`);

// Health
export const healthCheck = () => api.get('/health');

export default api;
