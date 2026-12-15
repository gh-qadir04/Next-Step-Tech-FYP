import { useEffect, useState } from "react";
import PageHeader from "../components/PageHeader";
import { pkr } from "../format";
import api from "../api";
import { useAuth } from "../AuthContext";
import { toast } from "../components/Toast";

export default function Marketplace() {
  const { user } = useAuth();
  const [requests, setRequests] = useState([]);
  const [proposals, setProposals] = useState([]);
  const [forms, setForms] = useState({});
  const [msg, setMsg] = useState("");
  const [loading, setLoading] = useState(true);
  const isTech = user?.role === "technician" || user?.role === "admin";

  const load = () => {
    setLoading(true);
    Promise.all([
      api.get("/service-requests/?open=true&page_size=100").then((r) => setRequests(r.data.results || r.data)).catch(() => {}),
      api.get("/proposals/?page_size=100").then((r) => setProposals(r.data.results || r.data)).catch(() => {}),
    ]).finally(() => setLoading(false));
  };
  useEffect(load, []);

  const submit = async (e, reqId) => {
    e.preventDefault();
    const f = forms[reqId] || {};
    try {
      await api.post("/proposals/", { service_request: reqId, price: f.price, estimated_days: Number(f.estimated_days || 1), message: f.message || "" });
      setMsg("Proposal submitted."); toast("Proposal submitted."); load();
    } catch (err) { const d = err.response?.data?.detail || "Could not submit proposal."; setMsg(d); toast(d, "error"); }
  };
  const act = async (id, action) => {
    try { await api.post(`/proposals/${id}/${action}/`); setMsg(`Proposal ${action}ed.`); toast(`Proposal ${action}ed.`); load(); }
    catch (err) { const d = err.response?.data?.detail || `Could not ${action} proposal.`; setMsg(d); toast(d, "error"); }
  };
  const setF = (id, patch) => setForms((s) => ({ ...s, [id]: { ...(s[id] || {}), ...patch } }));

  return (
    <div className="container">
      <PageHeader title="Marketplace" subtitle="Technician proposals for open service requests." />
      <p className="muted">Open requests and technician proposals.</p>
      {msg && <div className="success">{msg}</div>}
      {loading && <p className="muted">Loading marketplace…</p>}
      <h2>Open requests</h2>
      {!loading && requests.length === 0 && <p className="muted">No open requests.</p>}
      {requests.map((r) => (
        <div className="card" key={r.id}>
          <strong>{r.service_title}</strong> <span className={`pill ${r.priority}`}>{r.priority}</span>{" "}
          <span className="pill pending">{r.status}</span>
          <p>{r.description}</p>
          <p className="muted">By {r.user_name} • {new Date(r.created_at).toLocaleString()}</p>
          {isTech && r.user !== user.id && (
            <form onSubmit={(e) => submit(e, r.id)}>
              <div className="toolbar">
                <input type="number" step="0.01" min="1" placeholder="Price (PKR)" required
                  onChange={(e) => setF(r.id, { price: e.target.value })} />
                <input type="number" min="1" placeholder="Estimated days" required
                  onChange={(e) => setF(r.id, { estimated_days: e.target.value })} />
                <input placeholder="Message to client" className="grow"
                  onChange={(e) => setF(r.id, { message: e.target.value })} />
                <button className="btn small" type="submit">Submit Proposal</button>
              </div>
            </form>
          )}
        </div>
      ))}
      <h2>Proposals</h2>
      {!loading && proposals.length === 0 && <p className="muted">No proposals yet.</p>}
      {proposals.map((p) => (
        <div className="card" key={p.id}>
          <strong>{p.service_title}</strong> — {pkr(p.price)} in {p.estimated_days} day(s){" "}
          <span className={`pill ${p.status === "accepted" ? "resolved" : p.status === "rejected" ? "closed" : "pending"}`}>{p.status}</span>
          <p>{p.message || "—"}</p>
          <p className="muted">Technician: {p.technician_name} • Request: {p.request_description}</p>
          {p.status === "pending" && (p.request_owner === user.id || user.role === "admin") && (
            <div className="toolbar">
              <button className="btn small" onClick={() => act(p.id, "accept")}>Accept</button>
              <button className="btn small danger" onClick={() => act(p.id, "reject")}>Reject</button>
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
