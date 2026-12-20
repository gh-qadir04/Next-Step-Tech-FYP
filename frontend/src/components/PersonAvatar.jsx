import { useState } from "react";
export default function PersonAvatar({ name = "?", src, size = 48 }) {
  const [broken, setBroken] = useState(false);
  const initials = (name || "?").split(" ").map((w) => w[0]).filter(Boolean).slice(0, 2).join("").toUpperCase() || "?";
  if (src && !broken) return <img className="person-avatar" style={{ width: size, height: size }} src={src} alt={name} loading="lazy" decoding="async"
    onError={() => setBroken(true)} />;
  return <span className="person-avatar person-avatar-fallback" style={{ width: size, height: size, fontSize: size * 0.36 }} role="img" aria-label={name}>{initials}</span>;
}
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
// Exact local date/time, e.g. "20 Dec 2026, 8:50 PM" (hover title + older posts)
export const exactDateTime = (iso) => {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  let h = d.getHours();
  const ampm = h >= 12 ? "PM" : "AM";
  h = h % 12 || 12;
  const min = String(d.getMinutes()).padStart(2, "0");
  return `${d.getDate()} ${MONTHS[d.getMonth()]} ${d.getFullYear()}, ${h}:${min} ${ampm}`;
};
// Relative for recent (just now / 5m ago / 2h ago / 3d ago), exact date when older than a week
export const timeAgo = (iso) => {
  const t = new Date(iso).getTime();
  if (Number.isNaN(t)) return "";
  const s = (Date.now() - t) / 1000;
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  if (s < 604800) return `${Math.floor(s / 86400)}d ago`;
  return exactDateTime(iso);
};
// <time> with relative text and exact date/time on hover
export function TimeLabel({ iso }) {
  if (!iso) return null;
  return <time dateTime={iso} title={exactDateTime(iso)}>{timeAgo(iso)}</time>;
}
