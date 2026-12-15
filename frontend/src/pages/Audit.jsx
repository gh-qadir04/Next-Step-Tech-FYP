import { useEffect, useState } from "react";
import api, { apiError, downloadCsv } from "../api";
import { toast } from "../components/Toast";
import PageHeader from "../components/PageHeader";
import Pagination from "../components/Pagination";
import { SkeletonCards } from "../components/Skeleton";

export default function Audit() {
  const [rows, setRows] = useState([]);
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ action: "", actor: "", search: "" });
  const [page, setPage] = useState(1);
  const [count, setCount] = useState(0);
  const [view, setView] = useState("timeline");
  const PAGE_SIZE = 10;
  const load = (f = filters, p = page) => {
    setLoading(true);
    const params = { page_size: PAGE_SIZE, page: p };
    Object.entries(f).forEach(([k, v]) => { if (v) params[k] = v; });
    api.get("/audit/", { params }).then((r) => { setRows(r.data.results || r.data); setCount(r.data.count ?? (r.data.results || r.data).length); })
      .catch((e) => setErr(apiError(e, "Could not load audit log (admin only).")))
      .finally(() => setLoading(false));
  };
  useEffect(() => { load({ action: "", actor: "", search: "" }); }, []);
  const set = (k, v) => setFilters((f) => ({ ...f, [k]: v }));
  const exportCsv = () => {
    const q = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => { if (v) q.set(k, v); });
    downloadCsv(`/audit/export.csv${q.toString() ? `?${q}` : ""}`, "audit-log.csv")
      .catch(() => toast("CSV export failed.", "error"));
  };
  return (
    <div className="container">
      <PageHeader title="Audit Log" subtitle="Who did what, and when." crumbs={[{label:"Home",to:"/"},{label:"Admin"},{label:"Audit Log"}]} />
      {err && <div className="error">{err}</div>}
      <div className="toolbar">
        <input placeholder="Filter by action…" value={filters.action} onChange={(e) => set("action", e.target.value)} />
        <input placeholder="Filter by actor…" value={filters.actor} onChange={(e) => set("actor", e.target.value)} />
        <input placeholder="Search detail…" value={filters.search} onChange={(e) => set("search", e.target.value)} />
        <button className="btn small" onClick={() => load()}>Apply filters</button>
        <button className="btn small secondary" onClick={exportCsv}>Export audit CSV</button>
        {[["timeline", "Timeline"], ["table", "Table"]].map(([v, label]) => (
          <button key={v} className={`btn small ${view === v ? "" : "secondary"}`}
            aria-pressed={view === v} onClick={() => setView(v)}>{label}</button>))}
      </div>
      {loading && <SkeletonCards count={2} />}
      {view === "timeline" ? (
        <div className="card"><ol className="audit-timeline">
          {rows.map((r) => (
            <li key={r.id}><span className="audit-dot" aria-hidden="true" />
              <div><strong>{r.action}</strong> <span className="muted">{r.entity}#{r.entity_id}</span>
                <p>{r.detail}</p>
                <p className="muted">{r.actor_name || "System"} · {new Date(r.created_at).toLocaleString()}</p></div>
            </li>))}
        </ol>{!loading && rows.length === 0 && !err && <p className="muted">No audit entries match.</p>}</div>
      ) : (
      <div className="card table-wrap"><table>
        <thead><tr><th>When</th><th>Actor</th><th>Action</th><th>Entity</th><th>Detail</th></tr></thead>
        <tbody>{rows.map((r) => (
          <tr key={r.id}><td>{new Date(r.created_at).toLocaleString()}</td><td>{r.actor_name || "—"}</td>
            <td>{r.action}</td><td>{r.entity}#{r.entity_id}</td><td>{r.detail}</td></tr>
        ))}</tbody>
      </table>{!loading && rows.length === 0 && !err && <p className="muted">No audit entries match.</p>}</div>)}
      <Pagination page={page} count={count} pageSize={PAGE_SIZE}
        onPage={(p) => { setPage(p); load(filters, p); }} />
    </div>
  );
}
