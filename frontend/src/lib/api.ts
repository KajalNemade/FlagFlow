import axios from "axios";

const api = axios.create({
  baseURL: "/api/v1",
  headers: { "Content-Type": "application/json" },
});

// Attach JWT token to every request
api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("access_token");
    if (token) config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Auto-refresh on 401
api.interceptors.response.use(
  (r) => r,
  async (error) => {
    const original = error.config;
    if (error.response?.status === 401 && !original._retry) {
      original._retry = true;
      const refresh = localStorage.getItem("refresh_token");
      if (refresh) {
        try {
          const { data } = await axios.post("/api/v1/auth/refresh", { refresh_token: refresh });
          localStorage.setItem("access_token", data.access_token);
          localStorage.setItem("refresh_token", data.refresh_token);
          original.headers.Authorization = `Bearer ${data.access_token}`;
          return api(original);
        } catch {
          localStorage.clear();
          window.location.href = "/auth/login";
        }
      }
    }
    return Promise.reject(error);
  }
);

export default api;

// ── Auth ──────────────────────────────────────────────────────────────────────
export const authApi = {
  register: (data: { email: string; password: string; full_name: string }) =>
    api.post("/auth/register", data).then((r) => r.data),
  login: (data: { email: string; password: string }) =>
    api.post("/auth/login", data).then((r) => r.data),
  logout: (refresh_token: string) =>
    api.post("/auth/logout", { refresh_token }),
  me: () => api.get("/users/me").then((r) => r.data),
  updateMe: (data: Partial<{ full_name: string; avatar_url: string }>) =>
    api.patch("/users/me", data).then((r) => r.data),
};

// ── Workspaces ────────────────────────────────────────────────────────────────
export const workspaceApi = {
  list: () => api.get("/workspaces").then((r) => r.data),
  create: (data: { name: string; slug: string }) =>
    api.post("/workspaces", data).then((r) => r.data),
  get: (slug: string) => api.get(`/workspaces/${slug}`).then((r) => r.data),
  members: (slug: string) => api.get(`/workspaces/${slug}/members`).then((r) => r.data),
  invite: (slug: string, data: { email: string; role: string }) =>
    api.post(`/workspaces/${slug}/invitations`, data).then((r) => r.data),
  updateRole: (slug: string, memberId: string, role: string) =>
    api.patch(`/workspaces/${slug}/members/${memberId}/role`, { role }).then((r) => r.data),
  removeMember: (slug: string, memberId: string) =>
    api.delete(`/workspaces/${slug}/members/${memberId}`).then((r) => r.data),
};

// ── Flags ─────────────────────────────────────────────────────────────────────
export const flagApi = {
  list: (slug: string, params?: { search?: string; status?: string }) =>
    api.get(`/${slug}/flags`, { params }).then((r) => r.data),
  get: (slug: string, key: string) => api.get(`/${slug}/flags/${key}`).then((r) => r.data),
  create: (slug: string, data: object) => api.post(`/${slug}/flags`, data).then((r) => r.data),
  update: (slug: string, key: string, data: object) =>
    api.patch(`/${slug}/flags/${key}`, data).then((r) => r.data),
  delete: (slug: string, key: string) => api.delete(`/${slug}/flags/${key}`).then((r) => r.data),
  toggle: (slug: string, key: string, env: string, enabled: boolean) =>
    api.patch(`/${slug}/flags/${key}/environments/${env}/toggle`, { enabled }).then((r) => r.data),
  killSwitch: (slug: string, key: string, env: string, active: boolean) =>
    api.patch(`/${slug}/flags/${key}/environments/${env}/kill-switch`, { active }).then((r) => r.data),
  updateRollout: (slug: string, key: string, env: string, rollout_percentage: number) =>
    api.patch(`/${slug}/flags/${key}/environments/${env}/rollout`, { rollout_percentage }).then((r) => r.data),
};

// ── Environments ──────────────────────────────────────────────────────────────
export const envApi = {
  list: (slug: string) => api.get(`/${slug}/environments`).then((r) => r.data),
  create: (slug: string, data: object) => api.post(`/${slug}/environments`, data).then((r) => r.data),
  listKeys: (slug: string) => api.get(`/${slug}/environments/api-keys`).then((r) => r.data),
  createKey: (slug: string, data: object) =>
    api.post(`/${slug}/environments/api-keys`, data).then((r) => r.data),
  revokeKey: (slug: string, keyId: string) =>
    api.delete(`/${slug}/environments/api-keys/${keyId}`).then((r) => r.data),
};

// ── Analytics ─────────────────────────────────────────────────────────────────
export const analyticsApi = {
  overview: (slug: string) => api.get(`/${slug}/analytics/overview`).then((r) => r.data),
  flagStats: (slug: string, key: string, days = 7) =>
    api.get(`/${slug}/analytics/flags/${key}/stats`, { params: { days } }).then((r) => r.data),
};

// ── Audit ─────────────────────────────────────────────────────────────────────
export const auditApi = {
  list: (slug: string, params?: { page?: number; page_size?: number }) =>
    api.get(`/${slug}/audit`, { params }).then((r) => r.data),
};

// ── Notifications ─────────────────────────────────────────────────────────────
export const notificationApi = {
  list: (slug: string) => api.get(`/${slug}/notifications`).then((r) => r.data),
  markRead: (slug: string, id: string) =>
    api.patch(`/${slug}/notifications/${id}/read`).then((r) => r.data),
  markAllRead: (slug: string) =>
    api.post(`/${slug}/notifications/mark-all-read`).then((r) => r.data),
};
