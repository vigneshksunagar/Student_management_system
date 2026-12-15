const API_BASE = import.meta.env.VITE_API_BASE || "/api";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.error || `Request failed (${response.status})`);
  }
  return data;
}

export const api = {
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
