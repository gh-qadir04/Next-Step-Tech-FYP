import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../AuthContext";

export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", username: "", email: "", password: "" });
  const [error, setError] = useState("");

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (form.password.length < 8) { setError("Password must be at least 8 characters."); return; }
    try {
      await register(form.name, form.username, form.email, form.password);
      navigate("/dashboard");
    } catch (err) {
      const data = err.response?.data || {};
      setError(Object.values(data).flat().join(" ") || "Registration failed.");
    }
  };

  return (
    <div className="container form-narrow auth-card">
      <h1 className="page-title">Create Account</h1>
      {error && <div className="error">{error}</div>}
      <form onSubmit={submit}>
        <div className="field"><label>Full name</label>
          <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required /></div>
        <div className="field"><label>Username</label>
          <input value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} required /></div>
        <div className="field"><label>Email</label>
          <input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} required /></div>
        <div className="field"><label>Password (min 8 characters)</label>
          <input type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required /></div>
        <button className="btn" type="submit">Register</button>
      </form>
      <p>Already have an account? <Link to="/login">Login</Link>.</p>
    </div>
  );
}
