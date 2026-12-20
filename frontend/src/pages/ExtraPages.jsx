import { useEffect, useState } from "react";
import { TimeLabel } from "../components/PersonAvatar";
import { Link, useNavigate } from "react-router-dom";
import { notificationLink } from "../notificationLink";
import api, { apiError, downloadCsv } from "../api";
import { useAuth } from "../AuthContext";
import PageHeader from "../components/PageHeader";
import { Icon, CategoryIcon } from "../components/Icons";
import { FaqList } from "./InfoPages";
import { pkr } from "../format";
import { toast } from "../components/Toast";

export function HelpCenter() {
  const [q, setQ] = useState("");
  const [articles, setArticles] = useState([]);
  const search = (e) => {
    e?.preventDefault();
    api.get("/knowledge/", { params: q ? { q } : {} })
      .then((r) => setArticles(r.data.results || r.data)).catch(() => setArticles([]));
  };
  useEffect(() => { search(); }, []);
  return (
    <div className="container">
      <PageHeader title="Help Center" subtitle="Answers, guides and ways to reach support."
        crumbs={[{ label: "Home", to: "/" }, { label: "Help Center" }]} />
      <div className="grid help-shortcuts">
        {[["/ai", "spark", "Ask AI Assistant", "Instant answers, day or night."],
          ["/chat", "chat", "Live chat", "Message a technician."],
          ["/tickets", "ticket", "Support tickets", "Track your requests and SLA."],
          ["/contact", "support", "Contact us", "Mon–Sat, 9 AM – 6 PM (PKT)."]].map(([to, icon, title, text]) => (
          <Link className="card help-card" to={to} key={to}>
            <span className="icon-tile"><Icon name={icon} /></span>
            <h3>{title}</h3><p className="muted">{text}</p>
          </Link>
        ))}
      </div>
      <h2>Search guides</h2>
      <form className="toolbar" onSubmit={search}>
        <input className="grow" placeholder="Search knowledge base…" value={q}
          onChange={(e) => setQ(e.target.value)} aria-label="Search knowledge base" />
        <button className="btn" type="submit">Search</button>
      </form>
      {articles.slice(0, 6).map((a) => (
        <div className="card" key={a.id}>
          <h3>{a.title} <span className="muted">({a.category})</span></h3>
          <p className="muted">{a.body.slice(0, 180)}…</p>
        </div>
      ))}
      {articles.length === 0 && <p className="muted">No guides match. Try the AI Assistant or open a ticket.</p>}
      <h2>Frequently asked questions</h2>
      <FaqList />
    </div>
  );
}

export function SystemStatus() {
  const [health, setHealth] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api.get("/health/").then((r) => setHealth(r.data))
      .catch(() => setError("Status could not be loaded. The API may be offline."));
  }, []);
  const row = (label, value, ok) => (
    <div className="status-row" key={label}>
      <span>{label}</span>
      <span className={`pill ${ok ? "resolved" : "pending"}`}>{value || "Checking…"}</span>
    </div>
  );
  return (
    <div className="container">
      <PageHeader title="System Status" subtitle="Live status of Next Step Tech services."
        crumbs={[{ label: "Home", to: "/" }, { label: "System Status" }]} />
      {error && <div className="error" role="alert">{error}</div>}
      <div className="card status-card">
        {row("Website API", health?.api, health?.api === "operational")}
        {row(`Database${health ? ` (${health.database.engine})` : ""}`,
          health?.database.status, health?.database.status === "operational")}
        {row(`AI Assistant${health?.ai.model ? ` (${health.ai.model})` : ""}`,
          health?.ai.status === "operational" ? "operational" : "knowledge-base fallback",
          health?.ai.status === "operational")}
        {row("Semantic search", health?.ai.embeddings,
          health?.ai.embeddings === "operational")}
        {row("Support hours", health?.support_hours || "Mon–Sat, 9:00 AM – 6:00 PM (PKT)", true)}
      </div>
      <p className="muted">If the AI model is offline, answers fall back to the knowledge base.
        Need help now? <Link to="/help">Visit the Help Center</Link>.</p>
    </div>
  );
}


