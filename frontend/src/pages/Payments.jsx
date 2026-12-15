import { useEffect, useState } from "react";
import { pkr } from "../format";
import { Link, useSearchParams } from "react-router-dom";
import api, { apiError } from "../api";
import { useAuth } from "../AuthContext";

const STATUS_LABEL = { pending: "Pending", pending_verification: "Pending verification",
  completed: "Completed", rejected: "Rejected", failed: "Failed", refunded: "Refunded" };
const METHOD_LABEL = { demo_card: "Card (historical)", demo: "Card (historical)", nayapay_manual: "NayaPay transfer" };

export default function Payments() {
  const { user } = useAuth();
  const [list, setList] = useState([]);
  const [services, setServices] = useState([]);
  const [params] = useSearchParams();
  const [form, setForm] = useState({ service: params.get("service") || "", amount: "" });
  const [nayapay, setNayapay] = useState(null);
  const [txn, setTxn] = useState("");
  const [proof, setProof] = useState(null);
  const [notes, setNotes] = useState({});
  const [msg, setMsg] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  const load = (status = statusFilter) => api.get("/payments/", { params: status ? { status } : {} })
    .then((res) => setList(res.data.results || res.data)).catch(() => {}).finally(() => setLoading(false));
  useEffect(() => { load(""); }, []);
  useEffect(() => {
    api.get("/services/").then((res) => {
      const svcs = res.data.results || res.data;
      setServices(svcs);
      if (form.service) {
        const s = svcs.find((x) => String(x.id) === form.service);
        if (s) setForm((f) => ({ ...f, amount: s.price }));
      }
    }).catch(() => {});
    api.get("/payments/nayapay-info/").then((r) => setNayapay(r.data)).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const pickService = (id) => {
    const s = services.find((x) => String(x.id) === id);
    setForm((f) => ({ ...f, service: id, amount: s ? s.price : f.amount }));
  };

  const pay = async (e) => {
    e.preventDefault(); setError(""); setMsg("");
    try {
      const data = new FormData();
      if (form.service) data.append("service", form.service);
      data.append("amount", form.amount);
      data.append("method", "nayapay_manual");
      data.append("transaction_id", txn);
      if (proof) data.append("proof", proof);
      const res = await api.post("/payments/", data);
      setMsg(`NayaPay payment submitted (${res.data.reference}) — Pending verification.`);
      setTxn(""); setProof(null);
      load();
    } catch (err) { setError(apiError(err, "Payment failed.")); }
  };

  const verify = async (p, decision) => {
    setError(""); setMsg("");
    try {
      await api.post(`/payments/${p.id}/verify/`, { decision, admin_note: notes[p.id] || "" });
      setMsg(`Payment ${p.reference} ${decision === "approve" ? "verified" : "rejected"}.`);
      load();
    } catch (err) { setError(apiError(err, "Could not verify payment.")); }
  };

  const pending = list.filter((p) => p.status === "pending_verification");

  return (
    <div className="container">
      <h1 className="page-title">Payments</h1>
      <p className="muted">Pay by NayaPay transfer. Admin verifies your transaction before completion.</p>
      <div className="pay-steps" aria-label="Payment steps">
        <div className="pay-step"><span className="n">1</span><span><strong>Transfer</strong><br /><span className="muted">Send Rs 1 by NayaPay</span></span></div>
        <div className="pay-step"><span className="n">2</span><span><strong>Submit proof</strong><br /><span className="muted">Transaction ID / screenshot</span></span></div>
        <div className="pay-step"><span className="n">3</span><span><strong>Verification</strong><br /><span className="muted">Admin confirms receipt</span></span></div>
      </div>
      <div className="card">
        <h3>Checkout</h3>
        {loading && <p className="muted">Loading payments…</p>}
        {msg && <div className="success">{msg}</div>}
        {error && <div className="error">{error}</div>}
        <form onSubmit={pay}>
          <div className="field"><label>Service</label>
            <select value={form.service} onChange={(e) => pickService(e.target.value)}>
              <option value="">— Select a service —</option>
              {services.map((s) => <option key={s.id} value={s.id}>{s.title} — {pkr(s.price)}</option>)}
            </select></div>
          <div className="field"><label>Amount (PKR)</label>
            <input type="number" step="0.01" min="1" value={form.amount} readOnly={!!form.service}
              onChange={(e) => setForm({ ...form, amount: e.target.value })} required />
            {form.service && <p className="muted">Locked to the service price: {pkr(form.amount)}.</p>}</div>
          <div className="pay-box">
            <p>Send <strong>{form.amount ? pkr(form.amount) : "—"}</strong> by NayaPay to:</p>
            {nayapay ? <p className="pay-account"><strong>{nayapay.account_name}</strong> — <strong>{nayapay.account_number}</strong>{" "}
              <button className="btn secondary small" type="button"
                onClick={() => navigator.clipboard?.writeText(nayapay.account_number)}>Copy number</button></p>
              : <p className="muted">Loading NayaPay account…</p>}
            <p className="muted">After sending, enter the transaction ID below. Your payment stays Pending verification until an admin confirms the money was received.</p>
            <div className="field"><label>NayaPay transaction ID *</label>
              <input value={txn} onChange={(e) => setTxn(e.target.value)} required /></div>
            <div className="field"><label>Payment screenshot / proof (optional, image or PDF, max 5 MB)</label>
              <input type="file" accept="image/*,.pdf" onChange={(e) => setProof(e.target.files[0] || null)} /></div>
            <button className="btn" type="submit">Submit NayaPay payment</button>
          </div>
        </form>
      </div>

      {user?.role === "admin" && pending.length > 0 && (<>
        <h3>NayaPay payments awaiting verification ({pending.length})</h3>
        {pending.map((p) => (
          <div className="card" key={p.id}>
            <p><strong>{p.reference}</strong> — {p.user_name} — {pkr(p.amount)} — {p.service_title || "General"}
              <br />Transaction ID: <strong>{p.transaction_id}</strong>
              {p.proof_url && <> · <a href={p.proof_url} target="_blank" rel="noreferrer">View proof</a></>}</p>
            <div className="field"><label>Admin note (optional)</label>
              <input value={notes[p.id] || ""} onChange={(e) => setNotes({ ...notes, [p.id]: e.target.value })} /></div>
            <button className="btn" type="button" onClick={() => verify(p, "approve")}>Approve — payment received</button>{" "}
            <button className="btn secondary" type="button" onClick={() => verify(p, "reject")}>Reject</button>
          </div>
        ))}
      </>)}

      <h3>Payment history</h3>
      <div className="toolbar">
        <select aria-label="Filter by status" value={statusFilter}
          onChange={(e) => { setStatusFilter(e.target.value); load(e.target.value); }}>
          <option value="">All statuses</option>
          <option value="pending_verification">Pending verification</option>
          <option value="completed">Completed</option><option value="pending">Pending</option>
          <option value="rejected">Rejected</option><option value="failed">Failed</option>
          <option value="refunded">Refunded</option>
        </select>
      </div>
      <div className="table-wrap"><table>
        <thead><tr><th>Reference</th>{user?.role === "admin" && <th>Customer</th>}<th>Service</th>
          <th>Amount</th><th>Method</th><th>Status</th><th>Date</th><th>Invoice</th></tr></thead>
        <tbody>
          {list.map((p) => (
            <tr key={p.id}>
              <td>{p.reference}</td>
              {user?.role === "admin" && <td>{p.user_name}</td>}
              <td>{p.service_title || "—"}</td>
              <td>{pkr(p.amount)}</td><td>{METHOD_LABEL[p.method] || p.method}</td>
              <td><span className={`pill ${p.status}`}>{STATUS_LABEL[p.status] || p.status}</span></td>
              <td>{new Date(p.payment_date).toLocaleString()}</td>
              <td><Link to={`/payments/${p.id}/invoice`}>View invoice</Link></td>
            </tr>
          ))}
        </tbody>
      </table></div>
      {list.length === 0 && <p className="muted">No payments yet.</p>}
    </div>
  );
}
