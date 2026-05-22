/**
 * FakeProof AI — Axios API Client
 * Centralized HTTP client with JWT interceptors, error handling, and retry logic.
 */

import axios from 'axios';
import toast from 'react-hot-toast';

const BASE_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api/v1';

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// ── Request Interceptor: Attach JWT Token ──────────────────────────────────────
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// ── Response Interceptor: Handle 401 with Token Refresh ───────────────────────
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      const refreshToken = localStorage.getItem('refresh_token');

      if (refreshToken) {
        try {
          const { data } = await axios.post(`${BASE_URL}/auth/refresh`, {
            refresh_token: refreshToken,
          });
          localStorage.setItem('access_token', data.access_token);
          localStorage.setItem('refresh_token', data.refresh_token);
          originalRequest.headers.Authorization = `Bearer ${data.access_token}`;
          return api(originalRequest);
        } catch {
          // Refresh failed — log out
          localStorage.removeItem('access_token');
          localStorage.removeItem('refresh_token');
          window.location.href = '/login';
        }
      } else {
        window.location.href = '/login';
      }
    }

    // Show error toast for non-401 errors
    const message = error.response?.data?.detail
      || error.response?.data?.message
      || error.message
      || 'Something went wrong';

    if (error.response?.status !== 401) {
      toast.error(message);
    }

    return Promise.reject(error);
  }
);

export default api;

// ── Auth API ───────────────────────────────────────────────────────────────────
export const authAPI = {
  login: (email, password) =>
    api.post('/auth/login', new URLSearchParams({ username: email, password }), {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    }),
  register: (data) => api.post('/auth/register', data),
  refresh: (refreshToken) => api.post('/auth/refresh', { refresh_token: refreshToken }),
  me: () => api.get('/auth/me'),
};

// ── Claims API ─────────────────────────────────────────────────────────────────
export const claimsAPI = {
  upload: (formData, onProgress) =>
    api.post('/claims/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (e) => {
        if (onProgress && e.total) {
          onProgress(Math.round((e.loaded * 100) / e.total));
        }
      },
    }),
  list: (params) => api.get('/claims', { params }),
  get: (id) => api.get(`/claims/${id}`),
  delete: (id) => api.delete(`/claims/${id}`),
};

// ── Analysis API ───────────────────────────────────────────────────────────────
export const analysisAPI = {
  get: (claimId) => api.get(`/analysis/${claimId}`),
  history: (params) => api.get('/analysis/history/all', { params }),
  heatmap: (filename) => `${BASE_URL}/analysis/heatmap/${filename}`,
};

// ── Dashboard API ──────────────────────────────────────────────────────────────
export const dashboardAPI = {
  stats: () => api.get('/dashboard/stats'),
  trends: (days = 30) => api.get('/dashboard/trends', { params: { days } }),
  notifications: (unreadOnly = false) =>
    api.get('/dashboard/notifications', { params: { unread_only: unreadOnly } }),
};

// ── Admin API ──────────────────────────────────────────────────────────────────
export const adminAPI = {
  getFlagged: (params) => api.get('/admin/flagged', { params }),
  updateFlag: (claimId, data) => api.patch(`/admin/flagged/${claimId}`, data),
  auditLogs: (params) => api.get('/admin/audit-logs', { params }),
  systemStats: () => api.get('/admin/stats/system'),
};
