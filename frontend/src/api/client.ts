import axios, { AxiosError, AxiosRequestConfig } from "axios";

/**
 * Resolve API URL.
 * - If VITE_API_URL is set in env — use it.
 * - Otherwise take the frontend's current host with port 8000.
 *   This lets you open the site from a phone via local IP without editing .env.
 */
function resolveApiUrl(): string {
  const envUrl = import.meta.env.VITE_API_URL as string | undefined;
  if (envUrl) return envUrl;
  if (typeof window !== "undefined") {
    return `${window.location.protocol}//${window.location.hostname}:8000`;
  }
  return "http://127.0.0.1:8000";
}

export const API_URL = resolveApiUrl();

const TOKEN_KEY = "access_token";
const REFRESH_KEY = "refresh_token";

export const tokens = {
  access: () => localStorage.getItem(TOKEN_KEY),
  refresh: () => localStorage.getItem(REFRESH_KEY),
  set(access: string, refresh?: string | null) {
    localStorage.setItem(TOKEN_KEY, access);
    if (refresh) localStorage.setItem(REFRESH_KEY, refresh);
  },
  clear() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(REFRESH_KEY);
  },
};

export const api = axios.create({ baseURL: API_URL });

api.interceptors.request.use((config) => {
  const t = tokens.access();
  if (t) config.headers.set("Authorization", `Bearer ${t}`);
  return config;
});

let refreshing: Promise<string | null> | null = null;

async function refreshAccessToken(): Promise<string | null> {
  const refresh = tokens.refresh();
  if (!refresh) return null;
  try {
    const r = await axios.post<{ access_token: string; refresh_token: string }>(
      `${API_URL}/users/refresh`,
      { refresh_token: refresh },
      { headers: { "Content-Type": "application/json" } }
    );
    tokens.set(r.data.access_token, r.data.refresh_token);
    return r.data.access_token;
  } catch {
    tokens.clear();
    return null;
  }
}

api.interceptors.response.use(
  (resp) => resp,
  async (error: AxiosError) => {
    const original = error.config as AxiosRequestConfig & { _retry?: boolean };
    if (!error.response) throw error;

    if (error.response.status === 401 && !original?._retry) {
      original._retry = true;
      if (!refreshing) refreshing = refreshAccessToken();
      const newAccess = await refreshing;
      refreshing = null;
      if (!newAccess) {
        window.dispatchEvent(new Event("auth:logout"));
        throw error;
      }
      original.headers = original.headers || {};
      (original.headers as Record<string, string>)["Authorization"] =
        `Bearer ${newAccess}`;
      return api.request(original);
    }
    throw error;
  }
);

export function apiErrorMessage(e: unknown): string {
  if (axios.isAxiosError(e)) {
    if (!e.response) return "No connection. Check your internet.";
    const detail = (e.response.data as { detail?: string | unknown[] } | undefined)?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail
        .map((d) => (d as { msg?: string }).msg)
        .filter(Boolean)
        .join(", ");
    }
    return e.response.statusText || "Request failed";
  }
  return "Something went wrong";
}
