import { useEffect, useState } from "react";
import PageHeader from "../components/PageHeader";
import { pkr } from "../format";
import { Link } from "react-router-dom";
import api from "../api";
import { CategoryIcon } from "../components/Icons";
import { useAuth } from "../AuthContext";
import { toast } from "../components/Toast";

const CATEGORIES = ["", "IT Consulting", "Network", "Cloud", "Security", "Support"];

export default function Services() {
  const [services, setServices] = useState([]);
  const [category, setCategory] = useState("");
  const [q, setQ] = useState("");
  const [loading, setLoading] = useState(true);
  const { user } = useAuth();
  const toggleSave = async (svc) => {
    try {
      const r = await api.post(`/services/${svc.id}/save/`);
      setServices((rows) => rows.map((x) => x.id === svc.id ? { ...x, is_saved: r.data.is_saved } : x));
      toast(r.data.is_saved ? "Service saved." : "Removed from saved.");
    } catch { toast("Could not save service.", "error"); }
  };

  const load = () => {
    setLoading(true);
    const params = {};
    if (category) params.category = category;
    if (q) params.q = q;
    api.get("/services/", { params }).then((res) => setServices(res.data.results || res.data))
      .catch(() => setServices([])).finally(() => setLoading(false));
  };
  useEffect(load, [category]);

  return (
    <div className="container">
      <PageHeader title="Service Catalog" subtitle="All services Rs 1 (PKR). Pick one to request or pay." />
      <div className="toolbar">
        <select value={category} onChange={(e) => setCategory(e.target.value)}>
          {CATEGORIES.map((c) => <option key={c} value={c}>{c || "All categories"}</option>)}
        </select>
        <input placeholder="Search services…" value={q} onChange={(e) => setQ(e.target.value)} />
        <button className="btn small" onClick={load}>Search</button>
      </div>
      {loading ? <p>Loading…</p> : (
        <div className="grid">
          {services.map((s) => (
            <div className="card service-card" key={s.id}>
              <span className="icon-tile"><CategoryIcon category={s.category} /></span>
              <h3>{s.title}</h3>
              <p className="muted">{s.category}</p>
              <p>{s.description}</p>
              <p><strong>{pkr(s.price)}</strong>{s.review_count > 0 && <span className="muted"> · {s.average_rating} ★ ({s.review_count})</span>}</p>
              <div className="toolbar">
                <Link className="btn small" to={`/services/${s.id}`}>View &amp; Request</Link>
                {user && <button type="button" className="btn small secondary" aria-pressed={!!s.is_saved}
                  onClick={() => toggleSave(s)}>{s.is_saved ? "Saved ✓" : "Save"}</button>}
              </div>
            </div>
          ))}
          {services.length === 0 && <p>No services match your search.</p>}
        </div>
      )}
    </div>
  );
}
