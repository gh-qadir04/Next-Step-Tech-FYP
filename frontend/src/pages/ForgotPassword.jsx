import { useState } from "react";
import { Link } from "react-router-dom";
import api, { apiError } from "../api";

export default function ForgotPassword() {
  const [email, setEmail] = useState(""); const [msg, setMsg] = useState(""); const [error, setError] = useState(""); const [resetLink, setResetLink] = useState("");
  const submit = async (e) => { e.preventDefault(); setError(""); setMsg("");
    try { const r = await api.post("/auth/forgot-password", { email }); setMsg(r.data.detail); setResetLink(r.data.reset_link || ""); }
    catch (err) { setError(apiError(err, "Could not request a reset link.")); } };
  return <div className="container form-narrow auth-card"><h1 className="page-title">Forgot password</h1>
    {msg && <div className="success">{msg}{resetLink && <p><a href={resetLink}>Reset your password</a></p>}</div>}{error && <div className="error">{error}</div>}
    <form onSubmit={submit}><div className="field"><label>Email</label>
      <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required /></div>
      <button className="btn" type="submit">Send reset link</button></form>
    <p><Link to="/login">Back to login</Link></p></div>;
}