export function NotificationsPage() {
  const navigate = useNavigate();
  const [items, setItems] = useState([]);
  const [filter, setFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const load = () => {
    setLoading(true);
    const params = filter === "unread" ? { unread: "true" } : {};
    api.get("/notifications/", { params })
      .then((r) => setItems(r.data.results || r.data)).catch(() => setItems([]))
      .finally(() => setLoading(false));
  };
  useEffect(load, [filter]);
  const markRead = async (n) => {
    try { await api.post(`/notifications/${n.id}/mark_read/`); load(); } catch { /* keep list */ }
  };
  const open = (n) => {  // navigate immediately; mark read in background
    const dest = notificationLink(n);
    if (!n.is_read) api.post(`/notifications/${n.id}/mark_read/`).catch(() => {});
    navigate(dest);
  };
  const markAll = async () => {
    try { await api.post("/notifications/mark_all_read/"); toast("All marked as read."); load(); }
    catch (err) { toast(apiError(err, "Could not mark all as read."), "error"); }
  };
  return (
    <div className="container">
      <PageHeader title="Notifications" subtitle="Likes, comments, connections, messages, jobs, tickets and payments."
        crumbs={[{ label: "Home", to: "/" }, { label: "Notifications" }]} />
      <div className="toolbar">
        <button className={`btn small ${filter === "all" ? "" : "secondary"}`}
          onClick={() => setFilter("all")}>All</button>
        <button className={`btn small ${filter === "unread" ? "" : "secondary"}`}
          onClick={() => setFilter("unread")}>Unread</button>
        <button className="btn small secondary" onClick={markAll}>Mark all read</button>
      </div>
      {loading ? <p className="muted">Loading…</p> : items.length === 0
        ? <div className="card"><p className="muted">No notifications{filter === "unread" ? " unread" : ""}.</p></div>
        : items.map((n) => (
          <div className={`card notification-row clickable ${n.is_read ? "" : "unread"}`} key={n.id}
            role="button" tabIndex={0} title="View" onClick={() => open(n)}
            onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(n); } }}>
            <span className="icon-tile"><Icon name="bell" /></span>
            <div className="grow">
              <p>{n.message}</p>
              <p className="muted">{n.type} · <TimeLabel iso={n.created_at} /></p>
            </div>
            <button className="btn small secondary" onClick={(e) => { e.stopPropagation(); open(n); }}>Open</button>
            {!n.is_read && <button className="btn small" onClick={(e) => { e.stopPropagation(); markRead(n); }}>Mark read</button>}
          </div>
        ))}
    </div>
  );
}

