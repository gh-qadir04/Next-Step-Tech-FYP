import { useEffect, useState } from "react";
import { pkr } from "../format";
import { Link, useParams } from "react-router-dom";
import api, { apiError } from "../api";

export default function Invoice() {
  const { id } = useParams(); const [inv, setInv] = useState(null); const [error, setError] = useState("");
  useEffect(() => { api.get(`/payments/${id}/invoice/`).then((r) => setInv(r.data))
    .catch((e) => setError(apiError(e, "Invoice not found."))); }, [id]);
  if (error) return <div className="container"><div className="error">{error}</div></div>;
  if (!inv) return <div className="container"><p>Loading invoice…</p></div>;
  return <div className="container invoice-wrap">
    <div className="toolbar no-print"><Link className="btn secondary" to="/payments">Back to payments</Link>
      <button className="btn" onClick={() => window.print()}>Print invoice</button></div>
    <div className="card invoice">
      <h1 className="page-title">Invoice</h1>
      <p><strong>Next Step Tech</strong> — IT Service Management Platform</p>
      <table><tbody>
        <tr><th>Reference</th><td>{inv.reference}</td></tr>
        <tr><th>Customer</th><td>{inv.customer} ({inv.customer_email})</td></tr>
        <tr><th>Service</th><td>{inv.service}</td></tr>
        <tr><th>Amount</th><td>{pkr(inv.amount)} ({inv.currency})</td></tr>
        <tr><th>Method</th><td>{inv.method === "nayapay_manual" ? "NayaPay (manual)" : inv.method}</td></tr>
        {inv.transaction_id && <tr><th>Transaction ID</th><td>{inv.transaction_id}</td></tr>}
        {inv.admin_note && <tr><th>Admin note</th><td>{inv.admin_note}</td></tr>}
        <tr><th>Status</th><td><span className={`pill ${inv.status}`}>{inv.status === "pending_verification" ? "Pending verification" : inv.status}</span></td></tr>
        <tr><th>Date</th><td>{new Date(inv.payment_date).toLocaleString()}</td></tr>
      </tbody></table>
      <p className="muted">{inv.note}</p>
    </div></div>;
}
