import { useState } from "react";
import { Link } from "react-router-dom";
import api, { apiError } from "../api";
import PageHeader from "../components/PageHeader";

export default function Contact() {
  const [form, setForm] = useState({ name: "", email: "", subject: "", message: "" });
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault(); setError(""); setMsg(""); setBusy(true);
    try {
      await api.post("/contact/", form);
      setMsg("Message sent. We reply within one business day.");
      setForm({ name: "", email: "", subject: "", message: "" });
    } catch (err) {
      setError(apiError(err, "Could not send the message. Please try again."));
    } finally { setBusy(false); }
  };

  return (
    <div className="container">
      <PageHeader title="Contact us"
        subtitle="Questions about a service, payment or ticket."
        crumbs={[{ label: "Home", to: "/" }, { label: "Contact" }]} />
      <div className="contact-grid">
        <div className="card">
          {msg && <div className="success">{msg}</div>}
          {error && <div className="error" role="alert">{error}</div>}
          <form onSubmit={submit}>
            <div className="field"><label htmlFor="c-name">Name *</label>
              <input id="c-name" autoComplete="name" value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })} required /></div>
            <div className="field"><label htmlFor="c-email">Email *</label>
              <input id="c-email" type="email" autoComplete="email" value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })} required /></div>
            <div className="field"><label htmlFor="c-subject">Subject *</label>
              <input id="c-subject" value={form.subject}
                onChange={(e) => setForm({ ...form, subject: e.target.value })} required /></div>
            <div className="field"><label htmlFor="c-message">Message *</label>
              <textarea id="c-message" value={form.message}
                onChange={(e) => setForm({ ...form, message: e.target.value })} required /></div>
            <button className="btn" type="submit" disabled={busy}>
              {busy ? "Sending…" : "Send message"}</button>
          </form>
        </div>
        <aside className="card contact-info">
          <h3>Support details</h3>
          <p><strong>Email</strong><br />
            <a href="mailto:support@nextstep.tech">support@nextstep.tech</a></p>
          <p><strong>Support hours</strong><br />
            Monday to Saturday<br />9:00 AM – 6:00 PM (PKT)</p>
          <p><strong>Response time</strong><br />Within one business day.</p>
          <p><strong>Faster help</strong><br />
            <Link to="/ai">Ask the AI Assistant</Link> or{" "}
            <Link to="/tickets">open a support ticket</Link>.</p>
        </aside>
      </div>
    </div>
  );
}
