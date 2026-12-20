export default function PersonAvatar({ name = "?", src, size = 48 }) {
  const initials = name.split(" ").map((w) => w[0]).slice(0, 2).join("").toUpperCase();
  if (src) return <img className="person-avatar" style={{ width: size, height: size }} src={src} alt={name} loading="lazy"
    onError={(e) => { e.currentTarget.style.display = "none"; }} />;
  return <span className="person-avatar person-avatar-fallback" style={{ width: size, height: size, fontSize: size * 0.36 }} aria-hidden="true">{initials}</span>;
}
export const timeAgo = (iso) => {
  const s = Math.max(1, (Date.now() - new Date(iso)) / 1000);
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  if (s < 604800) return `${Math.floor(s / 86400)}d ago`;
  return new Date(iso).toLocaleDateString();
};
