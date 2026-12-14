import { useEffect, useMemo, useState } from "react";
import {
  Activity, ArrowRight, Bell, Bike, BriefcaseBusiness, Building2, CalendarDays,
  CarFront, Check, ChevronDown, CircleHelp, Compass, GraduationCap, HeartPulse,
  Home, Hotel, LifeBuoy, LogIn, MapPin, Menu, MessageCircle, Package, Search,
  Send, ShoppingBag, Sparkles, Utensils, Wallet, Wrench, X
} from "lucide-react";

const API = (import.meta.env.VITE_API_URL || "https://pataplug-api.onrender.com").replace(/\/$/, "");
const services = [
  { id:"pdrive", name:"PDrive", desc:"Rides, boda bodas and car hire", icon:CarFront, category:"Move" },
  { id:"pfood", name:"PFood", desc:"Restaurants, meals and delivery", icon:Utensils, category:"Daily" },
  { id:"psend", name:"PSend", desc:"Parcels and courier delivery", icon:Package, category:"Move" },
  { id:"pmart", name:"PMart", desc:"Shop products from local sellers", icon:ShoppingBag, category:"Daily" },
  { id:"ppay", name:"PPay", desc:"Payments and your wallet", icon:Wallet, category:"Money" },
  { id:"pfix", name:"PFix", desc:"Find trusted repair professionals", icon:Wrench, category:"Home" },
  { id:"pstay", name:"PStay", desc:"Hotels and places to stay", icon:Hotel, category:"Explore" },
  { id:"pbook", name:"PBook", desc:"Book appointments and services", icon:CalendarDays, category:"Daily" },
  { id:"pchat", name:"PChat", desc:"Connect and communicate", icon:MessageCircle, category:"Connect" },
  { id:"pevents", name:"PEvents", desc:"Discover events and tickets", icon:Activity, category:"Explore" },
  { id:"phome", name:"PHome", desc:"Property, homes and rentals", icon:Home, category:"Home" },
  { id:"pwork", name:"PWork", desc:"Jobs, tasks and opportunities", icon:BriefcaseBusiness, category:"Connect" },
  { id:"plearn", name:"PLearn", desc:"Courses, skills and tutors", icon:GraduationCap, category:"Connect" },
  { id:"ptravel", name:"PTravel", desc:"Trips and travel experiences", icon:Compass, category:"Explore" },
  { id:"phealth", name:"PHealth", desc:"Find healthcare services", icon:HeartPulse, category:"Daily" },
  { id:"nenva", name:"Nenva AI", desc:"Your intelligent PataPlug assistant", icon:Sparkles, category:"Connect" }
];
const categories = ["All", "Move", "Daily", "Money", "Home", "Explore", "Connect"];

async function api(path, { token, ...options } = {}) {
  const response = await fetch(API + path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {})
    }
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || data.message || "Something went wrong. Please try again.");
  return data;
}

