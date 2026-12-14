import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, ArrowRight, ShieldCheck, MapPin, Car, Utensils, Package, ShoppingBag } from "lucide-react";
import { request } from "../lib/http.js";
import { useAuth } from "../auth/AuthProvider.jsx";

export default function AuthPage() {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();
  const { refresh } = useAuth();

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      await request(mode === "login" ? "/auth/login" : "/auth/register", {
        method: "POST",
        body: JSON.stringify(
          mode === "login"
            ? { email, password }
            : { name, email, password }
        ),
      });
      await refresh();
      navigate("/");
    } catch (error) {
      setMessage(error.message || "Unable to complete sign in.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-stage">
      <section className="auth-story">
        <Link to="/" className="auth-brand"><span className="brand-mark">P</span>PataPlug</Link>
        <div className="auth-story-content">
          <p className="eyebrow light">ONE PLATFORM. MANY POSSIBILITIES.</p>
          <h1>Everyday services,<br/><em>within reach.</em></h1>
          <p>Discover trusted services, get things moving and take care of everyday needs from one connected platform.</p>
          <div className="auth-service-list">
            <span><Car/>PDrive</span><span><Utensils/>PFood</span><span><Package/>PSend</span><span><ShoppingBag/>PMart</span>
          </div>
        </div>
        <div className="auth-story-foot"><MapPin size={15}/> Made for Kenya. Built for everyday life.</div>
      </section>
      <section className="auth-form-side">
        <form className="auth-card" onSubmit={submit}>
          <Link to="/" className="auth-back"><ArrowLeft size={15}/> Back to PataPlug</Link>
          <p className="eyebrow">{mode === "login" ? "WELCOME BACK" : "GET STARTED"}</p>
          <h2>{mode === "login" ? "Sign in to PataPlug" : "Create your account"}</h2>
          <p className="auth-subtitle">{mode === "login" ? "Continue to your PataPlug account and services." : "One account gives you access to PataPlug services."}</p>
          {mode === "register" && <label>Full name<input required value={name} onChange={event => setName(event.target.value)} autoComplete="name" placeholder="Enter your full name"/></label>}
          <label>Email address<input required type="email" value={email} onChange={event => setEmail(event.target.value)} autoComplete="email" placeholder="you@example.com"/></label>
          <label>Password<input required minLength={8} type="password" value={password} onChange={event => setPassword(event.target.value)} autoComplete={mode === "login" ? "current-password" : "new-password"} placeholder="At least 8 characters"/></label>
          {message && <p className="error-text">{message}</p>}
          <button className="primary-button auth-submit" disabled={busy}>
            {busy ? "Please wait…" : mode === "login" ? "Sign in to your account" : "Create account"}<ArrowRight size={17}/>
          </button>
          <p className="auth-switch">
            {mode === "login" ? "New to PataPlug?" : "Already have an account?"}
            {" "}<button type="button" onClick={() => { setMode(mode === "login" ? "register" : "login"); setMessage(""); }}>
              {mode === "login" ? "Create an account" : "Sign in"}
            </button>
          </p>
          <div className="auth-security"><ShieldCheck size={17}/><span>Your password is securely hashed. Your sign-in session is protected by an HttpOnly cookie.</span></div>
          <p className="auth-legal">By continuing, you agree to PataPlug's applicable terms and privacy policy.</p>
        </form>
        <footer className="auth-footer">PataPlug · Kenya <span>© 2026 PataPlug</span></footer>
      </section>
    </div>
  );
}
