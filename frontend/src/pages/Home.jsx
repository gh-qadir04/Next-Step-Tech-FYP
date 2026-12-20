import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../api";
import { pkr } from "../format";
import { FaqList } from "./InfoPages";
import { Icon, CategoryIcon } from "../components/Icons";

const STEPS = [
  { n: "1", title: "Choose a service", text: "Browse the catalog and select the service that matches your requirement." },
  { n: "2", title: "Submit and track", text: "Send a request or ticket and follow its status and SLA countdown." },
  { n: "3", title: "Get support", text: "Chat with a technician, book a consultation, or ask the AI assistant." },
];

const WHY = [
  { icon: "clock", title: "SLA-backed tickets", text: "Critical 4h, high 8h, medium 24h, low 72h targets on every ticket." },
  { icon: "chat", title: "Technician support", text: "Live chat with presence, typing and read receipts." },
  { icon: "spark", title: "AI assistant", text: "Instant answers from the knowledge base, with sources shown." },
  { icon: "wallet", title: "Simple payments", text: "Real NayaPay transfer, verified by admin before completion." },
];

export default function Home() {
  const [services, setServices] = useState([]);
  const [reviews, setReviews] = useState([]);

  useEffect(() => {
    api.get("/services/?page_size=100")
      .then((res) => setServices(res.data.results || res.data))
      .catch(() => {});
    api.get("/reviews/?page_size=3")
      .then((res) => setReviews(res.data.results || res.data))
      .catch(() => {});
  }, []);

  const rated = services.filter((s) => s.review_count > 0);
  const avgRating = rated.length
    ? (rated.reduce((sum, s) => sum + s.average_rating * s.review_count, 0) /
       rated.reduce((sum, s) => sum + s.review_count, 0)).toFixed(1)
    : null;
  const reviewTotal = services.reduce((sum, s) => sum + (s.review_count || 0), 0);
  const featured = [...services]
    .sort((a, b) => (b.review_count || 0) - (a.review_count || 0))
    .slice(0, 3);

  return (
    <>
      <section className="hero">
        <div className="container hero-center">
          <div>
            <span className="hero-badge">IT Service Management Platform</span>
            <h1>IT services and support,<br /><span className="accent">in one place.</span></h1>
            <p className="lead">Request IT services, track support tickets against clear SLAs, consult
              technicians live, and get instant AI answers — all from one secure workspace.</p>
            <div className="hero-actions">
              <Link className="btn" to="/services">Browse services <Icon name="arrow" size={17} /></Link>
              <Link className="btn secondary" to="/ai"><Icon name="spark" size={17} /> Ask AI Assistant</Link>
            </div>
            <div className="hero-trust">
              <span><Icon name="shield" size={17} /> SLA-backed support</span>
              <span><Icon name="wallet" size={17} /> NayaPay payments</span>
              <span><Icon name="clock" size={17} /> Mon–Sat, 9 AM – 6 PM</span>
            </div>
          </div>
        </div>
      </section>

      <div className="container">
        <div className="stats-row" aria-label="Platform highlights">
          <div className="stat"><div className="num">{services.length || "—"}</div><div className="lbl">Services available</div></div>
          <div className="stat"><div className="num">{avgRating ? `${avgRating} ★` : "—"}</div><div className="lbl">Average service rating</div></div>
          <div className="stat"><div className="num">{reviewTotal || "—"}</div><div className="lbl">Customer reviews</div></div>
          <div className="stat"><div className="num">Rs 1</div><div className="lbl">Price per service (PKR)</div></div>
        </div>


        <section className="showcase-band">
          <div className="showcase-copy">
            <p className="eyebrow light">One workspace</p>
            <h2>Everything tracked,<br />nothing lost.</h2>
            <p>Tickets, live technician chat, AI answers and payments — one clear
              view of your IT support, from request to resolution.</p>
            <Link className="btn light-pill" to="/register">Get started <Icon name="arrow" size={17} /></Link>
          </div>
          <div className="hero-panel" aria-label="Platform preview">
            <p className="eyebrow">Support overview</p>
            <h3>Everything tracked, nothing lost</h3>
            <div className="panel-row"><span className="panel-label"><span className="icon-tile"><Icon name="ticket" /></span>Support tickets</span><span className="pill in_progress">SLA tracked</span></div>
            <div className="panel-row"><span className="panel-label"><span className="icon-tile"><Icon name="chat" /></span>Live technician chat</span><span className="pill resolved">Online</span></div>
            <div className="panel-row"><span className="panel-label"><span className="icon-tile"><Icon name="spark" /></span>AI Assistant</span><span className="pill resolved">Phi-3 ready</span></div>
            <div className="panel-row"><span className="panel-label"><span className="icon-tile"><Icon name="wallet" /></span>Service payment</span><strong>Rs 1</strong></div>
          </div>
        </section>

        <section className="section">
          <p className="eyebrow">Catalog</p>
          <h2 className="section-title">Popular services</h2>
          <p className="section-sub">Our most requested services, rated by customers. Transparent pricing in Pakistani rupees.</p>
          <div className="grid">
            {featured.map((s) => (
              <div className="card service-card" key={s.id}>
                <span className="icon-tile"><CategoryIcon category={s.category} /></span><p className="card-eyebrow">{s.category}</p>
                <h3>{s.title}</h3>
                <p className="muted">{s.description.slice(0, 140)}…</p>
                <p className="price-row"><strong>{pkr(s.price)}</strong>
                  {s.review_count > 0 &&
                    <span className="muted"> · {s.average_rating} ★ ({s.review_count})</span>}</p>
                <Link className="btn small" to={`/services/${s.id}`}>View details</Link>
              </div>
            ))}
          </div>
          <p><Link to="/services">View all services →</Link></p>
        </section>

        <section className="section">
          <p className="eyebrow">Process</p><h2 className="section-title">How it works</h2>
          <div className="grid">
            {STEPS.map((s) => (
              <div className="card step-card" key={s.n}>
                <span className="step-num" aria-hidden="true">{s.n}</span>
                <h3>{s.title}</h3>
                <p className="muted">{s.text}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="section">
          <p className="eyebrow">Why us</p><h2 className="section-title">Why choose Next Step Tech</h2>
          <div className="grid grid-4 bento">
            {WHY.map((w) => (
              <div className="card feature-card" key={w.title}>
                <span className="icon-tile"><Icon name={w.icon} /></span><h3>{w.title}</h3>
                <p className="muted">{w.text}</p>
              </div>
            ))}
          </div>
        </section>

        {reviews.length > 0 && (
          <section className="section reviews-dark">
            <p className="eyebrow light">Reviews</p><h2 className="section-title">Latest reviews</h2>
            <div className="grid">
              {reviews.map((r) => (
                <figure className="card review-card" key={r.id}>
                  <div className="stars-row" aria-label={`${r.rating} out of 5 stars`}>
                    {"★".repeat(r.rating)}{"☆".repeat(5 - r.rating)}
                  </div>
                  {r.comment && <blockquote>{r.comment}</blockquote>}
                  <figcaption className="muted">
                    {r.user_name} · {r.service_title}
                  </figcaption>
                </figure>
              ))}
            </div>
          </section>
        )}

        <section className="section">
          <h2 className="section-title">Frequently asked questions</h2>
          <FaqList />
          <p><Link to="/faq">All questions →</Link></p>
        </section>

        <section className="cta-band">
          <div>
            <h2>Need IT help today?</h2>
            <p>Open a ticket or ask the AI assistant — support hours Monday to
              Saturday, 9:00 AM – 6:00 PM (PKT).</p>
          </div>
          <div className="cta-actions">
            <Link className="btn" to="/register">Create account</Link>
            <Link className="btn secondary" to="/contact">Contact us</Link>
          </div>
        </section>
      </div>
    </>
  );
}
