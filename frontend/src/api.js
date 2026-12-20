// Axios client: talks to Django through the Vite proxy (/api -> :8000).
// The JWT access token is stored in localStorage after login.
import axios from "axios";

const api = axios.create({ baseURL: import.meta.env.VITE_API_BASE_URL || "/api", timeout: 30000 });
// Short in-memory cache for public catalog data: faster repeat navigation.
const cache = new Map(); const inflight = new Map();
const origGet = api.get.bind(api);
const TTL = [[/^\/(services|knowledge)\/?(\?.*)?$/, 60000],
             [/^\/network\/home-preview\/?$/, 30000],
             [/^\/network\/(people|jobs)\/?(\?.*)?$/, 15000]];
api.get = (url, config = {}) => {
  const rule = TTL.find(([re]) => re.test(url));
  if (!rule || config.responseType === "blob") return origGet(url, config);
  const hit = cache.get(url);
  if (hit && Date.now() - hit.at < rule[1]) return Promise.resolve(hit.res);
  if (inflight.has(url)) return inflight.get(url); // dedupe duplicate fetches
  const p = origGet(url, config).then((res) => {
    cache.set(url, { at: Date.now(), res }); inflight.delete(url); return res;
  }, (e) => { inflight.delete(url); throw e; });
  inflight.set(url, p); return p;
};
export const clearApiCache = () => cache.clear();

api.interceptors.request.use((config) => {
  // Any mutation invalidates cached lists so people/jobs/services never
  // show stale state after connect/follow/apply/save/edit (v54 audit).
  if (config.method && config.method.toLowerCase() !== "get") cache.clear();
  const token = localStorage.getItem("access");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

const PUBLIC_PATHS = ["/", "/services", "/knowledge", "/contact", "/about", "/faq",
  "/privacy", "/terms", "/help", "/status", "/login", "/register",
  "/forgot-password", "/reset-password"];
let refreshing = null;

api.interceptors.response.use(
  (res) => res,
  async (err) => {
    const original = err.config;
    const url = original?.url || "";
    const isAuthCall = /\/auth\/(login|google|refresh|register)/.test(url);
    // Access token lasts 8h, refresh 7d: silently refresh + retry once
    // instead of suddenly logging the user out (v54 audit).
    if (err.response?.status === 401 && original && !original._retried && !isAuthCall) {
      const refresh = localStorage.getItem("refresh");
      if (refresh) {
        try {
          refreshing = refreshing || axios.post(
            `${import.meta.env.VITE_API_BASE_URL || "/api"}/auth/refresh`,
            { refresh }, { timeout: 30000 });
          const { data } = await refreshing;
          refreshing = null;
          localStorage.setItem("access", data.access);
          original._retried = true;
          original.headers.Authorization = `Bearer ${data.access}`;
          return api(original);
        } catch { refreshing = null; /* fall through to logout */ }
      }
    }
    if (err.response?.status === 401 && !isAuthCall) {
      localStorage.removeItem("access");
      localStorage.removeItem("refresh");
      localStorage.removeItem("user");
      // Only bounce to login from protected pages; public pages stay usable.
      const path = window.location.pathname;
      const isPublic = PUBLIC_PATHS.includes(path) || path.startsWith("/services/");
      if (!isPublic) window.location.href = "/login";
    }
    return Promise.reject(err);
  }
);

export default api;

// Clear API validation message for forms (v3): DRF detail / field errors.
export function apiError(err, fallback = "Something went wrong. Please try again.") {
  const data = err?.response?.data;
  if (!data) return fallback;
  if (typeof data === "string") return data;
  if (data.detail) return data.detail;
  const parts = [];
  Object.entries(data).forEach(([field, value]) => {
    const text = Array.isArray(value) ? value.join(" ") : String(value);
    parts.push(field === "non_field_errors" ? text : `${field}: ${text}`);
  });
  return parts.join(" ") || fallback;
}

// Download a CSV export that needs the JWT header (v3).
export async function downloadCsv(path, filename) {
  const res = await api.get(path, { responseType: "blob" });
  const url = URL.createObjectURL(res.data);
  const a = document.createElement("a");
  a.href = url; a.download = filename; a.click();
  URL.revokeObjectURL(url);
}
