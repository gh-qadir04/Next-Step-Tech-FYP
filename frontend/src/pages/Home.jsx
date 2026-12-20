import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../api";
import { pkr } from "../format";
import { FaqList } from "./InfoPages";
import { Icon, CategoryIcon } from "../components/Icons";
import PersonAvatar, { TimeLabel } from "../components/PersonAvatar";
import { useAuth } from "../AuthContext";

const STEPS = [
  { n: "1", title: "Choose a service", text: "Pick the service you need." },
  { n: "2", title: "Submit and track", text: "Send a ticket and track its SLA." },
  { n: "3", title: "Get support", text: "Chat, book a consultation, or ask AI." },
];
const renderText = (t) => (t || "").split(/(#\w+)/g).map((w, i) =>
  w.startsWith("#") ? <span className="hashtag" key={i}>{w}</span> : w);
const Skeleton = ({ label }) => (
  <div className="card skeleton-card" role="status" aria-label={label}>
    <div className="skeleton w40" /><div className="skeleton w80" /><div className="skeleton w60" />
  </div>
);

// v36 front page: compact hero + LinkedIn-style feed & jobs preview.
export default function Home() {
  const { user } = useAuth();
  const [services, setServices] = useState([]);
  const [posts, setPosts] = useState(null);
  const [jobs, setJobs] = useState(null);

  useEffect(() => {
    // Parallel fetch — front page data within seconds, sections render as ready.
    api.get("/services/?page_size=100")
      .then((res) => setServices(res.data.results || res.data)).catch(() => {});
    api.get("/network/home-preview/")
      .then((res) => { setPosts(res.data.posts || []); setJobs(res.data.jobs || []); })
      .catch(() => { setPosts([]); setJobs([]); });
  }, []);

  const rated = services.filter((s) => s.review_count > 0);
  const avgRating = rated.length
    ? (rated.reduce((sum, s) => sum + s.average_rating * s.review_count, 0) /
       rated.reduce((sum, s) => sum + s.review_count, 0)).toFixed(1)
    : null;
  const reviewTotal = services.reduce((sum, s) => sum + (s.review_count || 0), 0);
  const featured = [...services]
    .sort((a, b) => (b.review_count || 0) - (a.review_count || 0)).slice(0, 3);
  const feedLink = user ? "/community" : "/login";
  const jobsLink = user ? "/jobs" : "/login";

  return (
    <>
      <section className="hero hero-compact">
        <div className="container hero-center">
          <div>
            <span className="hero-badge">IT Services · Community · Jobs</span>
            <h1>IT services, support and <span className="accent">professional network,</span> in one place.</h1>
            <p className="lead">Connect with technicians, read community posts, apply for internships and jobs, and get IT support fast.</p>
            <div className="hero-actions">
              <Link className="btn" to={feedLink}>View community feed <Icon name="arrow" size={17} /></Link>
              <Link className="btn secondary" to="/services">Browse services</Link>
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

        <div className="home-feed-grid">
          <section className="section home-feed" aria-labelledby="home-feed-title">
            <p className="eyebrow">Community</p>
            <h2 className="section-title" id="home-feed-title">Latest from the feed</h2>
            {posts === null ? <><Skeleton label="Loading community posts" /><Skeleton label="Loading community posts" /></>
            : posts.length === 0 ? <div className="card"><p className="muted">No posts yet. Be the first to share an IT tip.</p></div>
            : posts.slice(0, 4).map((post) => (
              <article className="card home-post" key={post.id}>
                <header className="home-post-head">
                  <PersonAvatar name={post.author_name} src={post.author_avatar} size={46} />
                  <div>
                    <strong>{post.author_name}</strong>
                    <p className="muted">{post.author_headline || post.author_role} · <TimeLabel iso={post.created_at} /></p>
                  </div>
                </header>
                <p className="home-post-text">{renderText(post.text)}</p>
                {post.media_type === "image" && post.media_url &&
                  <img className="home-post-media" src={post.media_url} alt="Post photo" loading="lazy" decoding="async" />}
                {post.media_type === "video" && post.media_url &&
                  <video className="home-post-media" src={post.media_url} controls preload="metadata" aria-label="Post video" />}
                {post.media_type === "youtube" && post.media_url &&
                  <div className="home-post-video"><iframe src={post.media_url} title="Post video" loading="lazy" allowFullScreen /></div>}
                <p className="home-post-stats" aria-label="Post activity">
                  <span><Icon name="thumbsup" size={16} /> {post.likes_count} Likes</span>
                  <span><Icon name="comment" size={16} /> {post.comments_count} Comments</span>
                  <span><Icon name="share" size={16} /> {post.shares_count} Share</span>
                </p>
              </article>
            ))}
            <p><Link className="btn small" to={feedLink}>{user ? "Open full feed →" : "Sign in to like, comment & connect →"}</Link></p>
          </section>

          <aside className="section home-jobs" aria-labelledby="home-jobs-title">
            <p className="eyebrow">Careers</p>
            <h2 className="section-title" id="home-jobs-title">Internships &amp; jobs</h2>
            {jobs === null ? <Skeleton label="Loading jobs" />
            : jobs.length === 0 ? <div className="card"><p className="muted">No open jobs right now.</p></div>
            : jobs.slice(0, 5).map((job) => (
              <article className="card home-job" key={job.id}>
                <span className="job-type-pill">{job.job_type}</span>
                <h3>{job.title}</h3>
                <p className="muted">{job.company} · {job.location} · <TimeLabel iso={job.created_at} /></p>
                <p className="home-job-skills">{(job.skills || "").split(",").map((s) => s.trim()).filter(Boolean)
                  .map((s) => <span className="skill-chip" key={s}>{s}</span>)}</p>
              </article>
            ))}
            <p><Link className="btn small" to={jobsLink}>{user ? "View all jobs & apply →" : "Sign in to apply →"}</Link></p>
          </aside>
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
                <h3>{s.title}</h3><p className="muted">{s.text}</p>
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
          <div><h2>Need IT help today?</h2><p>Mon–Sat, 9 AM – 6 PM (PKT).</p></div>
          <div className="cta-actions">
            <Link className="btn" to="/register">Create account</Link>
            <Link className="btn secondary" to="/contact">Contact us</Link>
          </div>
        </section>
      </div>
    </>
  );
}
