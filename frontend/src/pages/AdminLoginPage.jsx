import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { ArrowLeft, ShieldCheck, LockKeyhole } from "lucide-react";
import { request } from "../lib/http.js";
import { useAuth } from "../auth/AuthProvider.jsx";

export default function AdminLoginPage() {
  const [email, setEmail] = useState("pataplug@gmail.com");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const { user, ready, refresh } = useAuth();
  const navigate = useNavigate();

  if (ready && user?.role === "admin" && user.email?.toLowerCase() === "pataplug@gmail.com") {
    return <Navigate to="/admin" replace />;
  }

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await request("/auth/admin/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      const account = await refresh();
      if (account?.role !== "admin" || account.email?.toLowerCase() !== "pataplug@gmail.com") {
        setError("This account does not have administrator access.");
        return;
      }
      navigate("/admin", { replace: true });
    } catch (e) {
      setError(e.message || "Unable to sign in.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-stage admin-auth-stage">
      <section className="auth-story">
        <Link to="/" className="auth-brand"><span className="brand-mark">P</span>PataPlug</Link>
        <div className="auth-story-content">
          <p className="eyebrow light">PRIVATE ADMINISTRATION</p>
          <h1>Platform<br/><em>control centre.</em></h1>
          <p>Authorized access for PataPlug platform administration and operations.</p>
          <div className="auth-service-list"><span><ShieldCheck/>Protected access</span><span><LockKeyhole/>Secure session</span></div>
        </div>
        <div className="auth-story-foot"><ShieldCheck size={15}/> Administrator access only.</div>
      </section>
      <section className="auth-form-side">
        <form className="auth-card" onSubmit={submit}>
          <Link to="/" className="auth-back"><ArrowLeft size={15}/> Back to PataPlug</Link>
          <p className="eyebrow">ADMINISTRATOR SIGN IN</p>
          <h2>Admin login</h2>
          <p className="auth-subtitle">Sign in to the private PataPlug control centre.</p>
          <label>Administrator email<input type="email" required autoComplete="username" value={email} onChange={e => setEmail(e.target.value)} /></label>
          <label>Administrator password<input type="password" required autoComplete="current-password" value={password} onChange={e => setPassword(e.target.value)} placeholder="Enter your admin password" /></label>
          {error && <p className="error-text">{error}</p>}
          <button className="primary-button auth-submit" disabled={busy}>{busy ? "Verifying…" : "Sign in as administrator"}</button>
          <div className="auth-security"><ShieldCheck size={17}/><span>Credentials are verified on the server. The admin password is never sent to or stored in the frontend.</span></div>
        </form>
        <footer className="auth-footer">PataPlug · Private administration <span>© 2026 PataPlug</span></footer>
      </section>
    </div>
  );
}