export function SavedServices() {
  const [services, setServices] = useState([]);
  const [loading, setLoading] = useState(true);
  const load = () => api.get("/services/saved/")
    .then((r) => setServices(r.data.results || r.data)).catch(() => setServices([]))
    .finally(() => setLoading(false));
  useEffect(() => { load(); }, []);
  const unsave = async (s) => {
    try { await api.post(`/services/${s.id}/save/`); toast("Removed from saved."); load(); }
    catch (err) { toast(apiError(err, "Could not update saved services."), "error"); }
  };
  return (
    <div className="container">
      <PageHeader title="Saved Services" subtitle="Services you saved for later."
        crumbs={[{ label: "Home", to: "/" }, { label: "Saved Services" }]} />
      {loading ? <p className="muted">Loading…</p> : services.length === 0 ? (
        <div className="card"><p className="muted">Nothing saved yet.</p>
          <Link className="btn" to="/services">Browse services</Link></div>
      ) : (
        <div className="grid">
          {services.map((s) => (
            <div className="card service-card" key={s.id}>
              <span className="icon-tile"><CategoryIcon category={s.category} /></span>
              <h3>{s.title}</h3>
              <p className="muted">{s.category}</p>
              <p>{s.description}</p>
              <p><strong>{pkr(s.price)}</strong>
                {s.review_count > 0 && <span className="muted"> · {s.average_rating} ★ ({s.review_count})</span>}</p>
              <div className="toolbar">
                <Link className="btn small" to={`/services/${s.id}`}>View &amp; Request</Link>
                <button className="btn small secondary" onClick={() => unsave(s)}>Remove</button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export function Settings() {
  const { user, setUser } = useAuth();
  const [density, setDensity] = useState(() => localStorage.getItem("nst-density") || "comfortable");
  const [emailOn, setEmailOn] = useState(!!user?.email_notifications);
  const [msg, setMsg] = useState("");
  useEffect(() => { setEmailOn(!!user?.email_notifications); }, [user]);
  const applyDensity = (value) => {
    setDensity(value);
    localStorage.setItem("nst-density", value);
    document.documentElement.classList.toggle("density-compact", value === "compact");
    toast(`Density: ${value}.`);
  };
  const toggleEmail = async () => {
    const next = !emailOn;
    try {
      const r = await api.patch("/auth/me", { email_notifications: next });
      setEmailOn(next); setUser(r.data); setMsg("Settings saved.");
    } catch (err) { toast(apiError(err, "Could not save settings."), "error"); }
  };
  return (
    <div className="container">
      <PageHeader title="Settings" subtitle="Your account and display preferences."
        crumbs={[{ label: "Home", to: "/" }, { label: "Settings" }]} />
      {msg && <div className="success">{msg}</div>}
      <div className="card settings-card">
        <h3>Account</h3>
        <p><strong>{user?.name}</strong> · {user?.email} · {user?.role}</p>
        <div className="toolbar">
          <Link className="btn small" to="/profile">Edit profile</Link>
          <Link className="btn small secondary" to="/profile">Change password</Link>
          <Link className="btn small secondary" to="/saved">Saved services</Link>
          <Link className="btn small secondary" to="/notifications">Notifications</Link>
        </div>
      </div>
      <div className="card settings-card">
        <h3>Notifications</h3>
        <label className="settings-toggle">
          <input type="checkbox" checked={emailOn} onChange={toggleEmail} />
          Email me about tickets, appointments and payments
        </label>
      </div>
      <div className="card settings-card">
        <h3>Appearance</h3>
        <div className="toolbar" role="group" aria-label="Display density">
          {["comfortable", "compact"].map((d) => (
            <button key={d} className={`btn small ${density === d ? "" : "secondary"}`}
              aria-pressed={density === d} onClick={() => applyDensity(d)}>
              {d[0].toUpperCase() + d.slice(1)}
            </button>
          ))}
        </div>
        <p className="muted">Compact fits more on screen; comfortable adds spacing.</p>
      </div>
    </div>
  );
}

export function ExportCenter() {
  const kinds = [
    ["tickets", "Tickets", "All tickets with status, priority, category and SLA."],
    ["payments", "Payments", "Rs payments, NayaPay method, status and transaction ID."],
    ["users", "Users", "Accounts and roles (no passwords)."],
    ["audit", "Audit log", "Who did what, and when."],
    ["analytics", "Analytics", "Ticket, revenue and user summary."],
  ];
  const download = (kind) => downloadCsv(`/dashboard/exports/${kind}.csv`, `${kind}.csv`)
    .then(() => toast(`${kind} CSV downloaded.`))
    .catch(() => toast("Export failed (admin only).", "error"));
  return (
    <div className="container">
      <PageHeader title="Export Center" subtitle="Download platform data as CSV."
        crumbs={[{ label: "Home", to: "/" }, { label: "Admin" }, { label: "Export Center" }]} />
      <div className="grid">
        {kinds.map(([kind, title, text]) => (
          <div className="card" key={kind}>
            <h3>{title}</h3><p className="muted">{text}</p>
            <button className="btn small" onClick={() => download(kind)}>Download {title} CSV</button>
          </div>
        ))}
      </div>
    </div>
  );
}

export function Permissions() {
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => {
    api.get("/dashboard/permissions").then((r) => setData(r.data))
      .catch((e) => setErr(apiError(e, "Could not load permissions (admin only).")));
  }, []);
  return (
    <div className="container">
      <PageHeader title="Permissions" subtitle="What each role can do."
        crumbs={[{ label: "Home", to: "/" }, { label: "Admin" }, { label: "Permissions" }]} />
      {err && <div className="error">{err}</div>}
      {!data && !err && <p className="muted">Loading…</p>}
      {data && (
        <div className="card table-wrap"><table>
          <thead><tr><th>Capability</th><th>User</th><th>Technician</th><th>Admin</th></tr></thead>
          <tbody>{data.matrix.map((r) => (
            <tr key={r.capability}><td>{r.capability}</td>
              {["user", "technician", "admin"].map((role) => (
                <td key={role}><span className={`pill ${r[role] ? "resolved" : "closed"}`}>{r[role] ? "Yes" : "No"}</span></td>
              ))}</tr>
          ))}</tbody>
        </table></div>
      )}
    </div>
  );
}
