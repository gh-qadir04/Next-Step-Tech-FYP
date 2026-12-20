import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import PageHeader from "../components/PageHeader";
import PersonAvatar from "../components/PersonAvatar";
import api, { apiError } from "../api";
import { toast } from "../components/Toast";

// LinkedIn-style network (v32): people, connect, message, profile detail,
// endorsements, recommendations, invitations.
export default function Network() {
  const navigate = useNavigate();
  const [people, setPeople] = useState([]);
  const [conns, setConns] = useState([]);
  const [me, setMe] = useState({ headline: "", skills: "", experience: "", portfolio_url: "", location: "" });
  const [q, setQ] = useState("");
  const [detail, setDetail] = useState(null);
  const [rec, setRec] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = (query = q) => Promise.all([
    api.get("/network/people/", { params: query ? { q: query } : {} }).then((r) => setPeople(r.data)),
    api.get("/network/connections/").then((r) => setConns(r.data)),
  ]).then(() => setError(""))
    .catch((e) => setError(apiError(e, "Could not load network.")))
    .finally(() => setLoading(false));

  useEffect(() => {
    load("");
    api.get("/network/me/profile/").then((r) => setMe(r.data)).catch(() => {});
  }, []);

  const act = async (fn, msg) => {
    try { await fn(); if (msg) toast(msg); await load(); }
    catch (e) { toast(apiError(e, "Failed."), "error"); }
  };

  const message = async (userId) => {
    try {
      const r = await api.post("/chat/rooms/direct/", { user_id: userId });
      navigate(`/chat?room=${r.data.id}`);
    } catch (e) { toast(apiError(e, "Could not open chat."), "error"); }
  };

  const view = (id) => api.get(`/network/people/${id}/`)
    .then((r) => setDetail(r.data))
    .catch(() => toast("Could not load profile.", "error"));

  const invitations = conns.filter((c) => c.status === "pending" && c.direction === "received");
  const myConns = conns.filter((c) => c.status === "accepted");

  const connectButton = (p) => {
    if (p.status === "connected") return <span className="badge">✓ Connected</span>;
    if (p.status === "pending_sent") return <span className="badge">Pending</span>;
    if (p.status === "pending_received")
      return <button className="btn small" onClick={() =>
        act(() => api.post(`/network/connections/${p.connection_id}/accept/`), "Connection accepted.")}>Accept</button>;
    return <button className="btn small" onClick={() =>
      act(() => api.post(`/network/connect/${p.id}/`), "Connection request sent.")}>＋ Connect</button>;
  };

  const personCard = (p, extra) => (
    <div className="card person-card" key={p.id}>
      <span className="presence-wrap"><PersonAvatar name={p.name} src={p.avatar_url} size={72} />{p.is_online && <span className="presence-dot" title="Online now" aria-label="Online now" />}</span>
      <h3>{p.name}</h3>
      <p className="muted">{p.headline || p.role}{p.location ? ` · ${p.location}` : ""}</p>
      <p>{(p.skills || []).map((s) => <span className="chip" key={s}>{s}</span>)}</p>
      <p className="muted">{p.endorsements} endorsements · {p.recommendations} recommendations{p.followers_count != null ? ` · ${p.followers_count} followers` : ""}</p>
      <div className="person-actions">
        {connectButton(p)}
        <button className="btn small secondary" aria-pressed={!!p.following}
          onClick={() => act(() => api.post(`/network/follow/${p.id}/`), p.following ? "Unfollowed." : "Following — their posts now show in Following feed.")}>
          {p.following ? "Following" : "Follow"}</button>
        <button className="btn small secondary" onClick={() => message(p.id)}>Message</button>
        <button className="btn small secondary" onClick={() => view(p.id)}>View profile</button>
        {extra}
      </div>
    </div>
  );

  return (
    <div className="container">
      <PageHeader title="Network" subtitle="Connect, message and endorse IT professionals." />
      {error && <div className="error" role="alert">{error} <button className="btn small secondary" onClick={() => load()}>Retry</button></div>}
      {loading && <p className="muted">Loading network…</p>}

      {invitations.length > 0 && <>
        <h2>Invitations ({invitations.length})</h2>
        <div className="grid">{invitations.map((c) => personCard(
          { ...c.person, status: "pending_received", connection_id: c.id },
          <button className="btn small secondary" key="rej" onClick={() =>
            act(() => api.post(`/network/connections/${c.id}/reject/`), "Invitation declined.")}>Decline</button>))}
        </div></>}

      <h2>My connections ({myConns.length})</h2>
      {myConns.length === 0 ? <p className="muted">No connections yet. Connect with people below.</p>
        : <div className="grid">{myConns.map((c) => personCard(
          { ...c.person, status: "connected" },
          <button className="btn small secondary" key="rem" onClick={() => {
            if (window.confirm(`Remove ${c.person.name} from connections?`))
              act(() => api.post(`/network/connections/${c.id}/remove/`), "Connection removed.");
          }}>Remove</button>))}</div>}

      <h2>People you may know</h2>
      <form className="toolbar" onSubmit={(e) => { e.preventDefault(); load(); }}>
        <input placeholder="Search name, headline, skill…" value={q}
          onChange={(e) => setQ(e.target.value)} aria-label="Search people" />
        <button className="btn small" type="submit">Search</button>
      </form>
      {!loading && people.length === 0 && <p className="muted">No people found.</p>}
      <div className="grid">{people.map((p) => personCard(p))}</div>

      <div className="card">
        <h2>My professional profile</h2>
        <div className="field"><label>Headline</label>
          <input value={me.headline || ""} onChange={(e) => setMe({ ...me, headline: e.target.value })}
            placeholder="IT Support Technician" /></div>
        <div className="field"><label>Skills (comma separated)</label>
          <input value={me.skills || ""} onChange={(e) => setMe({ ...me, skills: e.target.value })}
            placeholder="Python, Django, Networking" /></div>
        <div className="field"><label>Location</label>
          <input value={me.location || ""} onChange={(e) => setMe({ ...me, location: e.target.value })} /></div>
        <div className="field"><label>Portfolio link</label>
          <input value={me.portfolio_url || ""} onChange={(e) => setMe({ ...me, portfolio_url: e.target.value })}
            placeholder="https://" /></div>
        <div className="field"><label>Experience</label>
          <textarea value={me.experience || ""} onChange={(e) => setMe({ ...me, experience: e.target.value })} /></div>
        <button className="btn" onClick={() =>
          act(() => api.put("/network/me/profile/", me), "Professional profile saved.")}>Save profile</button>
      </div>

      {detail && (
        <div className="modal-backdrop" onClick={() => setDetail(null)}>
          <div className="card profile-modal" role="dialog" aria-label={`${detail.name} profile`}
            onClick={(e) => e.stopPropagation()}>
            <button className="btn small secondary modal-close" onClick={() => setDetail(null)}>Close ✕</button>
            <PersonAvatar name={detail.name} src={detail.avatar_url} size={88} />
            <h2>{detail.name}</h2>
            <p className="muted">{detail.headline || detail.role}{detail.location ? ` · ${detail.location}` : ""}</p>
            {detail.experience && <p>{detail.experience}</p>}
            {detail.portfolio_url &&
              <p><a href={detail.portfolio_url} target="_blank" rel="noreferrer">Portfolio</a></p>}
            <div className="person-actions">
              {connectButton(detail)}
              <button className="btn small secondary" onClick={() => message(detail.id)}>Message</button>
            </div>

            <h3>Skills — tap to endorse</h3>
            {(detail.skills || []).length === 0 && <p className="muted">No skills listed.</p>}
            <p>{(detail.skills || []).map((s) => (
              <button key={s} className="chip chip-btn" title={`Endorse ${s}`}
                onClick={() => act(async () => {
                  await api.post(`/network/endorse/${detail.id}/`, { skill: s }); await view(detail.id);
                }, `Endorsed ${s}.`)}>＋ {s}</button>))}</p>

            <h3>Endorsements ({detail.endorsement_list.length})</h3>
            {detail.endorsement_list.length === 0 && <p className="muted">No endorsements yet.</p>}
            {detail.endorsement_list.map((e, i) => <p key={i}><span className="chip">{e.skill}</span> by {e.endorser_name}</p>)}

            <h3>Recommendations ({detail.recommendation_list.length})</h3>
            {detail.recommendation_list.length === 0 && <p className="muted">No recommendations yet.</p>}
            {detail.recommendation_list.map((r) => (
              <blockquote key={r.id} className="rec-quote">“{r.text}”<footer>— {r.author_name}</footer></blockquote>))}
            <div className="field"><label>Write a recommendation</label>
              <textarea value={rec} onChange={(e) => setRec(e.target.value)}
                placeholder="How was working with this person?" /></div>
            <button className="btn" disabled={!rec.trim()} onClick={() => act(async () => {
              await api.post(`/network/recommend/${detail.id}/`, { text: rec.trim() });
              setRec(""); await view(detail.id);
            }, "Recommendation added.")}>Add recommendation</button>
          </div>
        </div>
      )}
    </div>
  );
}
