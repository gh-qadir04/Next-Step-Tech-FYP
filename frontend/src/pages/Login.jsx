import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../AuthContext";
import { BrandMark } from "../components/Icons";

const DEMO = [
  { label: "Admin", email: "admin@nextstep.tech", password: "Admin123!" },
  { label: "Technician", email: "tech@nextstep.tech", password: "Tech123!" },
  { label: "User", email: "user@nextstep.tech", password: "User123!" },
];

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setError(""); setBusy(true);
    try {
      const user = await login(email.trim(), password);
      navigate(user.role === "admin" ? "/admin" : "/dashboard");
    } catch {
      setError("Invalid email or password.");
    } finally { setBusy(false); }
  };

  return (
    <div className="container auth-split">
      <section className="auth-welcome" aria-hidden="true">
        <BrandMark size={52} />
        <h2>Welcome</h2>
        <p>IT support, tickets, appointments and AI assistance in one place.</p>
        <span className="auth-circle one" /><span className="auth-circle two" /><span className="auth-circle three" />
      </section>
      <section className="auth-form">
      <h1 className="page-title">Sign in</h1>
      <p className="muted">Welcome back to Next Step Tech.</p>
      {error && <div className="error" role="alert">{error}</div>}
      <form onSubmit={submit}>
        <div className="field"><label htmlFor="login-email">Email *</label>
          <input id="login-email" type="email" autoComplete="email" placeholder="you@example.com"
            value={email} onChange={(e) => setEmail(e.target.value)} required /></div>
        <div className="field"><label htmlFor="login-password">Password *</label>
          <input id="login-password" type={showPassword ? "text" : "password"}
            autoComplete="current-password" placeholder="Your password"
            value={password} onChange={(e) => setPassword(e.target.value)} required />
          <button className="btn small secondary" type="button"
            aria-pressed={showPassword} onClick={() => setShowPassword(!showPassword)}>
            {showPassword ? "Hide password" : "Show password"}
          </button></div>
        <button className="btn" type="submit" disabled={busy}>{busy ? "Logging in…" : "Login"}</button>
      </form>
      <p><Link to="/forgot-password">Forgot password?</Link></p>
      <p>No account? <Link to="/register">Register here</Link>.</p>
      <div className="card">
        <strong>Demo accounts</strong>
        <p className="muted">Click a role to fill the form, then press Login.</p>
        <div className="toolbar">
          {DEMO.map((d) => (
            <button key={d.label} type="button" className="btn small secondary"
              onClick={() => { setEmail(d.email); setPassword(d.password); setError(""); }}>
              {d.label}
            </button>
          ))}
        </div>
      </div>
      </section>
    </div>
  );
}
