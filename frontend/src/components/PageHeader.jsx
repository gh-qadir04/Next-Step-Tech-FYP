import { Link } from "react-router-dom";

// Consistent page header with optional breadcrumb + one short subtitle (v3.1).
export default function PageHeader({ title, subtitle, crumbs = [] }) {
  return (
    <div className="page-header">
      {crumbs.length > 0 && (
        <nav className="breadcrumbs" aria-label="Breadcrumb">
          {crumbs.map((c, i) => (
            <span key={i}>{i > 0 && <span aria-hidden="true"> / </span>}
              {c.to ? <Link to={c.to}>{c.label}</Link> : <span aria-current="page">{c.label}</span>}
            </span>
          ))}
        </nav>
      )}
      <h1 className="page-title">{title}</h1>
      {subtitle && <p className="page-subtitle">{subtitle}</p>}
    </div>
  );
}
