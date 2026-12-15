import { useEffect, useState } from "react";
import PageHeader from "../components/PageHeader";
import { Link } from "react-router-dom";
import api from "../api";
import { toast } from "../components/Toast";
import { slaText } from "../sla";

const COLUMNS = [
  { key: "open", label: "Open" },
  { key: "in_progress", label: "In Progress" },
  { key: "resolved", label: "Resolved" },
  { key: "closed", label: "Closed" },
];

export default function Kanban() {
  const [tickets, setTickets] = useState([]);
  const [msg, setMsg] = useState("");
  const [loading, setLoading] = useState(true);
  const load = () => { setLoading(true); api.get("/tickets/?page_size=100").then((r) => setTickets(r.data.results || r.data)).catch(() => toast("Could not load board.", "error")).finally(() => setLoading(false)); };
  useEffect(load, []);

  const move = async (ticket, newStatus) => {
    if (ticket.status === newStatus) return;
    try {
      await api.post(`/tickets/${ticket.id}/set_status/`, { status: newStatus });
      setMsg(`Ticket #${ticket.id} moved to ${newStatus.replace("_", " ")}.`);
      load();
    } catch (err) {
      setMsg(err.response?.data?.detail || "Could not move ticket (permission?).");
    }
  };
  const onDrop = (e, status) => {
    e.preventDefault();
    const id = Number(e.dataTransfer.getData("text/plain"));
    const ticket = tickets.find((t) => t.id === id);
    if (ticket) move(ticket, status);
  };

  return (
    <div className="container wide">
      <PageHeader title="Ticket Kanban Board" subtitle="Drag tickets between stages, or use the move buttons." />
      <p className="muted">Drag a card or use its move buttons.</p>
      {msg && <div className="success">{msg}</div>}
      {loading && <p className="muted">Loading board…</p>}
      <div className="kanban">
        {COLUMNS.map((col) => (
          <div key={col.key} className="kanban-col"
            onDragOver={(e) => e.preventDefault()} onDrop={(e) => onDrop(e, col.key)}>
            <h3>{col.label} ({tickets.filter((t) => t.status === col.key).length})</h3>
            {tickets.filter((t) => t.status === col.key).map((t) => (
              <div key={t.id} className="kanban-card" draggable
                onDragStart={(e) => e.dataTransfer.setData("text/plain", String(t.id))}>
                <Link to={`/tickets/${t.id}`}><strong>#{t.id} {t.title}</strong></Link>
                <p><span className={`pill ${t.priority}`}>{t.priority}</span>{" "}
                  <span className="pill low">{t.auto_category}</span>{" "}
                  {t.is_overdue ? <span className="pill critical">{slaText(t)}</span> : t.sla_label && <span className="pill low">{slaText(t)}</span>}</p>
                <p className="muted">{t.user_name}{t.assigned_name ? ` • ${t.assigned_name}` : " • Unassigned"}
                  </p>
                <div className="toolbar">
                  {COLUMNS.filter((c) => c.key !== t.status).map((c) => (
                    <button key={c.key} className="btn small secondary" onClick={() => move(t, c.key)}>→ {c.label}</button>
                  ))}
                </div>
              </div>
            ))}
            {tickets.filter((t) => t.status === col.key).length === 0 && <p className="muted">No tickets</p>}
          </div>
        ))}
      </div>
    </div>
  );
}
