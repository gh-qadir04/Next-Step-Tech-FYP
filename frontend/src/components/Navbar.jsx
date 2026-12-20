import { useEffect, useRef, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import api from "../api";
import { useAuth } from "../AuthContext";
import GlobalSearch from "./GlobalSearch";
import { BrandMark, Icon } from "./Icons";

// Sticky grouped navigation (v3.1): active-page highlighting, avatar initials,
// notification bell with dropdown preview, global search (Ctrl+K), menus that
// close on Escape / click-outside, polished mobile hamburger panel.
export default function Navbar() {
  const { user, logout } = useAuth();
  const [notifications, setNotifications] = useState([]);
  const [openMenu, setOpenMenu] = useState("");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const navRef = useRef(null);
  const navigate = useNavigate();
  const location = useLocation();
  const unread = notifications.filter((n) => !n.is_read).length;
  const initials = (user?.name || "?").split(/\s+/).slice(0, 2)
    .map((w) => w[0]?.toUpperCase()).join("") || "?";

  const loadNotifications = () => {
    if (!user) return;
    api.get("/notifications/?page_size=10")
      .then((res) => setNotifications(res.data.results || res.data)).catch(() => {});
  };
  useEffect(loadNotifications, [user, location.pathname]);
  useEffect(() => {  // keep bell unread count fresh
    if (!user) return undefined;
    const id = setInterval(loadNotifications, 30000);
    return () => clearInterval(id);
  }, [user]);
  const openNotification = async (n) => {
    close();
    if (!n.is_read) { try { await api.post(`/notifications/${n.id}/mark_read/`); } catch { /* still open */ } }
    navigate(n.link || "/notifications");
    loadNotifications();
  };
  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 4);
    const onKey = (e) => { if (e.key === "Escape") { setOpenMenu(""); setMobileOpen(false); } };
    const onClick = (e) => {
      if (navRef.current && !navRef.current.contains(e.target)) setOpenMenu("");
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("keydown", onKey);
    document.addEventListener("mousedown", onClick);
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("keydown", onKey);
      document.removeEventListener("mousedown", onClick);
    };
  }, []);

  const close = () => { setOpenMenu(""); setMobileOpen(false); };
  const handleLogout = () => { close(); logout(); navigate("/"); };
  const toggle = (name) => setOpenMenu((m) => (m === name ? "" : name));
  const markAllRead = async () => {
    try { await api.post("/notifications/mark_all_read/"); } catch { /* preview still refreshes */ }
    loadNotifications();
  };
  const inGroup = (paths) => paths.some((p) => location.pathname.startsWith(p));

  const Menu = ({ name, label, paths, children }) => (
    <div className="nav-menu">
      <button type="button" aria-haspopup="true" aria-expanded={openMenu === name}
        className={`nav-menu-btn ${inGroup(paths) ? "active" : ""}`}
        onClick={() => toggle(name)}>{label} ▾</button>
      <div className={`nav-dropdown ${openMenu === name ? "open" : ""}`} onClick={close}>
        {children}
      </div>
    </div>
  );
  const item = (to, label) => (
    <NavLink key={to} to={to} className={({ isActive }) => isActive ? "active" : ""}>{label}</NavLink>
  );

  return (
    <header className={`navbar ${user ? "is-logged" : "is-guest"} ${scrolled ? "scrolled" : ""}`} ref={navRef}>
      <div className="navbar-inner">
        <Link className="brand" to="/" onClick={close}><BrandMark /> Next Step <span>Tech</span></Link>
        <GlobalSearch />
        <button type="button" className="nav-burger" aria-label="Toggle navigation"
          aria-expanded={mobileOpen} onClick={() => setMobileOpen((o) => !o)}><Icon name={mobileOpen ? "x" : "menu"} size={20} /></button>
        <nav className={`nav-links ${mobileOpen ? "open" : ""}`} aria-label="Main">
          {user && (
            <NavLink to="/community" onClick={close}
              className={({ isActive }) => `nav-feed-link ${isActive ? "active" : ""}`}>
              <Icon name="feed" size={17} /> Feed
            </NavLink>
          )}
          <Menu name="services" label="Services" paths={["/services", "/knowledge", "/marketplace", "/contact"]}>
            {item("/services", "Service Catalog")}
            {item("/knowledge", "Knowledge Base")}
            {user && item("/marketplace", "Marketplace")}
            {item("/contact", "Contact")}
          </Menu>
          <Menu name="company" label="Company" paths={["/about", "/help", "/status", "/faq", "/privacy", "/terms"]}>
            {item("/about", "About")}
            {item("/help", "Help Center")}
            {item("/status", "System Status")}
            {item("/faq", "FAQ")}
            {item("/privacy", "Privacy policy")}
            {item("/terms", "Terms of service")}
          </Menu>
          {user && (
            <Menu name="support" label="Support"
              paths={["/dashboard", "/tickets", "/kanban", "/appointments", "/payments", "/chat", "/ai", "/notifications", "/saved", "/settings"]}>
              {item("/dashboard", "Dashboard")}
              {item("/tickets", "Tickets")}
              {item("/kanban", "Kanban Board")}
              {item("/appointments", "Appointments")}
              {item("/payments", "Payments")}
              {item("/chat", "Live Chat")}
              {item("/ai", "AI Assistant")}
              {item("/notifications", "Notifications")}
              {item("/saved", "Saved Services")}
              {item("/settings", "Settings")}
            </Menu>
          )}
          {user && (
            <Menu name="network" label="Network" paths={["/network", "/jobs", "/community"]}>
              {item("/network", "People & Connections")}
              {item("/jobs", "Jobs & Internships")}
              {item("/community", "Community Feed")}
            </Menu>
          )}
          {user?.role === "admin" && (
            <Menu name="admin" label="Admin" paths={["/analytics", "/audit", "/admin", "/exports", "/permissions"]}>
              {item("/analytics", "Analytics")}
              {item("/audit", "Audit Log")}
              {item("/admin", "Admin Panel")}
              {item("/exports", "Export Center")}
              {item("/permissions", "Permissions")}
            </Menu>
          )}
          <div className="nav-right">
            {user ? (
              <>
                <div className="nav-menu">
                  <button type="button" className="nav-bell" aria-label={`Notifications, ${unread} unread`}
                    aria-haspopup="true" aria-expanded={openMenu === "notifications"}
                    onClick={() => toggle("notifications")}>
                    <Icon name="bell" size={19} />{unread > 0 && <span className="badge-unread">{unread}</span>}
                  </button>
                  <div className={`nav-dropdown notif-dropdown ${openMenu === "notifications" ? "open" : ""}`}>
                    <div className="notif-head"><strong>Notifications</strong>
                      {unread > 0 && <button type="button" className="link-btn" onClick={markAllRead}>Mark all read</button>}
                    </div>
                    {notifications.length === 0 && <p className="muted notif-empty">No notifications yet.</p>}
                    {notifications.slice(0, 6).map((n) => (
                      <button type="button" key={n.id} className={`notif-item ${n.is_read ? "" : "unread"}`}
                        onClick={() => openNotification(n)}>
                        {n.is_read ? "✓" : "●"} {n.message}
                        <span className="notif-time">{new Date(n.created_at).toLocaleString()}</span>
                      </button>
                    ))}
                    <Link to="/notifications" onClick={close}>View all notifications</Link>
                  </div>
                </div>
                {user.avatar_url
                  ? <img loading="lazy" decoding="async" className="avatar" src={user.avatar_url} alt="" onError={(e)=>{e.currentTarget.style.display="none";}} />
                  : <span className="avatar" aria-hidden="true">{initials}</span>}
                <span className="nav-user">{user.name} ({user.role})</span>
                <Link className="btn ghost small" to="/profile" onClick={close}>Profile</Link>
                <button className="btn small" onClick={handleLogout}>Logout</button>
              </>
            ) : (
              <>
                <Link className="btn ghost small" to="/login" onClick={close}>Login</Link>
                <Link className="btn small" to="/register" onClick={close}>Register</Link>
              </>
            )}
          </div>
        </nav>
      </div>
    </header>
  );
}
