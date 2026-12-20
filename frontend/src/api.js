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
  const token = localStorage.getItem("access");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem("access");
      localStorage.removeItem("refresh");
      localStorage.removeItem("user");
      if (window.location.pathname !== "/login") window.location.href = "/login";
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
