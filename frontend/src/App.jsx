import { lazy, Suspense, useEffect } from "react";
import { prefetchApi } from "./api";
import { Link, NavLink, Route, Routes, useLocation } from "react-router-dom";
import { useAuth } from "./AuthContext";
import { BrandMark, Icon } from "./components/Icons";
import Navbar from "./components/Navbar";
import { ToastHost } from "./components/Toast";
import ProtectedRoute from "./components/ProtectedRoute";
const Admin = lazy(() => import("./pages/Admin"));
const AiAssistant = lazy(() => import("./pages/AiAssistant"));
const Analytics = lazy(() => import("./pages/Analytics"));
const Audit = lazy(() => import("./pages/Audit"));
const Kanban = lazy(() => import("./pages/Kanban"));
const Marketplace = lazy(() => import("./pages/Marketplace"));
const Appointments = lazy(() => import("./pages/Appointments"));
const Chat = lazy(() => import("./pages/Chat"));
const Contact = lazy(() => import("./pages/Contact"));
const Dashboard = lazy(() => import("./pages/Dashboard"));
const Home = lazy(() => import("./pages/Home"));
const Knowledge = lazy(() => import("./pages/Knowledge"));
const Login = lazy(() => import("./pages/Login"));
const Payments = lazy(() => import("./pages/Payments"));
const Profile = lazy(() => import("./pages/Profile"));
const Register = lazy(() => import("./pages/Register"));
const ServiceDetail = lazy(() => import("./pages/ServiceDetail"));
const Services = lazy(() => import("./pages/Services"));
const TicketDetail = lazy(() => import("./pages/TicketDetail"));
import ErrorBoundary from "./components/ErrorBoundary";
const NotFound = lazy(() => import("./pages/NotFound"));
const ForgotPassword = lazy(() => import("./pages/ForgotPassword"));
const ResetPassword = lazy(() => import("./pages/ResetPassword"));
const Invoice = lazy(() => import("./pages/Invoice"));
const Tickets = lazy(() => import("./pages/Tickets"));
const Network = lazy(() => import("./pages/Network"));
const Jobs = lazy(() => import("./pages/Jobs"));
const Community = lazy(() => import("./pages/Community"));
const About = lazy(() => import("./pages/InfoPages").then(m => ({ default: m.About })));
const Faq = lazy(() => import("./pages/InfoPages").then(m => ({ default: m.Faq })));
const Privacy = lazy(() => import("./pages/InfoPages").then(m => ({ default: m.Privacy })));
const Terms = lazy(() => import("./pages/InfoPages").then(m => ({ default: m.Terms })));
const HelpCenter = lazy(() => import("./pages/ExtraPages").then(m => ({ default: m.HelpCenter })));
const SystemStatus = lazy(() => import("./pages/ExtraPages").then(m => ({ default: m.SystemStatus })));
const NotificationsPage = lazy(() => import("./pages/ExtraPages").then(m => ({ default: m.NotificationsPage })));
const SavedServices = lazy(() => import("./pages/ExtraPages").then(m => ({ default: m.SavedServices })));
const Settings = lazy(() => import("./pages/ExtraPages").then(m => ({ default: m.Settings })));
const ExportCenter = lazy(() => import("./pages/ExtraPages").then(m => ({ default: m.ExportCenter })));
const Permissions = lazy(() => import("./pages/ExtraPages").then(m => ({ default: m.Permissions })));

