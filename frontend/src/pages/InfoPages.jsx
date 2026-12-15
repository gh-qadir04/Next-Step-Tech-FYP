import { Link } from "react-router-dom";
import PageHeader from "../components/PageHeader";

const SUPPORT_EMAIL = "support@nextstep.tech";
const SUPPORT_HOURS = "Monday to Saturday, 9:00 AM – 6:00 PM (PKT)";

export const FAQS = [
  {
    q: "How much do services cost?",
    a: "Every service is currently priced at Rs 1 (PKR). The exact price is always shown on the service page and at checkout before you pay.",
  },
  {
    q: "How can I pay?",
    a: "Payment is by manual NayaPay transfer. Send the amount to the account shown at checkout, submit your transaction ID, and an admin verifies it before marking the payment completed.",
  },
  {
    q: "How fast will my ticket be handled?",
    a: "Each ticket gets an SLA target by priority: critical 4 hours, high 8 hours, medium 24 hours, low 72 hours. The countdown is shown on your ticket.",
  },
  {
    q: "What are support hours?",
    a: `Live chat and ticket support run ${SUPPORT_HOURS}. You can submit a ticket or contact message at any time.`,
  },
  {
    q: "How does the AI Assistant work?",
    a: "It answers from our knowledge base first, with sources. General questions get a clearly labelled general answer. If the local AI model is offline, it falls back to knowledge-base articles instead of inventing an answer.",
  },
  {
    q: "Can I book an IT consulting appointment?",
    a: "Yes. Choose a consultant, date and time slot under Appointments. Booked slots cannot be double-booked, and you can cancel or reschedule.",
  },
];

export function FaqList() {
  return (
    <div className="faq-list">
      {FAQS.map((f) => (
        <details className="faq-item" key={f.q}>
          <summary>{f.q}</summary>
          <p>{f.a}</p>
        </details>
      ))}
    </div>
  );
}

export function About() {
  return (
    <div className="container">
      <PageHeader title="About Next Step Tech"
        subtitle="IT services and support in one place."
        crumbs={[{ label: "Home", to: "/" }, { label: "About" }]} />
      <div className="grid">
        <div className="card">
          <h3>What we do</h3>
          <p>We provide IT services for individuals and small businesses: support
            tickets, consulting appointments, a knowledge base, live chat with
            technicians, and an AI assistant for instant answers.</p>
        </div>
        <div className="card">
          <h3>How support works</h3>
          <p>Submit a service request or ticket, track its status and SLA
            countdown, chat with a technician, and rate the service when the
            work is done.</p>
        </div>
        <div className="card">
          <h3>Contact</h3>
          <p>Email: <a href={`mailto:${SUPPORT_EMAIL}`}>{SUPPORT_EMAIL}</a><br />
            Support hours: {SUPPORT_HOURS}<br />
            Typical first response: within one business day.</p>
          <Link className="btn small" to="/contact">Contact us</Link>
        </div>
      </div>
      <div className="stats-row">
        <div className="stat"><div className="num">4–72h</div><div className="lbl">Ticket SLA by priority</div></div>
        <div className="stat"><div className="num">Rs 1</div><div className="lbl">Current service price (PKR)</div></div>
        <div className="stat"><div className="num">24/7</div><div className="lbl">Ticket &amp; AI assistant access</div></div>
        <div className="stat"><div className="num">6 days</div><div className="lbl">Live support each week</div></div>
      </div>
    </div>
  );
}

export function Faq() {
  return (
    <div className="container form-wide">
      <PageHeader title="Frequently asked questions"
        subtitle="Pricing, payments, support and the AI assistant."
        crumbs={[{ label: "Home", to: "/" }, { label: "FAQ" }]} />
      <FaqList />
      <p className="muted">Still need help? <Link to="/contact">Contact us</Link> or
        open a <Link to="/tickets">support ticket</Link>.</p>
    </div>
  );
}

export function Privacy() {
  return (
    <div className="container form-wide">
      <PageHeader title="Privacy policy"
        subtitle="What we store and why."
        crumbs={[{ label: "Home", to: "/" }, { label: "Privacy" }]} />
      <div className="card legal">
        <h3>Data we store</h3>
        <p>Account details (name, email, phone and profile information you add),
          tickets, appointments, payments, chat messages, reviews and AI chat
          history, so the platform can provide support and show your records.</p>
        <h3>Payments</h3>
        <p>Manual NayaPay payment stores the transaction ID and any proof
          image you upload, used only to verify your payment. No card
          details are collected.</p>
        <h3>AI assistant</h3>
        <p>The AI assistant runs on a local model. Your questions and answers
          are saved in your account history; you can clear the history at any time.</p>
        <h3>Your choices</h3>
        <p>You can edit your profile, turn email notifications off, and clear
          AI history from your account. Questions:{" "}
          <a href={`mailto:${SUPPORT_EMAIL}`}>{SUPPORT_EMAIL}</a>.</p>
      </div>
    </div>
  );
}

export function Terms() {
  return (
    <div className="container form-wide">
      <PageHeader title="Terms of service"
        subtitle="The short version."
        crumbs={[{ label: "Home", to: "/" }, { label: "Terms" }]} />
      <div className="card legal">
        <h3>Services and pricing</h3>
        <p>Services are listed in Pakistani rupees (PKR). Current price is
          Rs 1 per service. The price shown at checkout is
          the amount payable.</p>
        <h3>Payments</h3>
        <p>Payment is by manual NayaPay transfer. Transfers are verified by
          an admin against the transaction ID you submit before the payment
          is marked completed.</p>
        <h3>Support</h3>
        <p>Ticket SLA targets depend on priority (critical 4h, high 8h,
          medium 24h, low 72h). Live support hours: {SUPPORT_HOURS}.</p>
        <h3>Acceptable use</h3>
        <p>Use the platform for genuine IT support. Abusive content in chat,
          tickets or reviews may be removed and the account deactivated.</p>
      </div>
    </div>
  );
}
