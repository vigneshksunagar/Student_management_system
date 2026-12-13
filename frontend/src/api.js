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
  getStudents: () => request("/students"),
  createStudent: (payload) =>
    request("/students", { method: "POST", body: JSON.stringify(payload) }),
  updateStudent: (id, payload) =>
    request(`/students/${id}`, { method: "PUT", body: JSON.stringify(payload) }),
  deleteStudent: (id) => request(`/students/${id}`, { method: "DELETE" }),
  markAttendance: (payload) =>
    request("/attendance", { method: "POST", body: JSON.stringify(payload) }),
  getAttendance: (params = {}) => {
    const query = new URLSearchParams(
      Object.entries(params).filter(([, value]) => Boolean(value))
    ).toString();
    const path = query ? `/attendance?${query}` : "/attendance";
    return request(path);
  },
  getDashboard: (date) => {
    const path = date ? `/dashboard?date=${encodeURIComponent(date)}` : "/dashboard";
    return request(path);
  }
};