export default function App() {
  const { user } = useAuth();
  const location = useLocation();
  useEffect(() => { // v55: idle + hover/touch prefetch of chunk AND data,
    // so a click opens the page already loaded (target: under 1 second).
    const ROUTES = {
      "/community": [() => import("./pages/Community"), "/network/feed/"],
      "/network": [() => import("./pages/Network"), "/network/people/"],
      "/jobs": [() => import("./pages/Jobs"), "/network/jobs/"],
      "/services": [() => import("./pages/Services"), "/services/"],
      "/dashboard": [() => import("./pages/Dashboard"), "/dashboard/summary"],
      "/tickets": [() => import("./pages/Tickets"), null],
      "/chat": [() => import("./pages/Chat"), null],
      "/ai": [() => import("./pages/AiAssistant"), null],
      "/knowledge": [() => import("./pages/Knowledge"), "/knowledge/"],
      "/payments": [() => import("./pages/Payments"), null],
      "/profile": [() => import("./pages/Profile"), null],
    };
    const warmed = new Set();
    const warm = (path) => {
      const entry = ROUTES[path];
      if (!entry || warmed.has(path)) return;
      warmed.add(path);
      entry[0]().catch(() => {});
      if (entry[1] && localStorage.getItem("access")) prefetchApi(entry[1]);
      else if (entry[1] && (path === "/services" || path === "/knowledge"))
        prefetchApi(entry[1]);
    };
    const onIntent = (e) => {
      const a = e.target.closest && e.target.closest("a[href^='/']");
      if (a) warm(new URL(a.href).pathname);
    };
    document.addEventListener("pointerover", onIntent, { passive: true });
    document.addEventListener("touchstart", onIntent, { passive: true });
    document.addEventListener("focusin", onIntent);
    const idle = window.requestIdleCallback || ((f) => setTimeout(f, 1200));
    const id = idle(() => { // stagger so prefetch never competes with paint
      ["/community", "/services", "/jobs", "/network", "/dashboard"]
        .forEach((p, i) => setTimeout(() => warm(p), i * 350));
      prefetchApi("/network/home-preview/");
    });
    return () => { document.removeEventListener("pointerover", onIntent);
      document.removeEventListener("touchstart", onIntent);
      document.removeEventListener("focusin", onIntent);
      if (window.cancelIdleCallback) window.cancelIdleCallback(id); };
  }, []);
  useEffect(() => {
    const titles = { "/": "Home", "/services": "Services", "/ai": "AI Assistant", "/dashboard": "Dashboard", "/tickets": "Tickets", "/chat": "Live Chat", "/profile": "Profile", "/payments": "Payments", "/login": "Sign in" };
    document.title = `${titles[location.pathname] || "Next Step Tech"} — Next Step Tech`;
    window.scrollTo({ top: 0 });
  }, [location.pathname]);
  if (typeof document !== "undefined") {
    document.documentElement.classList.toggle(
      "density-compact", localStorage.getItem("nst-density") === "compact");
    document.documentElement.classList.remove("dark"); localStorage.removeItem("nst-theme");
  }
  return (
    <>
      <a className="skip-link" href="#main">Skip to content</a>
      <Navbar />
      <ToastHost />
      <main id="main" tabIndex={-1} className={location.pathname === "/community" ? "main-community" : ""}>
      <ErrorBoundary>
      <Suspense fallback={<div className="container page-skeleton" role="status" aria-live="polite" aria-label="Loading">
        <div className="sk sk-title" /><div className="sk sk-line" />
        <div className="sk-grid"><div className="sk sk-card" /><div className="sk sk-card" /><div className="sk sk-card" /></div>
      </div>}>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/services" element={<Services />} />
        <Route path="/services/:id" element={<ServiceDetail />} />
        <Route path="/knowledge" element={<Knowledge />} />
        <Route path="/contact" element={<Contact />} />
        <Route path="/about" element={<About />} />
        <Route path="/faq" element={<Faq />} />
        <Route path="/privacy" element={<Privacy />} />
        <Route path="/terms" element={<Terms />} />
        <Route path="/help" element={<HelpCenter />} />
        <Route path="/status" element={<SystemStatus />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/forgot-password" element={<ForgotPassword />} />
        <Route path="/reset-password" element={<ResetPassword />} />
        <Route path="/dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
        <Route path="/tickets" element={<ProtectedRoute><Tickets /></ProtectedRoute>} />
        <Route path="/tickets/:id" element={<ProtectedRoute><TicketDetail /></ProtectedRoute>} />
        <Route path="/appointments" element={<ProtectedRoute><Appointments /></ProtectedRoute>} />
        <Route path="/payments" element={<ProtectedRoute><Payments /></ProtectedRoute>} />
        <Route path="/payments/:id/invoice" element={<ProtectedRoute><Invoice /></ProtectedRoute>} />
        <Route path="/chat" element={<ProtectedRoute><Chat /></ProtectedRoute>} />
        <Route path="/ai" element={<ProtectedRoute><AiAssistant /></ProtectedRoute>} />
        <Route path="/kanban" element={<ProtectedRoute><Kanban /></ProtectedRoute>} />
        <Route path="/marketplace" element={<ProtectedRoute><Marketplace /></ProtectedRoute>} />
        <Route path="/analytics" element={<ProtectedRoute roles={["admin"]}><Analytics /></ProtectedRoute>} />
        <Route path="/audit" element={<ProtectedRoute roles={["admin"]}><Audit /></ProtectedRoute>} />
        <Route path="/profile" element={<ProtectedRoute><Profile /></ProtectedRoute>} />
        <Route path="/network" element={<ProtectedRoute><Network /></ProtectedRoute>} />
        <Route path="/jobs" element={<ProtectedRoute><Jobs /></ProtectedRoute>} />
        <Route path="/community" element={<ProtectedRoute><Community /></ProtectedRoute>} />
        <Route path="/notifications" element={<ProtectedRoute><NotificationsPage /></ProtectedRoute>} />
        <Route path="/saved" element={<ProtectedRoute><SavedServices /></ProtectedRoute>} />
        <Route path="/settings" element={<ProtectedRoute><Settings /></ProtectedRoute>} />
        <Route path="/admin" element={<ProtectedRoute roles={["admin"]}><Admin /></ProtectedRoute>} />
        <Route path="/exports" element={<ProtectedRoute roles={["admin"]}><ExportCenter /></ProtectedRoute>} />
        <Route path="/permissions" element={<ProtectedRoute roles={["admin"]}><Permissions /></ProtectedRoute>} />
        <Route path="*" element={<NotFound />} />
      </Routes>
      </Suspense>
      </ErrorBoundary>
      </main>
      {location.pathname !== "/ai" && (
        <Link className="ai-fab" to={user ? "/ai" : "/login"} aria-label="Open AI Assistant" title="AI Assistant">
          <BrandMark size={34} /><span>AI Assistant</span>
        </Link>
      )}
      {user && (
        <nav className="bottom-nav" aria-label="Quick navigation">
          <NavLink to="/" end><Icon name="home" size={20} />Home</NavLink>
          <NavLink to="/community"><Icon name="feed" size={20} />Feed</NavLink>
          <NavLink to="/ai"><Icon name="spark" size={20} />AI</NavLink>
          <NavLink to="/chat"><Icon name="chat" size={20} />Chat</NavLink>
          <NavLink to="/profile"><Icon name="users" size={20} />Profile</NavLink>
        </nav>
      )}
      {location.pathname !== "/community" && (<footer className="footer">
        <div className="container footer-grid">
          <div>
            <p className="footer-brand">Next Step <span>Tech</span></p>
            <p><a href="mailto:support@nextstep.tech">support@nextstep.tech</a><br />
              Mon–Sat, 9 AM – 6 PM (PKT)</p>
          </div>
          <nav aria-label="Services">
            <h3>Services</h3>
            <Link to="/services">Service catalog</Link>
            <Link to="/knowledge">Knowledge base</Link>
            <Link to="/appointments">Book appointment</Link>
            <Link to="/payments">Payments</Link>
          </nav>
          <nav aria-label="Support">
            <h3>Support</h3>
            <Link to="/tickets">Support tickets</Link>
            <Link to="/chat">Live chat</Link>
            <Link to="/ai">AI Assistant</Link>
            <Link to="/help">Help Center</Link>
            <Link to="/faq">FAQ</Link>
          </nav>
          <nav aria-label="Company">
            <h3>Company</h3>
            <Link to="/about">About</Link>
            <Link to="/contact">Contact</Link>
            <Link to="/privacy">Privacy policy</Link>
            <Link to="/terms">Terms of service</Link>
          </nav>
        </div>
        <div className="footer-bottom">
          © {new Date().getFullYear()} Next Step Tech. Prices in PKR.
        </div>
      </footer>)}
    </>
  );
}
