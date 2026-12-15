import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import api, { apiError, downloadCsv } from "../api";
import { useAuth } from "../AuthContext";
import { toast } from "../components/Toast";
import { slaText } from "../sla";
import PageHeader from "../components/PageHeader";
import Pagination from "../components/Pagination";
import { SkeletonCards, EmptyState } from "../components/Skeleton";

export default function Tickets() {
  const location = useLocation();
  const { user } = useAuth();
  const [tickets, setTickets] = useState([]);
  const [services, setServices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ search: "", status: "", priority: "",
    category: "", ordering: "-created_at" });
  const [form, setForm] = useState({ title: "", description: "", service: "", priority: "medium" });
  const [msg, setMsg] = useState("");
  const [suggestion, setSuggestion] = useState(null);
  const [aiBusy, setAiBusy] = useState(false);
  const [page, setPage] = useState(1);
  const [count, setCount] = useState(0);
  const PAGE_SIZE = 10;

  // Prefill from AI Assistant "Create ticket from this chat" (v2.1).
  useEffect(() => {
    const prefill = location.state?.prefill;
    if (prefill) {
      setForm((f) => ({ ...f, title: prefill.title || "", description: prefill.description || "" }));
      setMsg("Prefilled from your AI chat — check it, then Create Ticket.");
    }
  }, [location.state]);

  const load = () => {
    const params = { page_size: PAGE_SIZE, page };
    Object.entries(filters).forEach(([k, v]) => { if (v) params[k] = v; });
    setLoading(true);
    api.get("/tickets/", { params })
      .then((res) => { setTickets(res.data.results || res.data); setCount(res.data.count ?? (res.data.results || res.data).length); })
      .catch(() => toast("Could not load tickets.", "error"))
      .finally(() => setLoading(false));
  };
  useEffect(load, [filters, page]);
  useEffect(() => {
    api.get("/services/").then((res) => setServices(res.data.results || res.data)).catch(() => {});
  }, []);

  const setFilter = (k, v) => { setPage(1); setFilters((f) => ({ ...f, [k]: v })); };
  const activeFilters = Object.entries(filters).filter(([k, v]) => v && !(k === "ordering" && v === "-created_at"));
  const clearFilters = () => { setPage(1); setFilters({ search: "", status: "", priority: "", category: "", ordering: "-created_at" }); };

  const suggestWithAi = async () => {
    if (!form.title && !form.description) { setMsg("Type a title or description first, then Suggest with AI."); return; }
    setAiBusy(true);
    try {
      const res = await api.post("/ai/ticket-suggest/", { title: form.title, description: form.description });
      setSuggestion(res.data);
      setForm((f) => ({ ...f, priority: res.data.priority }));
    } catch {
      toast("AI suggestion failed — you can still create the ticket normally.", "error");
    } finally { setAiBusy(false); }
  };

  const create = async (e) => {
    e.preventDefault();
    try {
      const payload = { ...form, service: form.service ? Number(form.service) : null };
      await api.post("/tickets/", payload);
      toast("Ticket created and classified automatically.");
      setMsg("Ticket created — it was classified automatically (see Auto Category).");
      setForm({ title: "", description: "", service: "", priority: "medium" });
      setSuggestion(null);
      load();
    } catch (err) { toast(apiError(err, "Could not create ticket."), "error"); }
  };

  return (
    <div className="container">
      <PageHeader title="Support Tickets" subtitle="Create, search and track support requests." crumbs={[{label:"Home",to:"/"},{label:"Tickets"}]} />
      <div className="card">
        <h3>Open a new ticket</h3>
        {msg && <div className="success">{msg}</div>}
        <form onSubmit={create}>
          <div className="field"><label>Title</label>
            <input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} required /></div>
          <div className="field"><label>Description</label>
            <textarea value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} required /></div>
          <div className="field"><label>Service (optional)</label>
            <select value={form.service} onChange={(e) => setForm({ ...form, service: e.target.value })}>
              <option value="">— None —</option>
              {services.map((s) => <option key={s.id} value={s.id}>{s.title}</option>)}
            </select></div>
          <div className="field"><label>Priority</label>
            <select value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value })}>
              <option value="low">Low</option><option value="medium">Medium</option>
              <option value="high">High</option><option value="critical">Critical</option>
            </select></div>
          <div className="toolbar">
            <button className="btn secondary" type="button" onClick={suggestWithAi} disabled={aiBusy}>
              {aiBusy ? "Asking AI…" : "Suggest with AI (Phi-3)"}</button>
            <button className="btn" type="submit">Create Ticket</button>
          </div>
          {suggestion && (
            <div className="success">
              <strong>AI suggestion</strong> ({suggestion.source === "ollama-phi3" ? "Phi-3 via Ollama" : "offline fallback — keyword classifier"}):
              category <strong>{suggestion.category}</strong>, priority <strong>{suggestion.priority}</strong> (filled in above).
              <ul>{suggestion.steps.map((s, i) => <li key={i}>{s}</li>)}</ul>
            </div>
          )}
        </form>
      </div>
      <div className="toolbar">
        <input type="search" placeholder="Search tickets…" value={filters.search}
          onChange={(e) => setFilter("search", e.target.value)} />
        <select value={filters.status} onChange={(e) => setFilter("status", e.target.value)}>
          <option value="">All statuses</option>
          <option value="open">Open</option><option value="in_progress">In Progress</option>
          <option value="resolved">Resolved</option><option value="closed">Closed</option>
        </select>
        <select value={filters.priority} onChange={(e) => setFilter("priority", e.target.value)}>
          <option value="">All priorities</option>
          <option value="low">Low</option><option value="medium">Medium</option>
          <option value="high">High</option><option value="critical">Critical</option>
        </select>
        <select value={filters.category} onChange={(e) => setFilter("category", e.target.value)}>
          <option value="">All categories</option>
          {["IT Consulting", "Network", "Cloud", "Security", "Support"].map((c) =>
            <option key={c} value={c}>{c}</option>)}
        </select>
        <select value={filters.ordering} onChange={(e) => setFilter("ordering", e.target.value)}>
          <option value="-created_at">Newest first</option>
          <option value="created_at">Oldest first</option>
          <option value="-priority">Highest priority</option>
          <option value="priority">Lowest priority</option>
          <option value="sla_due_at">SLA due soonest</option>
          <option value="-sla_due_at">SLA due latest</option>
        </select>
      </div>
      {(user?.role === "admin" || user?.role === "technician") && (
        <div className="toolbar">
          <button className="btn small secondary" type="button"
            onClick={() => downloadCsv("/tickets/export-csv/", "tickets.csv")
              .catch(() => toast("CSV export failed.", "error"))}>Export tickets CSV</button>
        </div>)}
      {loading && <SkeletonCards />}
      {!loading && tickets.map((t) => (
        <div className="card" key={t.id}>
          <Link to={`/tickets/${t.id}`}><strong>#{t.id} {t.title}</strong></Link>
          {" "}<span className={`pill ${t.status}`}>{t.status}</span>
          {" "}<span className={`pill ${t.priority}`}>{t.priority}</span>
          {t.is_overdue
            ? <> <span className="pill critical">{slaText(t)}</span></>
            : t.sla_label && <> <span className="pill low">{slaText(t)}</span></>}
          <p className="muted">By {t.user_name} • Auto category: {t.auto_category} (suggested {t.auto_priority})
            {t.assigned_name ? ` • Assigned to ${t.assigned_name}` : ""}
            {t.attachments?.length ? ` • ${t.attachments.length} attachment(s)` : ""}</p>
          <p>{t.description.slice(0, 160)}</p>
        </div>
      ))}
      {activeFilters.length > 0 && (
        <div className="filter-chips" aria-label="Active filters">
          {activeFilters.map(([k, v]) => (
            <button key={k} type="button" className="chip" onClick={() => setFilter(k, k === "ordering" ? "-created_at" : "")}>
              {k}: {String(v).replace(/_/g, " ")} ×</button>
          ))}
          <button type="button" className="chip clear" onClick={clearFilters}>Clear all filters</button>
        </div>)}
      {!loading && tickets.length === 0 &&
        <EmptyState title="No tickets found" message="Try clearing the filters." />}
      <Pagination page={page} count={count} pageSize={PAGE_SIZE} onPage={setPage} />
    </div>
  );
}
