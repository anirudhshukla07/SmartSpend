import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000",
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
  withCredentials: true,
});

// Token management
const TOKEN_KEY = "smartspend_token";

const getToken = () => localStorage.getItem(TOKEN_KEY);
const setToken = (token) => {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  }
};
const removeToken = () => localStorage.removeItem(TOKEN_KEY);

// Request interceptor — add Authorization header with token
api.interceptors.request.use(
  (config) => {
    const token = getToken();
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    console.error("Request interceptor error:", error);
    return Promise.reject(error);
  }
);

// Response interceptor — handle errors globally
api.interceptors.response.use(
  (response) => response.data,
  (error) => {
    console.error("API Error:", {
      status: error.response?.status,
      url: error.config?.url,
      message: error.response?.data?.detail || error.message
    });

    if (error.response?.status === 401) {
      // Clear token and user data
      removeToken();
      localStorage.removeItem("smartspend_user");
      
      // Only redirect if not already on login page
      if (!window.location.pathname.includes('/login')) {
        console.log("Unauthorized - redirecting to login");
        window.location.href = "/login";
      }
    }
    
    return Promise.reject(error.response?.data || { detail: error.message });
  }
);

export const authService = {
  signup: (name, email, password) => api.post("/auth/signup", { name, email, password }),
  login: async (email, password) => {
    const response = await api.post("/auth/login", { email, password });
    if (response.session_token) {
      setToken(response.session_token);
      console.log("Token stored successfully");
    } else {
      console.warn("No session_token in login response");
    }
    return response;
  },
  logout: async () => {
    try {
      await api.post("/auth/logout");
    } finally {
      removeToken();
    }
  },
  me: () => api.get("/auth/me"),
  // Helper to check if user is authenticated
  isAuthenticated: () => !!getToken(),
};

export const expenseService = {
  getAll: () => api.get("/expenses"),
  getById: (id) => api.get(`/expenses/${id}`),
  delete: (id) => api.delete(`/expenses/${id}`),
};

export const uploadService = {
  uploadReceipt: (file, onProgress) => {
    const formData = new FormData();
    formData.append("file", file);
    return api.post("/upload/receipt", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (e) => {
        const pct = Math.round((e.loaded * 100) / e.total);
        onProgress?.(pct);
      },
    });
  },
};

export const analyticsService = {
  getTotalSpending: () => api.get("/analytics/total-spending"),
  getCategorySummary: () => api.get("/analytics/category-summary"),
  getMonthlySummary: () => api.get("/analytics/monthly-summary"),
  getInsights: () => api.get("/analytics/insights"),
  getTrends: () => api.get("/analytics/trends"),
  getCategories: () => api.get("/analytics/categories"),
  getWeekdayWeekend: () => api.get("/analytics/weekday-weekend"),
  getMonthComparison: () => api.get("/analytics/month-comparison"),
  getTimeDistribution: () => api.get("/analytics/time-distribution"),
};

export const coachService = {
  getSummary: () => api.get("/coach/summary"),
  chat: (query) => api.post("/coach/chat", { query }),
};

export const budgetService = {
  getAll: () => api.get("/budgets"),
  getProgress: () => api.get("/budgets/progress"),
  create: (data) => api.post("/budgets", data),
  update: (id, data) => api.put(`/budgets/${id}`, data),
  delete: (id) => api.delete(`/budgets/${id}`),
};

export const anomalyService = {
  getAll: () => api.get("/anomalies"),
  acknowledge: (id) => api.post(`/anomalies/${id}/acknowledge`),
  dismiss: (id) => api.post(`/anomalies/${id}/dismiss`),
};

export const exportService = {
  exportCSV: () => api.get("/export/expenses", { responseType: "blob" }),
  generateMonthlyReport: () => api.get("/export/monthly-report", { responseType: "blob" }),
};

export default api;
