import { useEffect, useState } from "react";
import { pkr } from "../format";
import { Link } from "react-router-dom";
import api from "../api";
import { useAuth } from "../AuthContext";
import { slaText } from "../sla";
import PageHeader from "../components/PageHeader";
import { SkeletonStats, EmptyState } from "../components/Skeleton";
import { Icon } from "../components/Icons";
const CARD_ICONS={users:"users",tickets:"ticket",open_tickets:"ticket",overdue_tickets:"clock",appointments:"calendar",revenue:"wallet",payments:"card",ai_chats:"spark",service_requests:"briefcase",unread_notifications:"bell",assigned_to_me:"ticket",resolved_by_me:"check",my_tickets:"ticket"};

// Role-aware dashboard (v2.1): cards come from /api/dashboard/summary,
// quick links differ for user / technician / admin.
const CARD_LABELS = {
  users: "users", tickets: "tickets", open_tickets: "open tickets",
  overdue_tickets: "SLA overdue", appointments: "appointments",
  revenue: "revenue (Rs)", pending_proposals: "pending proposals",
  unhandled_contact: "unhandled messages", unread_notifications: "unread notifications",
  assigned_to_me: "assigned to me", open_unassigned: "open unassigned",
  overdue_assigned: "my SLA overdue", resolved_by_me: "resolved by me",
  my_proposals: "my proposals", accepted_proposals: "accepted proposals",
  open_requests: "open marketplace requests", my_tickets: "my tickets",
  payments: "payments", service_requests: "service requests", ai_chats: "AI chats",
};
const QUICK_LINKS = {
  user: [["/tickets", "Open a ticket"], ["/ai", "Ask AI Assistant"],
         ["/appointments", "Book appointment"], ["/services", "Browse services"]],
  technician: [["/kanban", "Kanban board"], ["/marketplace", "Marketplace proposals"],
               ["/tickets", "Ticket queue"], ["/chat", "Live chat"]],
  admin: [["/analytics", "Analytics"], ["/audit", "Audit log"],
          ["/tickets", "Ticket manager"], ["/admin", "Admin panel"]],
};

export default function Dashboard() {
  const { user } = useAuth();
  const [summary, setSummary] = useState(null);
  const [tickets, setTickets] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const get = (url) => api.get(url).then((r) => r.data.results || r.data).catch(() => []);
    Promise.all([
      api.get("/dashboard/summary").then((r) => r.data).catch(() => null),
      get("/tickets/?page_size=5"), get("/notifications/"),
    ]).then(([sum, t, n]) => {
      setSummary(sum); setTickets(t); setNotifications(n);
    }).finally(() => setLoading(false));
  }, [user]);

  const role = summary?.role || user?.role || "user";
  return (
    <div className="container">
      <PageHeader title={role === "admin" ? "Admin Dashboard"
          : role === "technician" ? "Technician Dashboard" : `Welcome, ${user?.name}`}
        subtitle="Your work at a glance." crumbs={[{label:"Home",to:"/"},{label:"Dashboard"}]} />
      {loading && <SkeletonStats />}
      {summary && (
        <div className="stats-row">
          {Object.entries(summary.cards).map(([k, v]) => {
            const max = Math.max(1, ...Object.values(summary.cards).map((x) => Number(x) || 0));
            const pct = Math.min(100, Math.round(((Number(v) || 0) / max) * 100));
            return (
            <div className="stat kpi" key={k}><span className="icon-tile"><Icon name={CARD_ICONS[k]||"chart"} /></span>
              <div className="num">{k === "revenue" ? pkr(v) : v}</div>
              <div className="lbl">{CARD_LABELS[k] || k.replace(/_/g, " ")}</div>
              <div className="kpi-bar" aria-hidden="true"><span style={{ width: `${pct}%` }} /></div>
            </div>); })}
        </div>
      )}
      <div className="toolbar">
        {(QUICK_LINKS[role] || QUICK_LINKS.user).map(([to, label]) => (
          <Link key={to} className="btn small secondary" to={to}>{label}</Link>
        ))}
      </div>
      <div className="grid">
        <div className="card"><h3>{role === "user" ? "My recent tickets" : "Recent tickets"}</h3>
          {tickets.map((t) => (
            <p key={t.id}><Link to={`/tickets/${t.id}`}>#{t.id} {t.title}</Link>{" "}
              <span className={`pill ${t.status}`}>{t.status}</span>{" "}
              {t.is_overdue && <span className="pill critical">{slaText(t)}</span>}</p>
          ))}
          {!loading && tickets.length === 0 && (
            <EmptyState title="No tickets yet" actionTo="/tickets" actionLabel="Create a ticket" />)}
        </div>
        <div className="card"><h3>Recent activity</h3>
          {notifications.slice(0, 6).map((n) => (
            <p key={n.id}>{n.is_read ? "✓" : "●"} {n.message}
              <span className="muted"> · {new Date(n.created_at).toLocaleDateString()}</span></p>
          ))}
          {!loading && notifications.length === 0 && <p className="muted">No activity yet.</p>}
          <div className="toolbar">
            <Link className="btn small secondary" to="/notifications">All notifications</Link>
            <Link className="btn small secondary" to="/saved">Saved services</Link>
            <Link className="btn small secondary" to="/settings">Settings</Link>
          </div>
        </div>
      </div>
    </div>
  );
}
