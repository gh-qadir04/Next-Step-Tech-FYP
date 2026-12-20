import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import api from "../api";
import { useAuth } from "../AuthContext";
import { Icon } from "./Icons";
import PersonAvatar from "./PersonAvatar";

// v52 messaging dock: bottom-right recent chats popup (LinkedIn-style).
export default function MessagingDock() {
  const { user } = useAuth();
  const location = useLocation();
  const [open, setOpen] = useState(false);
  const [rooms, setRooms] = useState([]);
  useEffect(() => {
    if (!user) return;
    const load = () => api.get("/chat/rooms/")
      .then((r) => setRooms((r.data.results || r.data).slice(0, 8))).catch(() => {});
    load();
    const id = setInterval(load, 30000);
    return () => clearInterval(id);
  }, [user, location.pathname]);
  if (!user || location.pathname === "/chat") return null;
  const unread = rooms.reduce((n, r) => n + (r.unread_count || 0), 0);
  const title = (r) => r.peer_name || r.title || r.customer_name || "Support chat";
  return (
    <div className={`msg-dock ${open ? "open" : ""}`}>
      <button type="button" className="msg-dock-head" aria-expanded={open}
        onClick={() => setOpen((o) => !o)}>
        <Icon name="message" size={18} /> Messaging
        {unread > 0 && <span className="msg-dock-badge">{unread}</span>}
        <span aria-hidden="true">{open ? "▾" : "▴"}</span>
      </button>
      {open && (
        <div className="msg-dock-list">
          {rooms.length === 0 && <p className="muted">No chats yet. Message someone from Feed or Network.</p>}
          {rooms.map((r) => (
            <Link key={r.id} to={`/chat?room=${r.id}`} className="msg-dock-row" onClick={() => setOpen(false)}>
              <PersonAvatar name={title(r)} size={38} />
              <span className="msg-dock-main">
                <strong>{title(r)}</strong>
                <small className="muted">{r.last_message || "Start chatting"}</small>
              </span>
              {r.unread_count > 0 && <span className="msg-dock-badge">{r.unread_count}</span>}
            </Link>
          ))}
          <Link to="/chat" className="msg-dock-all" onClick={() => setOpen(false)}>Open all messages →</Link>
        </div>
      )}
    </div>
  );
}
