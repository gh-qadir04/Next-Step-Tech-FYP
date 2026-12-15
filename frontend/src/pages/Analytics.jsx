import { useEffect, useState } from "react";
import PageHeader from "../components/PageHeader";
import { pkr } from "../format";
import api, { downloadCsv } from "../api";
import { toast } from "../components/Toast";

const COLORS = ["#1d4e89", "#c9a227", "#2a7fbe", "#177245", "#b42318", "#5b2a86", "#5f6b76"];
function Bars({ title, rows }) {
  const max = Math.max(1, ...rows.map((r) => Number(r.count) || 0));
  return (<div className="card"><h3>{title}</h3>
    {rows.length === 0 && <p className="muted">No data yet.</p>}
    {rows.map((r, i) => (
      <div key={i} className="bar-row"><span className="bar-label">{String(r.label)}</span>
        <span className="bar-track"><span className="bar-fill" style={{ width: `${((Number(r.count) || 0) / max) * 100}%`, background: COLORS[i % COLORS.length] }} /></span>
        <strong>{r.count}</strong></div>))}
  </div>);
}
function Donut({ title, rows }) {
  const total = rows.reduce((a, r) => a + (Number(r.count) || 0), 0);
  let offset = 25;
  return (<div className="card"><h3>{title}</h3>
    {total === 0 ? <p className="muted">No data yet.</p> : (
      <div className="donut-wrap">
        <svg viewBox="0 0 42 42" className="donut" role="img" aria-label={title}>
          <circle cx="21" cy="21" r="15.9" fill="none" stroke="var(--border)" strokeWidth="5" />
          {rows.map((r, i) => {
            const pct = ((Number(r.count) || 0) / total) * 100;
            const el = <circle key={i} cx="21" cy="21" r="15.9" fill="none"
              stroke={COLORS[i % COLORS.length]} strokeWidth="5"
              strokeDasharray={`${pct} ${100 - pct}`} strokeDashoffset={offset} />;
            offset -= pct; return el;
          })}
          <text x="21" y="23" textAnchor="middle" className="donut-total">{total}</text>
        </svg>
        <ul className="donut-legend">{rows.map((r, i) => (
          <li key={i}><span className="legend-dot" style={{ background: COLORS[i % COLORS.length] }} />
            {String(r.label)} — {r.count}</li>))}</ul>
      </div>)}
  </div>);
}

export default function Analytics() {
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");
  const [days, setDays] = useState("30");
  useEffect(() => {
    setData(null);
    api.get("/dashboard/analytics", { params: { days } }).then((r) => setData(r.data))
      .catch((e) => setErr(e.response?.data?.detail || "Could not load analytics (admin only)."));
  }, [days]);
  if (err) return <div className="container"><PageHeader title="Analytics" subtitle="Advanced platform analytics." /><div className="error">{err}</div></div>;
  const map = (rows, k) => (rows || []).map((r) => ({ label: r[k], count: r.count }));
  return (
    <div className="container">
      <PageHeader title="Analytics" subtitle="Tickets, SLA, revenue (Rs), AI usage and response times."
        crumbs={[{ label: "Home", to: "/" }, { label: "Admin" }, { label: "Analytics" }]} />
      <div className="toolbar" role="group" aria-label="Date range">
        {[["7", "7 days"], ["30", "30 days"], ["90", "90 days"], ["all", "All time"]].map(([v, label]) => (
          <button key={v} className={`btn small ${days === v ? "" : "secondary"}`}
            aria-pressed={days === v} onClick={() => setDays(v)}>{label}</button>))}
        <button className="btn small secondary" onClick={() =>
          downloadCsv("/dashboard/exports/analytics.csv", "analytics.csv")
            .catch(() => toast("CSV export failed.", "error"))}>Export CSV</button>
      </div>
      {!data ? <p className="muted">Loading analytics…</p> : (<>
        <div className="stats-row">
          <div className="stat"><div className="num">{pkr(data.revenue_total)}</div><div className="lbl">Revenue completed (Rs)</div></div>
          <div className="stat"><div className="num">{data.sla_compliance_percent ?? "—"}%</div><div className="lbl">SLA compliance</div></div>
          <div className="stat"><div className="num">{data.overdue_tickets}</div><div className="lbl">SLA overdue</div></div>
          <div className="stat"><div className="num">{data.avg_first_response_hours ?? "—"}h</div><div className="lbl">Avg first response</div></div>
          <div className="stat"><div className="num">{data.avg_resolution_hours ?? "—"}h</div><div className="lbl">Avg resolution</div></div>
          <div className="stat"><div className="num">{data.ai_usage?.total ?? 0}</div><div className="lbl">AI answers ({data.ai_usage?.helpful ?? 0} helpful)</div></div>
        </div>
        <div className="grid">
          <Donut title="Tickets by status" rows={map(data.tickets_by_status, "status")} />
          <Donut title="Tickets by priority" rows={map(data.tickets_by_priority, "priority")} />
          <Bars title="Tickets by category" rows={map(data.tickets_by_category, "auto_category")} />
          <Bars title="Tickets created per day" rows={(data.tickets_daily || []).map((r) => ({ label: r.date, count: r.count }))} />
          <Bars title="AI usage by source" rows={map(data.ai_usage?.by_source, "source")} />
          <Bars title="Payments by status" rows={map(data.payments_by_status, "status")} />
          <Bars title="Revenue by service (PKR)" rows={(data.revenue_by_service || []).map((r) => ({ label: r.service, count: r.total }))} />
          <Bars title="Appointments by status" rows={map(data.appointments_by_status, "status")} />
          <Bars title="Users by role" rows={map(data.users_by_role, "role")} />
        </div>
      </>)}
    </div>
  );
}
