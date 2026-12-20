import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../api";
import { pkr } from "../format";
import { FaqList } from "./InfoPages";
import { Icon, CategoryIcon } from "../components/Icons";

const STEPS = [
  { n: "1", title: "Choose a service", text: "Pick the service you need." },
  { n: "2", title: "Submit and track", text: "Send a ticket and track its SLA." },
  { n: "3", title: "Get support", text: "Chat, book a consultation, or ask AI." },
];

export default function Home() {
  const [services, setServices] = useState([]);

  useEffect(() => {
    api.get("/services/?page_size=100")
      .then((res) => setServices(res.data.results || res.data))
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
            <p className="lead">Services, tickets, live technician chat and AI answers — in one workspace.</p>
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
          <div className="stat"><div className="num">{services.length || "—"}</div><div className="lbl">Services</div></div>
          <div className="stat"><div className="num">{avgRating ? `${avgRating} ★` : "—"}</div><div className="lbl">Average rating</div></div>
          <div className="stat"><div className="num">{reviewTotal || "—"}</div><div className="lbl">Customer reviews</div></div>
          <div className="stat"><div className="num">Rs 1</div><div className="lbl">Per service</div></div>
        </div>



        <section className="section">
          <p className="eyebrow">Catalog</p>
          <h2 className="section-title">Popular services</h2>
          <div className="grid">
            {featured.map((s) => (
              <div className="card service-card" key={s.id}>
                <span className="icon-tile"><CategoryIcon category={s.category} /></span><p className="card-eyebrow">{s.category}</p>
                <h3>{s.title}</h3>
                <p className="muted">{s.description.slice(0, 100)}…</p>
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
          <h2 className="section-title">Frequently asked questions</h2>
          <FaqList />
          <p><Link to="/faq">All questions →</Link></p>
        </section>

        <section className="cta-band">
          <div>
            <h2>Need IT help today?</h2>
<p>Mon–Sat, 9 AM – 6 PM (PKT).</p>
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
