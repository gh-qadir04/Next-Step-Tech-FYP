import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import PageHeader from "../components/PageHeader";
import { SkeletonCards } from "../components/Skeleton";
import api, { apiError } from "../api";
import { useAuth } from "../AuthContext";
import { toast } from "../components/Toast";
import { slaText } from "../sla";

export default function TicketDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const [ticket, setTicket] = useState(null);
  const [comment, setComment] = useState("");
  const [technicians, setTechnicians] = useState([]);
  const [msg, setMsg] = useState("");
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [score, setScore] = useState(5);
  const [ratingComment, setRatingComment] = useState("");
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const [smart, setSmart] = useState(null);
  const [smartBusy, setSmartBusy] = useState(false);

  const load = () => api.get(`/tickets/${id}/`).then((res) => setTicket(res.data)).catch((e) => setError(apiError(e, "Ticket not found.")));
  useEffect(() => { load(); }, [id]);
  useEffect(() => { api.get(`/tickets/${id}/smart/`).then((r) => setSmart(r.data)).catch(() => {}); }, [id]);
  const aiSummary = async () => {
    setSmartBusy(true);
    try { const r = await api.get(`/tickets/${id}/smart/?ai=1`); setSmart(r.data); }
    catch { toast("AI summary unavailable — keyword summary shown.", "error"); }
    finally { setSmartBusy(false); }
  };
  useEffect(() => {
    api.get("/auth/technicians").then((res) => setTechnicians(res.data.results || res.data)).catch(() => {});
  }, []);

  const setStatus = async (st) => {
    await api.post(`/tickets/${id}/set_status/`, { status: st });
    setMsg(`Status changed to ${st}.`);
    load();
  };
  const assign = async (techId) => {
    if (!techId) return;
    await api.post(`/tickets/${id}/assign/`, { technician_id: Number(techId) });
    setMsg("Ticket assigned.");
    load();
  };
  const uploadAttachment = async (e) => {
    e.preventDefault();
    if (!file) return;
    const data = new FormData();
    data.append("file", file);
    setUploading(true);
    try {
      await api.post(`/tickets/${id}/attachments/`, data,
        { headers: { "Content-Type": "multipart/form-data" } });
      toast("Attachment uploaded.");
      setFile(null); e.target.reset(); load();
    } catch (err) {
      toast(err.response?.data?.detail || "Upload failed (images/PDF/TXT, max 5 MB).", "error");
    } finally { setUploading(false); }
  };
  const addComment = async (e) => {
    e.preventDefault();
    await api.post(`/tickets/${id}/comment/`, { body: comment });
    setComment("");
    load();
  };

  const submitRating = async (e) => {
    e.preventDefault();
    try { await api.post(`/tickets/${id}/rate/`, { score, comment: ratingComment });
      toast("Thanks for your rating."); load(); }
    catch (err) { toast(apiError(err, "Could not save rating."), "error"); }
  };
  const addNote = async (e) => {
    e.preventDefault();
    try { await api.post(`/tickets/${id}/internal-notes/`, { body: note });
      setNote(""); toast("Internal note added."); load(); }
    catch (err) { toast(apiError(err, "Could not add note."), "error"); }
  };

  if (error) return <div className="container"><div className="error">{error}</div></div>;
  if (!ticket) return <div className="container"><SkeletonCards count={2} /></div>;
  const staff = user?.role === "admin" || user?.role === "technician";
  return (
    <div className="container">
      <PageHeader title={`#${ticket.id} ${ticket.title}`}
        crumbs={[{label:"Home",to:"/"},{label:"Tickets",to:"/tickets"},{label:`#${ticket.id}`}]} />
      <div className="toolbar no-print">
        <button type="button" className="btn small secondary" onClick={() => window.print()}>Print ticket</button>
      </div>
      <p>
        <span className={`pill ${ticket.status}`}>{ticket.status}</span>{" "}
        <span className={`pill ${ticket.priority}`}>{ticket.priority}</span>{" "}
        <span className="muted">Auto category: {ticket.auto_category} • Suggested priority: {ticket.auto_priority}
          {ticket.sla_due_at ? ` • ${slaText(ticket)} (due ${new Date(ticket.sla_due_at).toLocaleString()})` : ""}</span>
        {ticket.is_overdue && <> <span className="pill critical">SLA overdue</span></>}
      </p>
      {smart && (
        <div className="card smart-card">
          <h3>Smart summary <span className="pill low">{smart.summary_source === "phi3" ? "Phi-3 via Ollama" : "Keyword summary"}</span>
            {" "}<span className={`pill ${smart.sla_risk === "overdue" || smart.sla_risk === "high" ? "critical" : smart.sla_risk === "medium" ? "medium" : "resolved"}`}>SLA risk: {smart.sla_risk}</span></h3>
          <p>{smart.summary}</p>
          <p className="muted">Suggested category: <strong>{smart.suggested_category}</strong> ·
            Suggested priority: <strong>{smart.suggested_priority}</strong>
            {smart.suggested_assignee && <> · Suggested assignee: <strong>{smart.suggested_assignee.name}</strong> ({smart.suggested_assignee.open_tickets} open)</>}
            {smart.sla_label && <> · {smart.sla_label}</>}</p>
          <div className="toolbar">
            <button className="btn small secondary" disabled={smartBusy} onClick={aiSummary}>
              {smartBusy ? "Phi-3 summarising… (up to ~1 min)" : "AI summary with Phi-3"}</button>
            {user?.role === "admin" && smart.suggested_assignee && !ticket.assigned_name && (
              <button className="btn small" onClick={() => assign(smart.suggested_assignee.id)}>
                Assign to {smart.suggested_assignee.name}</button>)}
          </div>
        </div>
      )}
      <div className="card"><p>{ticket.description}</p>
        <p className="muted">By {ticket.user_name} • Service: {ticket.service_title || "—"} • Assigned to: {ticket.assigned_name || "Unassigned"}</p>
      </div>
      <div className="card">
        <h3>Status timeline</h3>
        <ol className="timeline">
          <li className="done"><strong>Created</strong>
            <span>{new Date(ticket.created_at).toLocaleString()} by {ticket.user_name}</span></li>
          <li className={ticket.assigned_name ? "done" : ""}><strong>Assigned</strong>
            <span>{ticket.assigned_name ? `To ${ticket.assigned_name}` : "Waiting for assignment"}</span></li>
          <li className={["in_progress","resolved","closed"].includes(ticket.status) ? "done" : ""}>
            <strong>In progress</strong>
            <span>{["in_progress","resolved","closed"].includes(ticket.status) ? "Work has started" : "Not started yet"}</span></li>
          <li className={["resolved","closed"].includes(ticket.status) ? "done" : ""}>
            <strong>{ticket.status === "closed" ? "Closed" : "Resolved"}</strong>
            <span>{ticket.resolved_at ? new Date(ticket.resolved_at).toLocaleString()
              : ["resolved","closed"].includes(ticket.status) ? "Completed" : "Pending"}</span></li>
        </ol>
      </div>
      {msg && <div className="success">{msg}</div>}
      {staff && (
        <div className="card">
          <h3>Staff actions</h3>
          <div className="toolbar">
            {["in_progress", "resolved", "closed"].map((st) => (
              <button key={st} className="btn small" onClick={() => setStatus(st)}>Mark {st.replace("_", " ")}</button>
            ))}
          </div>
          {user?.role === "admin" && (
            <div className="field"><label>Assign to technician</label>
              <select onChange={(e) => assign(e.target.value)} defaultValue="">
                <option value="">— Select —</option>
                {technicians.map((t) => <option key={t.id} value={t.id}>{t.name} ({t.email})</option>)}
              </select></div>
          )}
        </div>
      )}
      {(ticket.status === "resolved" || ticket.status === "closed") && (
        <div className="card">
          <h3>Customer satisfaction</h3>
          {ticket.rating
            ? <p>Rated <strong>{ticket.rating.score}/5</strong>{ticket.rating.comment ? ` — ${ticket.rating.comment}` : ""}</p>
            : user?.id === ticket.user ? (
              <form onSubmit={submitRating}>
                <div className="stars" aria-label="Rating">
                  {[1,2,3,4,5].map((n) => (
                    <button key={n} type="button" className={n <= score ? "on" : ""}
                      onClick={() => setScore(n)} aria-label={`${n} star`}>★</button>))}
                </div>
                <div className="field"><label>Comment (optional)</label>
                  <textarea value={ratingComment} onChange={(e) => setRatingComment(e.target.value)} /></div>
                <button className="btn small" type="submit">Submit rating</button>
              </form>) : <p className="muted">Not rated yet.</p>}
        </div>
      )}
      {staff && (
        <div className="card">
          <h3>Internal notes (staff only)</h3>
          {(ticket.internal_notes || []).map((n) => (
            <div className="internal-note" key={n.id}>
              <strong>{n.author_name}</strong> <span className="muted">{new Date(n.created_at).toLocaleString()}</span>
              <p>{n.body}</p>
            </div>))}
          {(!ticket.internal_notes || ticket.internal_notes.length === 0) &&
            <p className="muted">No internal notes yet. Customers cannot see these.</p>}
          <form onSubmit={addNote}>
            <div className="field"><label>Add internal note</label>
              <textarea value={note} onChange={(e) => setNote(e.target.value)} required /></div>
            <button className="btn small" type="submit">Add internal note</button>
          </form>
        </div>
      )}
      <div className="card">
        <h3>Attachments</h3>
        {(ticket.attachments || []).map((a) => (
          <p key={a.id}>
            <a href={a.file_url} target="_blank" rel="noreferrer">{a.original_name}</a>{" "}
            <span className="muted">({Math.max(1, Math.round(a.size / 1024))} KB,
              by {a.uploaded_by_name}, {new Date(a.created_at).toLocaleString()})</span>
          </p>
        ))}
        {(!ticket.attachments || ticket.attachments.length === 0) &&
          <p className="muted">No attachments yet (image, PDF or TXT, max 5 MB).</p>}
        <form onSubmit={uploadAttachment}>
          <div className="toolbar">
            <input type="file" accept=".jpg,.jpeg,.png,.gif,.webp,.pdf,.txt"
              onChange={(e) => setFile(e.target.files[0] || null)} required />
            <button className="btn small" type="submit" disabled={uploading || !file}>
              {uploading ? "Uploading…" : "Upload attachment"}</button>
          </div>
        </form>
      </div>
      <div className="card">
        <h3>Comments</h3>
        {ticket.comments.map((c) => (
          <div className="comment" key={c.id}>
            <strong>{c.author_name}</strong> <span className="muted">{new Date(c.created_at).toLocaleString()}</span>
            <p>{c.body}</p>
          </div>
        ))}
        <form onSubmit={addComment}>
          <div className="field"><label>Add a comment</label>
            <textarea value={comment} onChange={(e) => setComment(e.target.value)} required /></div>
          <button className="btn small" type="submit">Post Comment</button>
        </form>
      </div>
    </div>
  );
}
