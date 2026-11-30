const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

function getToken(): string | null {
  if (typeof window === "undefined") return null
  return localStorage.getItem("fb_intel_token")
}

async function request(path: string, opts: RequestInit = {}): Promise<Response> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(opts.headers as Record<string, string>),
  }
  const token = getToken()
  if (token) headers["Authorization"] = `Bearer ${token}`

  const res = await fetch(`${API_BASE}${path}`, {
    ...opts,
    headers,
  })
  return res
}

export const api = {
  auth: {
    register: (email: string, password: string) =>
      request("/auth/register", { method: "POST", body: JSON.stringify({ email, password }) }),
    login: (email: string, password: string) =>
      request("/auth/token", {
        method: "POST",
        body: JSON.stringify({ username: email, password }),
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
      }),
    me: () => request("/auth/me"),
    changePassword: (currentPassword: string, newPassword: string) =>
      request("/auth/change-password", {
        method: "POST",
        body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
      }),
    facebook: {
      url: () => request("/auth/facebook/url"),
      login: () => {
        window.location.href = `${API_BASE}/auth/facebook/login`
      },
    },
  },
  pages: {
    list: () => request("/pages"),
    add: (body: any) => request("/pages", { method: "POST", body: JSON.stringify(body) }),
    remove: (id: number) => request(`/pages/${id}`, { method: "DELETE" }),
  },
  collect: {
    one: (pageId: number) =>
      request("/collect", { method: "POST", body: JSON.stringify({ page_id: pageId }) }),
    all: () => request("/collect/all", { method: "POST" }),
    taskOne: (pageId: number) =>
      request(`/collect/task/${pageId}`, { method: "POST" }),
    taskAll: () => request("/collect/task/all", { method: "POST" }),
    taskStatus: (taskId: string) => request(`/collect/task/${taskId}`),
  },
  search: (params: URLSearchParams) =>
    request(`/search?${params.toString()}`),
  searchExplain: (q: string) =>
    request(`/search/explain?q=${encodeURIComponent(q)}`),
  stats: () => request("/dashboard/stats"),
  volume: (days: number) => request(`/dashboard/volume?days=${days}`),
  saved: {
    list: () => request("/saved-searches"),
    add: (body: any) =>
      request("/saved-searches", { method: "POST", body: JSON.stringify(body) }),
    remove: (id: number) =>
      request(`/saved-searches/${id}`, { method: "DELETE" }),
  },
  alerts: {
    list: (limit: number = 50, offset: number = 0) =>
      request(`/alerts?limit=${limit}&offset=${offset}`),
    check: () => request("/alerts/check", { method: "POST" }),
  },
  webhooks: {
    list: () => request("/webhooks"),
    add: (body: any) =>
      request("/webhooks", { method: "POST", body: JSON.stringify(body) }),
    remove: (id: number) =>
      request(`/webhooks/${id}`, { method: "DELETE" }),
  },
  export: {
    csv: (params: URLSearchParams) =>
      request(`/export/csv?${params.toString()}`),
    pdf: (params: URLSearchParams) =>
      request(`/export/pdf?${params.toString()}`),
  },
}