import { Link, NavLink, Route, Routes, useLocation } from "react-router-dom";
import { useAuth } from "./AuthContext";
import { BrandMark, Icon } from "./components/Icons";
import Navbar from "./components/Navbar";
import { ToastHost } from "./components/Toast";
import ProtectedRoute from "./components/ProtectedRoute";
import Admin from "./pages/Admin";
import AiAssistant from "./pages/AiAssistant";
import Analytics from "./pages/Analytics";
import Audit from "./pages/Audit";
import Kanban from "./pages/Kanban";
import Marketplace from "./pages/Marketplace";
import Appointments from "./pages/Appointments";
import Chat from "./pages/Chat";
import Contact from "./pages/Contact";
import Dashboard from "./pages/Dashboard";
import Home from "./pages/Home";
import Knowledge from "./pages/Knowledge";
import Login from "./pages/Login";
import Payments from "./pages/Payments";
import Profile from "./pages/Profile";
import Register from "./pages/Register";
import ServiceDetail from "./pages/ServiceDetail";
import Services from "./pages/Services";
import TicketDetail from "./pages/TicketDetail";
import ErrorBoundary from "./components/ErrorBoundary";
import NotFound from "./pages/NotFound";
import ForgotPassword from "./pages/ForgotPassword";
import ResetPassword from "./pages/ResetPassword";
import Invoice from "./pages/Invoice";
import Tickets from "./pages/Tickets";
import { About, Faq, Privacy, Terms } from "./pages/InfoPages";
import { HelpCenter, SystemStatus, NotificationsPage, SavedServices, Settings, ExportCenter, Permissions } from "./pages/ExtraPages";

export default function App() {
  const { user } = useAuth();
  const location = useLocation();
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
      <main id="main">
      <ErrorBoundary>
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
        <Route path="/notifications" element={<ProtectedRoute><NotificationsPage /></ProtectedRoute>} />
        <Route path="/saved" element={<ProtectedRoute><SavedServices /></ProtectedRoute>} />
        <Route path="/settings" element={<ProtectedRoute><Settings /></ProtectedRoute>} />
        <Route path="/admin" element={<ProtectedRoute roles={["admin"]}><Admin /></ProtectedRoute>} />
        <Route path="/exports" element={<ProtectedRoute roles={["admin"]}><ExportCenter /></ProtectedRoute>} />
        <Route path="/permissions" element={<ProtectedRoute roles={["admin"]}><Permissions /></ProtectedRoute>} />
        <Route path="*" element={<NotFound />} />
      </Routes>
      </ErrorBoundary>
      </main>
      {location.pathname !== "/ai" && (
        <Link className="ai-fab" to={user ? "/ai" : "/login"} aria-label="Open AI Assistant" title="AI Assistant">
          <BrandMark size={34} /><span>AI Assistant</span>
        </Link>
      )}
      {user && (
        <nav className="bottom-nav" aria-label="Quick navigation">
          <NavLink to="/dashboard"><Icon name="grid" size={20} />Home</NavLink>
          <NavLink to="/tickets"><Icon name="ticket" size={20} />Tickets</NavLink>
          <NavLink to="/ai"><Icon name="spark" size={20} />AI</NavLink>
          <NavLink to="/chat"><Icon name="chat" size={20} />Chat</NavLink>
          <NavLink to="/profile"><Icon name="users" size={20} />Profile</NavLink>
        </nav>
      )}
      <footer className="footer">
        <div className="container footer-grid">
          <div>
            <p className="footer-brand">Next Step <span>Tech</span></p>
            <p>IT services and support in one place.<br />
              Support: <a href="mailto:support@nextstep.tech">support@nextstep.tech</a><br />
              Mon–Sat, 9:00 AM – 6:00 PM (PKT)</p>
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
            <Link to="/status">System Status</Link>
            <Link to="/faq">FAQ</Link>
          </nav>
          <nav aria-label="Company">
            <h3>Company</h3>
            <Link to="/about">About</Link>
            <Link to="/contact">Contact</Link>
            <Link to="/privacy">Privacy policy</Link>
            <Link to="/terms">Terms of service</Link>
            <Link to="/saved">Saved services</Link>
            <Link to="/settings">Settings</Link>
          </nav>
        </div>
        <div className="footer-bottom">
          © {new Date().getFullYear()} Next Step Tech — IT Service Management Platform.
          Prices in PKR.
        </div>
      </footer>
    </>
  );
}
