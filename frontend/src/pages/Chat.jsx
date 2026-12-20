import { useEffect, useRef, useState } from "react";
import { TimeLabel } from "../components/PersonAvatar";
import { useSearchParams } from "react-router-dom";
import PageHeader from "../components/PageHeader";
import api, { apiError } from "../api";
import { useAuth } from "../AuthContext";

// Live chat (UC-6, v4): WebSocket first (presence, typing, read ticks),
// automatic fallback to 5-second polling if the socket fails.
export default function Chat() {
  const { user } = useAuth();
  const [params] = useSearchParams();
  const [rooms, setRooms] = useState([]);
  const [room, setRoom] = useState(null);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [presence, setPresence] = useState([]);
  const [staffOnline, setStaffOnline] = useState(false);
  const [typingName, setTypingName] = useState("");
  const [live, setLive] = useState(false);
  const bottomRef = useRef(null);
  const socketRef = useRef(null);
  const typingTimer = useRef(null);
  const lastTypingSent = useRef(0);

  const loadRooms = () => api.get("/chat/rooms/")
    .then((res) => setRooms(res.data.results || res.data))
    .catch((e) => setError(apiError(e, "Could not load chats.")))
    .finally(() => setLoading(false));
  useEffect(() => { loadRooms(); }, []);
  // v32: Message button opens /chat?room=<id> directly.
  useEffect(() => {
    const rid = params.get("room");
    if (rid) api.get(`/chat/rooms/${rid}/`).then((res) => setRoom(res.data))
      .catch((e) => setError(apiError(e, "Could not open chat.")));
  }, []);

  const openGeneral = async () => {
    const res = await api.post("/chat/rooms/general/", {});
    setRoom(res.data);
    loadRooms();
  };

  const appendMessage = (msg) => setRoom((r) => {
    if (!r || (r.messages || []).some((m) => m.id === msg.id)) return r;
    return { ...r, messages: [...(r.messages || []), msg] };
  });

  useEffect(() => {
    if (!room) return;
    let closed = false;
    let pollId = null;
    const startPolling = () => {
      if (pollId) return;
      const tick = () => api.get(`/chat/rooms/${room.id}/`)
        .then((res) => setRoom(res.data)).catch(() => {});
      pollId = setInterval(() => { tick(); loadRooms(); }, 5000);
    };
    api.get(`/chat/rooms/${room.id}/`).then((res) => setRoom(res.data)).catch(() => {});
    const wsBase = import.meta.env.VITE_WS_BASE_URL || `${window.location.protocol === "https:" ? "wss" : "ws"}://${window.location.host}`;
    const token = localStorage.getItem("access") || "";
    const ws = new WebSocket(
      `${wsBase}/ws/chat/${room.id}/?token=${encodeURIComponent(token)}`);
    socketRef.current = ws;
    ws.onopen = () => setLive(true);
    ws.onmessage = (ev) => {
      const data = JSON.parse(ev.data);
      if (data.type === "message") { appendMessage(data.message); loadRooms(); }
      if (data.type === "presence") {
        setPresence(data.users || []); setStaffOnline(!!data.staff_online);
      }
      if (data.type === "typing") {
        setTypingName(data.name);
        clearTimeout(typingTimer.current);
        typingTimer.current = setTimeout(() => setTypingName(""), 3000);
      }
      if (data.type === "read" && data.user_id !== user?.id) {
        setRoom((r) => r && ({ ...r, messages: (r.messages || []).map((m) =>
          m.sender === user?.id && !(m.read_by || []).includes(data.user_id)
            ? { ...m, read_by: [...(m.read_by || []), data.user_id] } : m) }));
      }
    };
    ws.onerror = () => { setLive(false); startPolling(); };
    ws.onclose = () => { setLive(false); if (!closed) startPolling(); };
    return () => {
      closed = true;
      if (pollId) clearInterval(pollId);
      ws.close();
      socketRef.current = null;
      setPresence([]); setStaffOnline(false); setTypingName("");
    };
  }, [room?.id]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [room?.messages?.length]);

  const send = async (e) => {
    e.preventDefault();
    if (!message.trim() || !room) return;
    const text = message;
    setMessage("");
    if (socketRef.current?.readyState === WebSocket.OPEN) {
      socketRef.current.send(JSON.stringify({ type: "message", text }));
    } else {
      await api.post(`/chat/rooms/${room.id}/send/`, { message: text });
      const res = await api.get(`/chat/rooms/${room.id}/`);
      setRoom(res.data);
    }
  };

  const onType = (e) => {
    setMessage(e.target.value);
    const now = Date.now();
    if (socketRef.current?.readyState === WebSocket.OPEN
        && now - lastTypingSent.current > 2000) {
      lastTypingSent.current = now;
      socketRef.current.send(JSON.stringify({ type: "typing" }));
    }
  };

  const ticks = (m) => {
    if (m.sender !== user?.id || m.is_system) return "";
    const read = (m.read_by || []).some((id) => id !== user?.id);
    return read ? " ✓✓ read" : " ✓ sent";
  };

  return (
    <div className="container">
      <PageHeader title="Messages" subtitle="Chat with members and technicians. Support hours Mon–Sat, 9 AM – 6 PM (PKT)." />
      <div className="toolbar">
        <button className="btn small" onClick={openGeneral}>Open General Support Chat</button>
        {room && <span className={`pill ${live ? "resolved" : "pending"}`}>
          {live ? "● Live" : "○ Polling fallback"}</span>}
        {room && <span className="muted">
          {room.peer ? "Direct chat" : `Technician ${staffOnline ? "online" : "offline"}`}
          {presence.length > 0 && ` • In chat: ${presence.map((u) => u.name).join(", ")}`}
        </span>}
      </div>
      {error && <div className="error">{error}</div>}
      {loading && <p className="muted">Loading chats…</p>}
      <div className="chat-layout">
        <div className="card">
          <h3>Your chats</h3>
          {rooms.map((r) => (
            <a key={r.id} href="#" className="room-item"
               onClick={(e) => { e.preventDefault(); setRoom(r); }}>
              <strong>{r.peer ? (r.user === user?.id ? r.peer_name : r.user_name) : r.title}</strong>{r.ticket ? ` (Ticket #${r.ticket})` : ""}
              {r.unread_count > 0 && <> <span className="unread-badge">{r.unread_count}</span></>}
              <span className="room-meta">{r.customer_name}
                {r.last_message ? ` — ${r.last_message}` : ""}
                {r.last_message_at ? <> • <TimeLabel iso={r.last_message_at} /></> : ""}</span>
            </a>
          ))}
          {rooms.length === 0 && <p className="muted">No chats yet.</p>}
        </div>
        <div className="card">
          {room ? (
            <>
              <h3>{room.peer ? (room.user === user?.id ? room.peer_name : room.user_name) : room.title}</h3>
              <div className="chat-box">
                {(room.messages || []).map((m) => (
                  <div key={m.id} className={`chat-msg ${m.is_system ? "system" : m.sender === user?.id ? "own" : ""}`}>
                    <div className="bubble">{m.message}</div>
                    <div className="meta">{m.sender_name} ({m.sender_role}) • <TimeLabel iso={m.created_at} />{ticks(m)}</div>
                  </div>
                ))}
                <div ref={bottomRef} />
              </div>
              {typingName && <p className="muted">{typingName} is typing…</p>}
              <form onSubmit={send} className="chat-form">
                <input value={message} onChange={onType} placeholder="Type your message…" />
                <button className="btn" type="submit">Send</button>
              </form>
            </>
          ) : <p className="muted">Select a chat.</p>}
        </div>
      </div>
    </div>
  );
}