export default function App() {
  const [token, setToken] = useState(() => localStorage.getItem("pataplug_token") || "");
  const [user, setUser] = useState(null);
  const [authOpen, setAuthOpen] = useState(false);
  const [authMode, setAuthMode] = useState("login");
  const [activeCategory, setActiveCategory] = useState("All");
  const [search, setSearch] = useState("");
  const [selectedService, setSelectedService] = useState(null);
  const [requestOpen, setRequestOpen] = useState(false);
  const [requests, setRequests] = useState([]);
  const [nenvaOpen, setNenvaOpen] = useState(false);
  const [chat, setChat] = useState([]);
  const [chatInput, setChatInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [mobileMenu, setMobileMenu] = useState(false);

  useEffect(() => {
    if (!token) { setUser(null); return; }
    api("/api/auth/me", { token }).then(setUser).catch(() => {
      localStorage.removeItem("pataplug_token"); setToken(""); setUser(null);
    });
  }, [token]);

  useEffect(() => {
    if (token) api("/api/requests", { token }).then(setRequests).catch(() => {});
    else setRequests([]);
  }, [token]);

  const visibleServices = useMemo(() => services.filter(s =>
    (activeCategory === "All" || s.category === activeCategory) &&
    (s.name + " " + s.desc).toLowerCase().includes(search.toLowerCase())
  ), [activeCategory, search]);

  function signOut() {
    localStorage.removeItem("pataplug_token"); setToken(""); setUser(null); setRequests([]);
    setNotice("You have signed out.");
  }

  async function submitAuth(event) {
    event.preventDefault(); setBusy(true); setNotice("");
    const form = new FormData(event.currentTarget);
    const payload = Object.fromEntries(form.entries());
    try {
      const result = await api(authMode === "login" ? "/api/auth/login" : "/api/auth/register", {
        method: "POST", body: JSON.stringify(payload)
      });
      localStorage.setItem("pataplug_token", result.access_token);
      setToken(result.access_token); setUser(result.user); setAuthOpen(false);
      setNotice(authMode === "login" ? "Welcome back." : "Your PataPlug account is ready.");
    } catch (error) { setNotice(error.message); }
    finally { setBusy(false); }
  }

  async function submitRequest(event) {
    event.preventDefault(); if (!token) { setAuthOpen(true); return; }
    setBusy(true); setNotice("");
    const form = new FormData(event.currentTarget);
    const payload = Object.fromEntries(form.entries());
    payload.service = selectedService.id;
    try {
      const created = await api("/api/requests", { token, method: "POST", body: JSON.stringify(payload) });
      setRequests(current => [created, ...current]); setRequestOpen(false);
      setNotice("Your request has been submitted.");
    } catch (error) { setNotice(error.message); }
    finally { setBusy(false); }
  }

  async function sendNenva(event) {
    event.preventDefault(); const message = chatInput.trim();
    if (!message || busy) return;
    const history = chat;
    setChat(current => [...current, { role:"user", content:message }]);
    setChatInput(""); setBusy(true);
    try {
      const result = await api("/api/nenva/chat", { token, method:"POST", body:JSON.stringify({ message, history }) });
      setChat(current => [...current, { role:"assistant", content:result.reply }]);
    } catch (error) {
      setChat(current => [...current, { role:"assistant", content:error.message }]);
    } finally { setBusy(false); }
  }

  return <div className="app-shell">
    <header className="topbar">
      <a className="brand" href="#" aria-label="PataPlug home">
        <span className="brand-mark">P</span><span>Pata<span className="brand-accent">Plug</span></span>
      </a>
      <nav className={mobileMenu ? "nav-links open" : "nav-links"}>
        <a href="#services" onClick={() => setMobileMenu(false)}>Explore services</a>
        <a href="#how" onClick={() => setMobileMenu(false)}>How it works</a>
        <a href="#requests" onClick={() => setMobileMenu(false)}>My activity</a>
      </nav>
      <div className="top-actions">
        <button className="icon-button" aria-label="Notifications" onClick={() => setNotice("You are all caught up.")}><Bell size={19}/></button>
        {user ? <div className="account-menu"><span className="avatar">{user.name?.[0]?.toUpperCase() || "U"}</span><span className="account-name">{user.name}</span><button className="text-button" onClick={signOut}>Sign out</button></div>
          : <button className="button button-dark" onClick={() => {setAuthMode("login");setAuthOpen(true);}}> <LogIn size={16}/> Sign in</button>}
      </div>
      <button className="mobile-toggle" onClick={() => setMobileMenu(v => !v)} aria-label="Toggle navigation">{mobileMenu ? <X/> : <Menu/>}</button>
    </header>

    <main>
      <section className="hero">
        <div className="hero-copy">
          <div className="eyebrow"><span className="live-dot"/> MADE FOR EVERYDAY KENYA</div>
          <h1>One place.<br/><span>So many ways</span> to get things done.</h1>
          <p>Move around, order what you need, find help and discover new experiences — all from one simple place.</p>
          <div className="hero-actions">
            <a className="button button-primary" href="#services">Explore PataPlug <ArrowRight size={17}/></a>
            <button className="button button-outline" onClick={() => setNenvaOpen(true)}><Sparkles size={17}/> Ask Nenva</button>
          </div>
          <div className="hero-trust"><span><Check size={15}/> Built for Kenya</span><span><Check size={15}/> One account</span><span><Check size={15}/> Everyday convenience</span></div>
        </div>
        <div className="hero-panel">
          <div className="panel-top"><span className="panel-label">YOUR DAY, CONNECTED</span><span className="panel-status"><i/> READY TO EXPLORE</span></div>
          <div className="quick-grid">
            {services.slice(0,4).map((s) => <button key={s.id} className="quick-item" onClick={() => setSelectedService(s)}><span className="quick-icon"><s.icon size={21}/></span><b>{s.name}</b><small>{s.desc.split(" ")[0]} {s.desc.split(" ")[1]}</small></button>)}
          </div>
          <div className="nenva-strip"><span className="nenva-orb"><Sparkles size={20}/></span><span><b>Meet Nenva</b><small>Your assistant across PataPlug</small></span><button onClick={() => setNenvaOpen(true)} aria-label="Open Nenva"><ArrowRight size={19}/></button></div>
        </div>
        <div className="hero-decoration decor-one"/><div className="hero-decoration decor-two"/>
      </section>

      <section className="service-section section-wrap" id="services">
        <div className="section-heading"><div><div className="eyebrow">THE PATAPlUG NETWORK</div><h2>What do you need today?</h2><p>Explore services designed to work together.</p></div><span className="service-count">{services.length} services</span></div>
        <div className="search-bar"><Search size={19}/><input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search rides, food, shopping, repairs..."/><span>⌘ K</span></div>
        <div className="category-row">{categories.map(c => <button key={c} className={activeCategory === c ? "category active" : "category"} onClick={() => setActiveCategory(c)}>{c}</button>)}</div>
        <div className="service-grid">{visibleServices.map((s) => <button className="service-card" key={s.id} onClick={() => s.id === "nenva" ? setNenvaOpen(true) : setSelectedService(s)}>
          <span className="service-icon"><s.icon size={22}/></span><span className="service-card-copy"><b>{s.name}</b><small>{s.desc}</small></span><ArrowRight className="service-arrow" size={17}/>
        </button>)}</div>
        {visibleServices.length === 0 && <div className="empty-state">No services match that search.</div>}
      </section>

      <section className="how-section" id="how"><div className="section-wrap"><div className="section-heading"><div><div className="eyebrow">SIMPLE BY DESIGN</div><h2>One account. A connected experience.</h2><p>Start with what you need. PataPlug brings the journey together.</p></div></div><div className="steps-grid">
        <div className="step"><span>01</span><div className="step-icon"><Search/></div><h3>Find a service</h3><p>Choose from everyday services in one place.</p></div>
        <div className="step"><span>02</span><div className="step-icon"><Send/></div><h3>Send your request</h3><p>Tell us what you need and where you need it.</p></div>
        <div className="step"><span>03</span><div className="step-icon"><Check/></div><h3>Follow your activity</h3><p>Keep your requests together in your account.</p></div>
      </div></div></section>

      <section className="activity-section section-wrap" id="requests"><div className="section-heading"><div><div className="eyebrow">YOUR PATAPlUG</div><h2>Recent activity</h2><p>Your service requests in one view.</p></div>{user && <span className="service-count">{requests.length} requests</span>}</div>
        {!user ? <div className="activity-empty"><div className="empty-icon"><Activity/></div><div><b>Your activity will appear here</b><p>Sign in to see and manage your service requests.</p></div><button className="button button-outline" onClick={() => setAuthOpen(true)}>Sign in</button></div>
        : requests.length === 0 ? <div className="activity-empty"><div className="empty-icon"><Package/></div><div><b>No requests yet</b><p>Choose a service above to get started.</p></div></div>
        : <div className="request-list">{requests.map(r => <div className="request-row" key={r.id}><div><b>{r.title}</b><small>{r.reference} · {r.service?.toUpperCase()}</small></div><span className={"status status-" + r.status}>{r.status?.replace("_"," ")}</span></div>)}</div>}
      </section>
      <section className="nenva-banner section-wrap"><div className="nenva-banner-icon"><Sparkles size={27}/></div><div><div className="eyebrow">YOUR PATAPlUG ASSISTANT</div><h2>Have a question? Ask Nenva.</h2><p>Get help finding the right PataPlug service and planning your next step.</p></div><button className="button button-light" onClick={() => setNenvaOpen(true)}>Talk to Nenva <ArrowRight size={17}/></button></section>
    </main>

    <footer><div className="footer-brand"><span className="brand-mark">P</span><b>PataPlug</b></div><span>Everyday services, connected.</span><span>© {new Date().getFullYear()} PataPlug</span></footer>

    {notice && <div className="toast" role="status">{notice}<button onClick={() => setNotice("")} aria-label="Dismiss"><X size={16}/></button></div>}

    {authOpen && <div className="modal-backdrop" onMouseDown={e => e.target === e.currentTarget && setAuthOpen(false)}><div className="modal">
      <button className="modal-close" onClick={() => setAuthOpen(false)} aria-label="Close"><X/></button><div className="eyebrow">WELCOME TO PATAPLUG</div><h2>{authMode === "login" ? "Good to have you back." : "Create your account."}</h2><p>One account for your PataPlug services.</p>
      <form onSubmit={submitAuth} className="form-stack">{authMode === "register" && <label>Full name<input name="name" required minLength="2" placeholder="Your name"/></label>}
        <label>Email address<input name="email" type="email" required placeholder="you@example.com"/></label>
        {authMode === "register" && <label>Phone number<input name="phone" required placeholder="07xx xxx xxx"/></label>}
        <label>Password<input name="password" type="password" required minLength="10" placeholder="At least 10 characters"/></label>
        <button className="button button-primary full" disabled={busy}>{busy ? "Please wait..." : authMode === "login" ? "Sign in" : "Create account"}</button>
      </form><div className="modal-switch">{authMode === "login" ? "New to PataPlug?" : "Already have an account?"} <button onClick={() => setAuthMode(authMode === "login" ? "register" : "login")}>{authMode === "login" ? "Create account" : "Sign in"}</button></div>
    </div></div>}

    {selectedService && !requestOpen && <div className="modal-backdrop" onMouseDown={e => e.target === e.currentTarget && setSelectedService(null)}><div className="modal">
      <button className="modal-close" onClick={() => setSelectedService(null)} aria-label="Close"><X/></button><span className="service-icon modal-service-icon"><selectedService.icon size={23}/></span><div className="eyebrow">{selectedService.name.toUpperCase()}</div><h2>What can we help you with?</h2><p>{selectedService.desc}. Submit a request and keep track of it in your PataPlug activity.</p>
      <button className="button button-primary full" onClick={() => {setSelectedService(selectedService);setRequestOpen(true);setSelectedService(selectedService);}}>Create a request <ArrowRight size={17}/></button>
      <p className="fine-print">Availability and fulfilment depend on participating service providers in your area.</p>
    </div></div>}

    {requestOpen && selectedService && <div className="modal-backdrop" onMouseDown={e => e.target === e.currentTarget && setRequestOpen(false)}><div className="modal">
      <button className="modal-close" onClick={() => setRequestOpen(false)} aria-label="Close"><X/></button><div className="eyebrow">NEW {selectedService.name.toUpperCase()} REQUEST</div><h2>Tell us what you need.</h2><form className="form-stack" onSubmit={submitRequest}>
        <label>Request title<input name="title" required maxLength="180" placeholder="e.g. Ride to town"/></label>
        <label>Details<textarea name="description" rows="3" placeholder="Add useful details..."/></label>
        <label>Pickup or location<input name="pickup" placeholder="Area, town or pickup point"/></label>
        <label>Destination (if applicable)<input name="destination" placeholder="Where should it go?"/></label>
        <label>Estimated budget (KES)<input name="amount" type="number" min="0" max="10000000" step="1" defaultValue="0"/></label>
        {!user && <p className="fine-print">You will be asked to sign in before submitting.</p>}
        <button className="button button-primary full" disabled={busy}>{busy ? "Submitting..." : "Submit request"} <ArrowRight size={17}/></button>
      </form>
    </div></div>}

    {nenvaOpen && <div className="chat-panel"><div className="chat-head"><span className="nenva-orb"><Sparkles size={19}/></span><div><b>Nenva</b><small>PataPlug assistant</small></div><button onClick={() => setNenvaOpen(false)} aria-label="Close Nenva"><X/></button></div>
      <div className="chat-messages">{chat.length === 0 && <div className="chat-welcome"><Sparkles size={25}/><b>Hi, I'm Nenva.</b><p>Ask me about PataPlug services or tell me what you're trying to get done.</p></div>}
        {chat.map((m,i) => <div key={i} className={"chat-bubble " + m.role}>{m.content}</div>)}{busy && <div className="chat-bubble assistant">Nenva is thinking…</div>}</div>
      <form className="chat-form" onSubmit={sendNenva}><input value={chatInput} onChange={e => setChatInput(e.target.value)} placeholder="Ask Nenva anything..." /><button disabled={busy || !chatInput.trim()} aria-label="Send message"><Send size={18}/></button></form>
      {!token && <div className="chat-foot">Sign in to use your PataPlug assistant.</div>}
    </div>}
  </div>;
}
