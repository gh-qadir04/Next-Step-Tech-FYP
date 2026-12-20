import { useEffect, useState } from "react";
import PageHeader from "../components/PageHeader";
import PersonAvatar, { TimeLabel } from "../components/PersonAvatar";
import api, { apiError } from "../api";
import { useAuth } from "../AuthContext";
import { toast } from "../components/Toast";

// Jobs board (v32): search, apply with cover note, applied state, applicants.
export default function Jobs() {
  const { user } = useAuth();
  const [jobs, setJobs] = useState([]);
  const [apps, setApps] = useState([]);
  const [q, setQ] = useState("");
  const [savedOnly, setSavedOnly] = useState(false);
  const [notes, setNotes] = useState({});
  const [form, setForm] = useState({ title: "", company: "", location: "", job_type: "Full-time", description: "", skills: "" });
  const [applicants, setApplicants] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = (query = q, saved = savedOnly) => Promise.all([
    api.get("/network/jobs/", { params: { ...(query ? { q: query } : {}), ...(saved ? { saved: "true" } : {}) } }).then((r) => setJobs(r.data)),
    api.get("/network/jobs/my-applications/").then((r) => setApps(r.data)),
  ]).then(() => setError(""))
    .catch((e) => setError(apiError(e, "Could not load jobs.")))
    .finally(() => setLoading(false));
  useEffect(() => { load(""); }, []);

  const act = async (fn, msg) => {
    try { await fn(); toast(msg); await load(); }
    catch (e) { toast(apiError(e, "Failed."), "error"); }
  };

  const apply = (j) => act(
    () => api.post(`/network/jobs/${j.id}/apply/`,
      { cover_note: (notes[j.id] || "").trim() || "I am interested in this role." }),
    "Application submitted.");

  const viewApplicants = (j) => api.get(`/network/jobs/${j.id}/applicants/`)
    .then((r) => setApplicants({ job: j, list: r.data }))
    .catch((e) => toast(apiError(e, "Could not load applicants."), "error"));

  return (
    <div className="container">
      <PageHeader title="Jobs & Internships" subtitle="Find IT jobs and internships, apply in one click." />
      {error && <div className="error" role="alert">{error} <button className="btn small secondary" onClick={() => load()}>Retry</button></div>}
      <form className="toolbar" onSubmit={(e) => { e.preventDefault(); load(); }}>
        <input placeholder="Search title, company, skill, location…" value={q}
          onChange={(e) => setQ(e.target.value)} aria-label="Search jobs" />
        <button className="btn small" type="submit">Search</button>
        <button className="btn small secondary" type="button" aria-pressed={savedOnly}
          onClick={() => { const v = !savedOnly; setSavedOnly(v); load(q, v); }}>{savedOnly ? "All jobs" : "Saved jobs"}</button>
      </form>
      {loading && <p className="muted">Loading jobs…</p>}
      {!loading && jobs.length === 0 && <p className="muted">No jobs found.</p>}

      <div className="grid">{jobs.map((j) => (
        <div className="card job-card" key={j.id}>
          <h3>{j.title}</h3>
          <p className="muted">{j.company} · {j.location || "—"} · {j.job_type}</p>
          <p>{j.description}</p>
          <p>{(j.skills || "").split(",").map((s) => s.trim()).filter(Boolean)
            .map((s) => <span className="chip" key={s}>{s}</span>)}</p>
          <p className="muted">Posted by {j.posted_by_name} · <TimeLabel iso={j.created_at} /> · {j.applications_count} applicants</p>
          {j.applied
            ? <span className="badge">✓ Applied</span>
            : <>
                <div className="field"><label>Cover note (optional)</label>
                  <input value={notes[j.id] || ""} placeholder="Why are you a good fit?"
                    onChange={(e) => setNotes({ ...notes, [j.id]: e.target.value })} /></div>
                <button className="btn small" onClick={() => apply(j)}>Easy Apply</button>
              </>}
          <button className="btn small secondary" onClick={() => act(() => api.post(`/network/jobs/${j.id}/save/`), j.saved ? "Removed from saved jobs." : "Job saved.")}>{j.saved ? "★ Saved" : "☆ Save job"}</button>
          {(user?.role === "admin" || j.posted_by === user?.id) &&
            <button className="btn small secondary" onClick={() => viewApplicants(j)}>View applicants</button>}
        </div>))}
      </div>

      {applicants && (
        <div className="card">
          <h2>Applicants — {applicants.job.title}</h2>
          {applicants.list.length === 0 && <p className="muted">No applicants yet.</p>}
          {applicants.list.map((a) => (
            <div className="comment-row" key={a.id}>
              <PersonAvatar name={a.applicant.name} src={a.applicant.avatar_url} size={44} />
              <div>
                <strong>{a.applicant.name}</strong>
                <span className="muted"> — {a.applicant.headline || a.applicant.role} · {a.status} · <TimeLabel iso={a.created_at} /></span>
                <p>{(a.applicant.skills || []).map((s) => <span className="chip" key={s}>{s}</span>)}</p>
                <p className="muted">{a.cover_note}</p>
              </div>
            </div>))}
          <button className="btn small secondary" onClick={() => setApplicants(null)}>Close</button>
        </div>
      )}

      <h2>My applications ({apps.length})</h2>
      {apps.length === 0 ? <p className="muted">No applications yet.</p>
        : apps.map((a) => (
          <div className="card" key={a.id}>
            <strong>{a.job_title}</strong> — {a.company} · <span className="badge">{a.status}</span>
            <span className="muted"> · <TimeLabel iso={a.created_at} /></span>
          </div>))}

      {(user?.role === "admin" || user?.role === "technician") && (
        <div className="card"><h2>Post a job</h2>
          {[["title", "Job title"], ["company", "Company"], ["location", "Location"], ["skills", "Skills (comma separated)"]]
            .map(([f, label]) => (
              <div className="field" key={f}><label>{label}</label>
                <input value={form[f]} onChange={(e) => setForm({ ...form, [f]: e.target.value })} /></div>))}
          <div className="field"><label>Type</label>
            <select value={form.job_type} onChange={(e) => setForm({ ...form, job_type: e.target.value })}>
              <option>Full-time</option><option>Internship</option><option>Part-time</option><option>Remote</option>
            </select></div>
          <div className="field"><label>Description</label>
            <textarea value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></div>
          <button className="btn" disabled={!form.title.trim() || !form.company.trim() || !form.description.trim()}
            onClick={() => act(async () => {
              await api.post("/network/jobs/", form);
              setForm({ title: "", company: "", location: "", job_type: "Full-time", description: "", skills: "" });
            }, "Job posted.")}>Post job</button>
        </div>)}
    </div>
  );
}
