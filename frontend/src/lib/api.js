import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export const api = axios.create({
  baseURL: API,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Inventory API
export const inventoryApi = {
  getAll: (params = {}) => api.get('/inventory', { params }),
  getCount: (params = {}) => api.get('/inventory/count', { params }),
  getById: (id) => api.get(`/inventory/${id}`),
  update: (id, data) => api.patch(`/inventory/${id}`, data),
  delete: (id) => api.delete(`/inventory/${id}`),
};

// Stats API
export const statsApi = {
  getDashboard: () => api.get('/stats'),
  getBrands: () => api.get('/brands'),
};

// Export API
export const exportApi = {
  excel: () => `${API}/export/excel`,
  csv: () => `${API}/export/csv`,
};

// Photo URL helper
export const getPhotoUrl = (filepath) => {
  if (!filepath) return null;
  // Windows path'ten sadece dosya adını al
  const filename = filepath.replace(/\\/g, '/').split('/').pop();
  return `${API}/photo/${filename}`;
};

export default api;
