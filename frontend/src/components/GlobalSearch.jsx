import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../api";
import { useAuth } from "../AuthContext";
import { Icon } from "./Icons";

// Global search (v3.1): services, knowledge base and own tickets via existing
// APIs, client-side filtered. Open with the button or Ctrl+K / Cmd+K.
export default function GlobalSearch() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [busy, setBusy] = useState(false);
  const [active, setActive] = useState(0);
  const inputRef = useRef(null);
  const boxRef = useRef(null);

  useEffect(() => {
    const onKey = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault(); setOpen(true);
      }
      if (e.key === "Escape") setOpen(false);
    };
    const onClick = (e) => { if (boxRef.current && !boxRef.current.contains(e.target)) setOpen(false); };
    window.addEventListener("keydown", onKey);
    document.addEventListener("mousedown", onClick);
    return () => { window.removeEventListener("keydown", onKey); document.removeEventListener("mousedown", onClick); };
  }, []);
  useEffect(() => { if (open) inputRef.current?.focus(); }, [open]);

  useEffect(() => {
    const q = query.trim().toLowerCase();
    if (!open || q.length < 2) { setResults([]); return; }
    setBusy(true);
    const t = setTimeout(() => {
      const get = (url) => api.get(url).then((r) => r.data.results || r.data).catch(() => []);
      Promise.all([
        get("/services/?page_size=100"), get("/knowledge/?page_size=100"),
        user ? get("/tickets/?page_size=100") : Promise.resolve([]),
        user ? api.get(`/network/search/?q=${encodeURIComponent(q)}`).then((r) => r.data).catch(() => ({ people: [], jobs: [], posts: [] })) : Promise.resolve({ people: [], jobs: [], posts: [] }),
      ]).then(([services, articles, tickets, net]) => {
        const match = (text) => (text || "").toLowerCase().includes(q);
        setResults([
          ...services.filter((s) => match(s.title) || match(s.description))
            .slice(0, 4).map((s) => ({ kind: "Service", label: s.title, to: `/services/${s.id}` })),
          ...articles.filter((a) => match(a.title) || match(a.body))
            .slice(0, 4).map((a) => ({ kind: "Knowledge", label: a.title, to: "/knowledge" })),
          ...tickets.filter((t) => match(t.title) || match(t.description) || String(t.id) === q)
            .slice(0, 4).map((t) => ({ kind: "Ticket", label: `#${t.id} ${t.title}`, to: `/tickets/${t.id}` })),
          ...(net.people || []).map((p) => ({ kind: "Person", label: `${p.name}${p.headline ? " — " + p.headline : ""}`, to: "/network" })),
          ...(net.jobs || []).map((j) => ({ kind: "Job", label: `${j.title} · ${j.company}`, to: "/jobs" })),
          ...(net.posts || []).map((x) => ({ kind: "Post", label: `${x.author_name}: ${x.text}`, to: `/community?post=${x.id}` })),
        ]);
      }).finally(() => setBusy(false));
    }, 250);
    return () => clearTimeout(t);
  }, [query, open, user]);


  const actions = [
    { kind: "Go", label: "Home", to: "/" }, { kind: "Go", label: "Services", to: "/services" },
    { kind: "Go", label: "Knowledge Base", to: "/knowledge" },
    { kind: "Go", label: "Help Center", to: "/help" }, { kind: "Go", label: "System Status", to: "/status" },
    ...(user ? [
      { kind: "Go", label: "Dashboard", to: "/dashboard" }, { kind: "Action", label: "New ticket", to: "/tickets" },
      { kind: "Go", label: "Kanban Board", to: "/kanban" }, { kind: "Action", label: "Book appointment", to: "/appointments" },
      { kind: "Go", label: "Payments (NayaPay Rs 1)", to: "/payments" },
      { kind: "Go", label: "Live Chat", to: "/chat" }, { kind: "Go", label: "AI Assistant", to: "/ai" },
      { kind: "Go", label: "Notifications", to: "/notifications" },
      { kind: "Go", label: "Saved Services", to: "/saved" }, { kind: "Go", label: "Settings", to: "/settings" },
      { kind: "Go", label: "Profile", to: "/profile" },
    ] : [{ kind: "Go", label: "Login", to: "/login" }, { kind: "Go", label: "Register", to: "/register" }]),
    ...(user?.role === "admin" ? [
      { kind: "Admin", label: "Analytics", to: "/analytics" }, { kind: "Admin", label: "Audit Log", to: "/audit" },
      { kind: "Admin", label: "Admin Panel", to: "/admin" }, { kind: "Admin", label: "Export Center", to: "/exports" },
      { kind: "Admin", label: "Permissions", to: "/permissions" },
    ] : []),
  ];
  const q = query.trim().toLowerCase();
  const shownActions = actions.filter((a) => !q || a.label.toLowerCase().includes(q)).slice(0, 8);
  const allItems = [...shownActions, ...results];
  const go = (item) => {
    setOpen(false); setQuery(""); setActive(0);
    if (item.run) item.run(); else navigate(item.to);
  };
  const onInputKey = (e) => {
    if (e.key === "ArrowDown") { e.preventDefault(); setActive((a) => Math.min(a + 1, allItems.length - 1)); }
    if (e.key === "ArrowUp") { e.preventDefault(); setActive((a) => Math.max(a - 1, 0)); }
    if (e.key === "Enter" && allItems[active]) { e.preventDefault(); go(allItems[active]); }
  };
  return (
    <div className="global-search" ref={boxRef}>
      <button type="button" className="nav-search-btn" aria-label="Command palette (Ctrl+K)"
        aria-expanded={open} onClick={() => setOpen((o) => !o)}>
        <Icon name="search" size={16} /> <span className="nav-search-label">Search</span> <kbd>Ctrl K</kbd>
      </button>
      {open && (
        <div className="search-panel" role="dialog" aria-label="Global search">
          <input ref={inputRef} type="search" value={query}
            placeholder="Search or type a command… (↑↓ + Enter)"
            aria-label="Search services, articles and tickets"
            onChange={(e) => { setQuery(e.target.value); setActive(0); }} onKeyDown={onInputKey} />
          {busy && <p className="muted search-note">Searching…</p>}
          {!busy && query.trim().length >= 2 && allItems.length === 0 &&
            <p className="muted search-note">No results for “{query.trim()}”.</p>}
          {allItems.map((r, i) => (
            <button type="button" key={i} aria-selected={i === active}
              className={`search-result ${i === active ? "active" : ""}`}
              onMouseEnter={() => setActive(i)} onClick={() => go(r)}>
              <span className="pill low">{r.kind}</span> {r.label}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
