import { useState } from "react";
export default function PersonAvatar({ name = "?", src, size = 48 }) {
  const [broken, setBroken] = useState(false);
  const initials = (name || "?").split(" ").map((w) => w[0]).filter(Boolean).slice(0, 2).join("").toUpperCase() || "?";
  if (src && !broken) return <img className="person-avatar" style={{ width: size, height: size }} src={src} alt={name} loading="lazy"
    onError={() => setBroken(true)} />;
  return <span className="person-avatar person-avatar-fallback" style={{ width: size, height: size, fontSize: size * 0.36 }} role="img" aria-label={name}>{initials}</span>;
}
export const timeAgo = (iso) => {
  const s = Math.max(1, (Date.now() - new Date(iso)) / 1000);
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  if (s < 604800) return `${Math.floor(s / 86400)}d ago`;
  return new Date(iso).toLocaleDateString();
};
