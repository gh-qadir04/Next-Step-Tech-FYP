import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import api, { apiError } from "../api";

export default function ResetPassword() {
  const [params] = useSearchParams();
  const [password, setPassword] = useState(""); const [confirm, setConfirm] = useState("");
  const [msg, setMsg] = useState(""); const [error, setError] = useState("");
  const submit = async (e) => { e.preventDefault(); setError(""); setMsg("");
    if (password !== confirm) { setError("Passwords do not match."); return; }
    try { const r = await api.post("/auth/reset-password", {
      uid: params.get("uid") || "", token: params.get("token") || "", new_password: password });
      setMsg(r.data.detail); }
    catch (err) { setError(apiError(err, "This reset link is invalid or has expired.")); } };
  return <div className="container form-narrow auth-card"><h1 className="page-title">Reset password</h1>
    {msg && <div className="success">{msg}</div>}{error && <div className="error">{error}</div>}
    <form onSubmit={submit}>
      <div className="field"><label>New password</label>
        <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required /></div>
      <div className="field"><label>Confirm new password</label>
        <input type="password" value={confirm} onChange={(e) => setConfirm(e.target.value)} required /></div>
      <button className="btn" type="submit">Reset password</button></form>
    <p><Link to="/login">Back to login</Link></p></div>;
}
