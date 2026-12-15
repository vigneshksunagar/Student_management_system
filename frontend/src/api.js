const API_BASE = import.meta.env.VITE_API_BASE || "/api";
const TOKEN_KEY = "cab_auth_token";
const USER_KEY = "cab_auth_user";

export function getStoredSession() {
  const token = localStorage.getItem(TOKEN_KEY);
  const rawUser = localStorage.getItem(USER_KEY);
  if (!token || !rawUser) return null;
  try {
    return { token, user: JSON.parse(rawUser) };
  } catch {
    return null;
  }
}

export function saveSession(token, user) {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function clearSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

async function request(path, options = {}) {
  const token = localStorage.getItem(TOKEN_KEY);
  const authHeader = token ? { Authorization: `Bearer ${token}` } : {};
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...authHeader,
      ...(options.headers || {})
    },
    ...options
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.error || `Request failed (${response.status})`);
  }
  return data;
}

export const api = {
  login: async (username, password) => {
    const res = await request("/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password })
    });
    saveSession(res.token, res.user);
    return res;
  },
  register: async (payload) => {
    const res = await request("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload)
    });
    saveSession(res.token, res.user);
    return res;
  },
  getMe: () => request("/auth/me"),
  getChanges: (params = {}) => {
    const query = new URLSearchParams(
      Object.entries(params).filter(([, value]) => Boolean(value))
    ).toString();
    const path = query ? `/changes?${query}` : "/changes";
    return request(path);
  },
  createChange: (payload) =>
    request("/changes", { method: "POST", body: JSON.stringify(payload) }),
  updateChange: (id, payload) =>
    request(`/changes/${id}`, { method: "PUT", body: JSON.stringify(payload) }),
  deleteChange: (id) => request(`/changes/${id}`, { method: "DELETE" }),
  reviewChange: (id, payload) =>
    request(`/changes/${id}/review`, { method: "POST", body: JSON.stringify(payload) }),
  getReviews: (params = {}) => {
    const query = new URLSearchParams(
      Object.entries(params).filter(([, value]) => Boolean(value))
    ).toString();
    const path = query ? `/reviews?${query}` : "/reviews";
    return request(path);
  },
  getDashboard: () => request("/dashboard")
};
