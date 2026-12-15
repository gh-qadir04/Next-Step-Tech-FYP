import { Link } from "react-router-dom";

// Skeleton loading placeholders + polished empty state (v3.1).
export function SkeletonCards({ count = 3 }) {
  return (
    <div aria-busy="true" aria-label="Loading">
      {Array.from({ length: count }).map((_, i) => (
        <div className="card skeleton-card" key={i}>
          <div className="skeleton line w40" /><div className="skeleton line w80" />
          <div className="skeleton line w60" />
        </div>
      ))}
    </div>
  );
}
export function SkeletonStats({ count = 4 }) {
  return (
    <div className="stats-row" aria-busy="true" aria-label="Loading">
      {Array.from({ length: count }).map((_, i) => (
        <div className="stat" key={i}><div className="skeleton line w60 center" />
          <div className="skeleton line w80 center" /></div>
      ))}
    </div>
  );
}
export function EmptyState({ title, message, actionTo, actionLabel }) {
  return (
    <div className="empty-state">
      <h3>{title}</h3>
      {message && <p className="muted">{message}</p>}
      {actionTo && actionLabel && <Link className="btn small" to={actionTo}>{actionLabel}</Link>}
    </div>
  );
}
