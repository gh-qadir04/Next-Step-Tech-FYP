import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../AuthContext";
import { BrandMark } from "../components/Icons";
import { apiError } from "../api";

const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID || "";

export default function Login() {
  const { login, googleLogin, requestEmailCode, verifyEmailCode } = useAuth();
  const navigate = useNavigate();
  const googleBtn = useRef(null);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [codeEmail, setCodeEmail] = useState("");
  const [code, setCode] = useState("");
  const [codeMsg, setCodeMsg] = useState("");
  const [codeBusy, setCodeBusy] = useState(false);

  const go = (user) => navigate(user.role === "admin" ? "/admin" : "/dashboard");

  useEffect(() => {
    if (!GOOGLE_CLIENT_ID) return;
    const init = () => {
      if (!window.google?.accounts?.id || !googleBtn.current) return;
      window.google.accounts.id.initialize({
        client_id: GOOGLE_CLIENT_ID,
        callback: async (res) => {
          setError(""); setBusy(true);
          try { go(await googleLogin(res.credential)); }
          catch (err) { setError(apiError(err, "Google sign-in failed.")); }
          finally { setBusy(false); }
        },
      });
      window.google.accounts.id.renderButton(googleBtn.current, {
        theme: "filled_blue", size: "large", text: "signin_with", shape: "rectangular", logo_alignment: "left", width: 360,
      });
    };
    if (window.google?.accounts?.id) { init(); return; }
    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true; script.defer = true; script.onload = init;
    document.head.appendChild(script);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const submit = async (e) => {
    e.preventDefault();
    setError(""); setBusy(true);
    try { go(await login(email.trim(), password)); }
    catch { setError("Invalid email or password."); }
    finally { setBusy(false); }
  };

  const sendCode = async () => {
    setError(""); setCodeMsg(""); setCodeBusy(true);
    try {
      const data = await requestEmailCode(codeEmail.trim());
      setCodeMsg(data.dev_code
        ? `Local code: ${data.dev_code}`
        : "Code sent. Check your Gmail inbox.");
    } catch (err) { setError(apiError(err, "Could not send code.")); }
    finally { setCodeBusy(false); }
  };

  const verifyCode = async () => {
    setError(""); setCodeBusy(true);
    try { go(await verifyEmailCode(codeEmail.trim(), code.trim())); }
    catch (err) { setError(apiError(err, "Invalid or expired code.")); }
    finally { setCodeBusy(false); }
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

      {GOOGLE_CLIENT_ID
        ? <div ref={googleBtn} aria-label="Continue with Google" style={{ minHeight: 44, marginBottom: 12 }} />
        : <p className="muted">Continue with Google will appear here once Google sign-in is configured.</p>}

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
        <strong>Login with Gmail code</strong>
        <p className="muted">We email you a 6-digit code. No password needed.</p>
        {codeMsg && <div className="success" role="status">{codeMsg}</div>}
        <div className="field"><label htmlFor="code-email">Gmail address</label>
          <input id="code-email" type="email" autoComplete="email" placeholder="you@gmail.com"
            value={codeEmail} onChange={(e) => setCodeEmail(e.target.value)} /></div>
        <button className="btn small secondary" type="button" disabled={codeBusy || !codeEmail.trim()}
          onClick={sendCode}>{codeBusy ? "Please wait…" : "Send code"}</button>
        <div className="field"><label htmlFor="login-code">6-digit code</label>
          <input id="login-code" inputMode="numeric" autoComplete="one-time-code"
            maxLength={6} placeholder="123456"
            value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))} /></div>
        <button className="btn" type="button" disabled={codeBusy || code.length !== 6}
          onClick={verifyCode}>Verify &amp; login</button>
      </div>

      </section>
    </div>
  );
}
