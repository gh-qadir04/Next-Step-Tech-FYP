import { Link } from "react-router-dom";

export default function NotFound() {
  return (
    <div className="container form-narrow">
      <div className="card empty-state">
        <p className="notfound-code" aria-hidden="true">404</p>
        <h1 className="page-title">Page not found</h1>
        <p className="muted">The page you requested does not exist or was moved.</p>
        <div className="toolbar" style={{ justifyContent: "center" }}>
          <Link className="btn" to="/">Go to home</Link>
          <Link className="btn secondary" to="/services">Browse services</Link>
          <Link className="btn secondary" to="/contact">Contact us</Link>
        </div>
      </div>
    </div>
  );
}
