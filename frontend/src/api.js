// Axios client: talks to Django through the Vite proxy (/api -> :8000).
// The JWT access token is stored in localStorage after login.
import axios from "axios";

const api = axios.create({ baseURL: import.meta.env.VITE_API_BASE_URL || "/api", timeout: 30000 });
// v55 stale-while-revalidate cache: repeat navigation renders INSTANTLY
// from cache while a background refresh keeps data current. Public lists
// also persist in sessionStorage so even a full reload paints with data.
const cache = new Map(); const inflight = new Map();
const origGet = api.get.bind(api);
// [pattern, freshMs, staleMs, persist]
const TTL = [[/^\/(services|knowledge)\/?(\?.*)?$/, 60000, 600000, true],
             [/^\/network\/home-preview\/?$/, 30000, 300000, true],
             [/^\/network\/(people|jobs|connections)\/?(\?.*)?$/, 15000, 180000, false],
             [/^\/network\/feed\/?(\?.*)?$/, 10000, 120000, false],
             [/^\/dashboard\/summary\/?$/, 15000, 120000, false],
             [/^\/notifications\/?(\?.*)?$/, 10000, 60000, false]];
const persistKey = (url) => "nst-cache:" + url;
function loadPersisted(url) {
  try {
    const raw = sessionStorage.getItem(persistKey(url));
    if (!raw) return null;
    const { at, data } = JSON.parse(raw);
    return { at, res: { data, status: 200, headers: {}, config: {} } };
  } catch { return null; }
}
function store(url, res, persist) {
  cache.set(url, { at: Date.now(), res });
  if (persist) {
    try { sessionStorage.setItem(persistKey(url),
      JSON.stringify({ at: Date.now(), data: res.data })); } catch { /* full */ }
  }
}
function fetchFresh(url, config, persist) {
  if (inflight.has(url)) return inflight.get(url); // dedupe duplicate fetches
  const p = origGet(url, config).then((res) => {
    store(url, res, persist); inflight.delete(url); return res;
  }, (e) => { inflight.delete(url); throw e; });
  inflight.set(url, p); return p;
}
api.get = (url, config = {}) => {
  const rule = TTL.find(([re]) => re.test(url));
  if (!rule || config.responseType === "blob") return origGet(url, config);
  const [, freshMs, staleMs, persist] = rule;
  let hit = cache.get(url);
  if (!hit && persist) { hit = loadPersisted(url); if (hit) cache.set(url, hit); }
  if (hit) {
    const age = Date.now() - hit.at;
    if (age < freshMs) return Promise.resolve(hit.res);
    if (age < staleMs) { fetchFresh(url, config, persist).catch(() => {});
      return Promise.resolve(hit.res); } // instant + background refresh
  }
  return fetchFresh(url, config, persist);
};
// Warm the cache before the user clicks (hover/idle prefetch from App).
export const prefetchApi = (url) => { api.get(url).catch(() => {}); };
export const clearApiCache = () => {
  cache.clear();
  try { Object.keys(sessionStorage).filter((k) => k.startsWith("nst-cache:"))
    .forEach((k) => sessionStorage.removeItem(k)); } catch { /* ignore */ }
};

api.interceptors.request.use((config) => {
  // Any mutation invalidates cached lists so people/jobs/services never
  // show stale state after connect/follow/apply/save/edit (v54 audit).
  if (config.method && config.method.toLowerCase() !== "get") clearApiCache();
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
