const BASE = "";

let _token = localStorage.getItem("helix_token") || "";

export function setToken(t: string) {
  _token = t;
  localStorage.setItem("helix_token", t);
}

export function clearToken() {
  _token = "";
  localStorage.removeItem("helix_token");
}

export function hasToken() {
  return !!_token;
}

async function req<T>(path: string, opts: RequestInit = {}): Promise<T> {
  const res = await fetch(BASE + path, {
    ...opts,
    headers: {
      "Content-Type": "application/json",
      ...(opts.headers || {}),
      ...(_token ? { Authorization: `Bearer ${_token}` } : {}),
    },
  });
  if (res.status === 401) {
    clearToken();
    window.location.reload();
  }
  if (!res.ok) {
    const err = await res.text();
    throw new Error(err);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  login: (email: string, password: string) =>
    req<{ access_token: string }>("/auth/token", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({ username: email, password }),
    }),

  register: (email: string, password: string) =>
    req<{ access_token: string }>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  me: () => req<{ id: string; email: string }>("/auth/me"),

  projects: {
    list: () => req<Project[]>("/projects"),
    create: (name: string, description?: string) =>
      req<Project>("/projects", { method: "POST", body: JSON.stringify({ name, description }) }),
    delete: (id: string) => req<void>(`/projects/${id}`, { method: "DELETE" }),
  },

  providers: {
    list: () => req<Provider[]>("/providers"),
    create: (p: ProviderCreate) =>
      req<Provider>("/providers", { method: "POST", body: JSON.stringify(p) }),
    toggle: (id: string) => req<Provider>(`/providers/${id}/toggle`, { method: "PATCH" }),
    delete: (id: string) => req<void>(`/providers/${id}`, { method: "DELETE" }),
  },

  keys: {
    list: () => req<ApiKey[]>("/keys"),
    create: (k: KeyCreate) =>
      req<ApiKey & { full_key?: string }>("/keys", { method: "POST", body: JSON.stringify(k) }),
    revoke: (id: string) => req<void>(`/keys/${id}`, { method: "DELETE" }),
  },

  metrics: {
    overview: (days = 30) => req<Overview>(`/metrics/overview?days=${days}`),
    timeseries: (days = 7) => req<TimeseriesPoint[]>(`/metrics/timeseries?days=${days}`),
    models: (days = 30) => req<ModelStat[]>(`/metrics/models?days=${days}`),
    requests: (limit = 50, offset = 0) =>
      req<RequestEntry[]>(`/metrics/requests?limit=${limit}&offset=${offset}`),
    cache: () => req<CacheStats>("/metrics/cache"),
  },
};

export interface Project { id: string; name: string; description?: string; budget_limit_usd?: number }
export interface Provider { id: string; name: string; provider_type: string; base_url: string; models: string[]; is_active: boolean; priority: number }
export interface ProviderCreate { name: string; provider_type: string; base_url: string; api_key: string; models: string[]; priority?: number }
export interface ApiKey { id: string; name: string; project_id: string; key_prefix: string; rate_limit_rpm: number; rate_limit_tpd: number; is_active: boolean; full_key?: string }
export interface KeyCreate { name: string; project_id: string; rate_limit_rpm?: number; rate_limit_tpd?: number }
export interface Overview { total_requests: number; total_cost_usd: number; cache_hit_rate: number; avg_latency_ms: number }
export interface TimeseriesPoint { date: string; requests: number; cost_usd: number }
export interface ModelStat { model: string; requests: number; cost_usd: number; avg_latency_ms: number }
export interface RequestEntry { id: string; model_requested: string; model_used: string; prompt_tokens: number; completion_tokens: number; cost_usd: number; latency_ms: number; cache_hit: boolean; status: string; created_at: string }
export interface CacheStats { total_entries: number; total_hits: number }
