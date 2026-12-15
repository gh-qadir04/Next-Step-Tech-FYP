import { useEffect, useState } from "react";
import { pkr } from "../format";
import { Link, useNavigate, useParams } from "react-router-dom";
import api, { apiError } from "../api";
import { toast } from "../components/Toast";
import { useAuth } from "../AuthContext";
import PageHeader from "../components/PageHeader";

const INCLUDED = {
  Network: ["Network assessment and setup", "Wi-Fi coverage and speed checks", "Router and switch configuration", "Handover notes and support ticket"],
  Security: ["Security review of current setup", "Risk findings in plain language", "Fix plan with priorities", "Follow-up verification"],
  Cloud: ["Cloud readiness assessment", "Migration or setup plan", "Account and access configuration", "Handover and basic training"],
  Support: ["Issue diagnosis", "Fix applied by a technician", "Status updates on your ticket", "Satisfaction rating after completion"],
  Consulting: ["One-to-one consultant session", "Written recommendations", "Next-step action list", "Follow-up questions by ticket"],
  Hardware: ["Hardware diagnosis", "Repair or replacement advice", "Testing after repair", "Service report"],
};
const includedFor = (category) =>
  INCLUDED[Object.keys(INCLUDED).find((k) =>
    (category || "").toLowerCase().includes(k.toLowerCase()))] ||
  ["Service assessment", "Work carried out by a technician",
   "Progress updates on your ticket", "Completion confirmation"];

export default function ServiceDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [service, setService] = useState(null);
  const [reviews, setReviews] = useState([]);
  const [description, setDescription] = useState("");
  const [priority, setPriority] = useState("medium");
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");
  const [rating, setRating] = useState(5);
  const [comment, setComment] = useState("");
  const [reviewMsg, setReviewMsg] = useState("");
  const [reviewError, setReviewError] = useState("");

  const loadReviews = () => api.get(`/reviews/?service=${id}&page_size=100`)
    .then((res) => setReviews(res.data.results || res.data)).catch(() => {});
  useEffect(() => {
    api.get(`/services/${id}/`).then((res) => setService(res.data)).catch(() => {});
    loadReviews();
  }, [id]);
  const myReview = user ? reviews.find((r) => r.user === user.id) : null;
  useEffect(() => {
    if (myReview) { setRating(myReview.rating); setComment(myReview.comment || ""); }
  }, [myReview?.id]);
  const average = reviews.length
    ? (reviews.reduce((sum, r) => sum + r.rating, 0) / reviews.length).toFixed(1) : null;

  const submitReview = async (e) => {
    e.preventDefault(); setReviewError(""); setReviewMsg("");
    if (!user) { navigate("/login"); return; }
    try {
      await api.post("/reviews/", { service: id, rating, comment });
      setReviewMsg(myReview ? "Review updated." : "Thanks for your review.");
      toast("Review saved.");
      loadReviews();
    } catch (err) { setReviewError(apiError(err, "Could not save your review.")); }
  };
  const deleteReview = async () => {
    if (!myReview) return;
    try { await api.delete(`/reviews/${myReview.id}/`); setComment(""); setRating(5);
      setReviewMsg("Review deleted."); loadReviews(); }
    catch (err) { setReviewError(apiError(err, "Could not delete your review.")); }
  };

  const requestService = async (e) => {
    e.preventDefault();
    setError(""); setMsg("");
    if (!user) { navigate("/login"); return; }
    try {
      await api.post("/service-requests/", { service: id, description, priority });
      setMsg("Service request submitted! Track it from your Dashboard.");
      setDescription("");
    } catch (err) {
      setError(err.response?.data?.detail || "Could not submit the request.");
    }
  };

  if (!service) return <div className="container"><p>Loading…</p></div>;
  return (
    <div className="container">
      <PageHeader title={service.title}
        subtitle={`${service.category} · ${pkr(service.price)}`}
        crumbs={[{ label: "Home", to: "/" }, { label: "Services", to: "/services" },
                 { label: service.title }]} />
      <div className="card">
        <p>{service.description}</p>
        <h3>What&apos;s included</h3>
        <ul className="included-list">
          {includedFor(service.category).map((item) => <li key={item}>{item}</li>)}
        </ul>
        <p className="muted">Payment by NayaPay transfer ({pkr(service.price)}),
          verified by admin. See <Link to="/faq">payment FAQ</Link>.</p>
      </div>

      <div className="card">
        <h3>Request this service</h3>
        {msg && <div className="success">{msg}</div>}
        {error && <div className="error">{error}</div>}
        <form onSubmit={requestService}>
          <div className="field">
            <label>What do you need?</label>
            <textarea value={description} onChange={(e) => setDescription(e.target.value)} required
              placeholder="Describe what you need, e.g. set up Wi-Fi for our new office." />
          </div>
          <div className="field">
            <label>Priority</label>
            <select value={priority} onChange={(e) => setPriority(e.target.value)}>
              <option value="low">Low</option><option value="medium">Medium</option>
              <option value="high">High</option><option value="critical">Critical</option>
            </select>
          </div>
          <button className="btn" type="submit">Submit Service Request</button>
          {" "}
          <Link className="btn secondary" to={`/payments?service=${service.id}`}>Pay {pkr(service.price)}</Link>
          {user && <> <button type="button" className="btn secondary" aria-pressed={!!service.is_saved}
            onClick={async () => { try { const r = await api.post(`/services/${service.id}/save/`);
              setService({ ...service, is_saved: r.data.is_saved });
              toast(r.data.is_saved ? "Service saved." : "Removed from saved.");
            } catch { toast("Could not save service.", "error"); } }}>
            {service.is_saved ? "Saved ✓" : "Save service"}</button></>}
        </form>
      </div>

      <h3>Reviews{average && <> — {average} ★ ({reviews.length})</>}</h3>
      <div className="card">
        <h3>{myReview ? "Your review" : "Write a review"}</h3>
        {reviewMsg && <div className="success">{reviewMsg}</div>}
        {reviewError && <div className="error">{reviewError}</div>}
        {user ? (
          <form onSubmit={submitReview}>
            <div className="field">
              <label>Your rating</label>
              <div role="radiogroup" aria-label="Your rating">
                {[1, 2, 3, 4, 5].map((n) => (
                  <button key={n} type="button" className="btn secondary small"
                    aria-pressed={rating === n} onClick={() => setRating(n)}>
                    {n <= rating ? "★" : "☆"} {n}
                  </button>
                ))}
              </div>
            </div>
            <div className="field">
              <label>Comment</label>
              <textarea value={comment} onChange={(e) => setComment(e.target.value)}
                maxLength={1000} placeholder="How was this service?" />
            </div>
            <button className="btn" type="submit">{myReview ? "Update review" : "Submit review"}</button>
            {myReview && <> <button className="btn secondary" type="button" onClick={deleteReview}>Delete</button></>}
          </form>
        ) : <p className="muted"><Link to="/login">Log in</Link> to review this service.</p>}
      </div>
      {reviews.length === 0 ? <p className="muted">No reviews yet.</p> : reviews.map((r) => (
        <div className="card" key={r.id}>
          <strong>{r.user_name}</strong> — {"★".repeat(r.rating)}{"☆".repeat(5 - r.rating)}
          <span className="muted"> · {new Date(r.created_at).toLocaleDateString()}</span>
          {r.comment && <p>{r.comment}</p>}
        </div>
      ))}
    </div>
  );
}
