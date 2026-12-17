import { useEffect, useState, type FormEvent } from "react";
import {
  ArrowRight, ArrowUpRight, CarFront, Check, ChevronRight, Clock3,
  CreditCard, MapPin, Menu, ShieldCheck, Wallet, X,
} from "lucide-react";

const API_URL = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");

type PlatformInfo = {
  name: string;
  tagline: string;
  launch_country: string;
  default_currency: string;
  active_modules: string[];
};

export default function App() {
  const [platform, setPlatform] = useState<PlatformInfo | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const [destination, setDestination] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    if (!API_URL) return;
    fetch(`${API_URL}/api/v1/platform`)
      .then((response) => response.ok ? response.json() : null)
      .then((data) => data && setPlatform(data))
      .catch(() => undefined);
  }, []);

  function submitRide(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!destination.trim()) {
      setNotice("Enter your destination to continue.");
      return;
    }
    setNotice("Ride booking is coming online in the next release. No ride has been requested.");
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="PataPlug home">
          <span className="brand-mark">P</span>
          <span>PataPlug</span>
        </a>
        <nav className={menuOpen ? "nav nav-open" : "nav"}>
          <a href="#services" onClick={() => setMenuOpen(false)}>Services</a>
          <a href="#how-it-works" onClick={() => setMenuOpen(false)}>How it works</a>
          <a href="#about" onClick={() => setMenuOpen(false)}>About</a>
        </nav>
        <div className="top-actions">
          <span className="country-label">Kenya <span>·</span> KES</span>
          <a className="sign-in" href="#get-started">Get started <ArrowUpRight size={16} /></a>
        </div>
        <button className="menu-toggle" onClick={() => setMenuOpen(!menuOpen)} aria-label="Toggle menu">
          {menuOpen ? <X /> : <Menu />}
        </button>
      </header>

      <main>
        <section className="hero">
          <div className="hero-copy">
            <div className="eyebrow"><span className="eyebrow-dot" /> BUILT FOR EVERYDAY LIFE IN KENYA</div>
            <h1>More of life.<br /><span>One platform.</span></h1>
            <p className="hero-description">
              A simpler way to move around and manage everyday payments.
              The essentials you need, brought together.
            </p>
            <div className="hero-buttons">
              <a className="button button-primary" href="#services">Explore PataPlug <ArrowRight size={17} /></a>
              <a className="text-link" href="#how-it-works">See how it works <ChevronRight size={16} /></a>
            </div>
            <div className="trust-line"><ShieldCheck size={17} /> Designed around secure, transparent transactions</div>
          </div>

          <div className="hero-panel" aria-label="PataPlug service preview">
            <div className="panel-heading">
              <div><span className="panel-kicker">YOUR EVERYDAY PLATFORM</span><h2>What do you need today?</h2></div>
              <span className="panel-avatar">P</span>
            </div>
            <div className="quick-services">
              <a href="#pay" className="quick-card">
                <span className="service-icon green"><Wallet size={22} /></span>
                <span><strong>Pay</strong><small>Payments & transfers</small></span>
                <ArrowUpRight size={17} />
              </a>
              <a href="#move" className="quick-card">
                <span className="service-icon dark"><CarFront size={22} /></span>
                <span><strong>Move</strong><small>Rides around you</small></span>
                <ArrowUpRight size={17} />
              </a>
            </div>
            <div className="panel-divider" />
            <div className="activity-heading"><strong>Built around your day</strong><span>Coming together</span></div>
            <div className="activity-row"><span className="activity-icon"><CreditCard size={17} /></span><span><b>Everyday payments</b><small>One clear transaction history</small></span><Check size={16} /></div>
            <div className="activity-row"><span className="activity-icon"><MapPin size={17} /></span><span><b>Find a ride</b><small>Plan your next journey</small></span><Clock3 size={16} /></div>
            <div className="panel-footnote">A focused first release. More services will follow.</div>
          </div>
        </section>

        <section className="service-section" id="services">
          <div className="section-intro">
            <div><div className="eyebrow">START WITH THE ESSENTIALS</div><h2>Two everyday needs.<br />One connected experience.</h2></div>
            <p>We're starting with payments and mobility, then expanding carefully as the platform grows.</p>
          </div>
          <div className="service-grid">
            <article className="service-card" id="pay">
              <div className="service-card-top"><span className="large-icon green"><Wallet size={25} /></span><span className="status">FOUNDATION</span></div>
              <h3>PataPlug Pay</h3>
              <p>A clear place to make supported payments and follow your transaction activity.</p>
              <ul><li><Check size={15} /> Payment-provider integrations</li><li><Check size={15} /> Transaction history</li><li><Check size={15} /> Secure payment records</li></ul>
              <a href="#get-started" className="card-link">Explore payments <ArrowRight size={16} /></a>
            </article>
            <article className="service-card" id="move">
              <div className="service-card-top"><span className="large-icon dark"><CarFront size={25} /></span><span className="status">FOUNDATION</span></div>
              <h3>PataPlug Move</h3>
              <p>Plan a journey and, as service areas come online, request a ride through one experience.</p>
              <ul><li><Check size={15} /> Pickup and destination flow</li><li><Check size={15} /> Ride options and estimates</li><li><Check size={15} /> Trip status and receipts</li></ul>
              <a href="#get-started" className="card-link">Explore mobility <ArrowRight size={16} /></a>
            </article>
          </div>
        </section>

        <section className="steps-section" id="how-it-works">
          <div className="eyebrow">SIMPLE BY DESIGN</div>
          <h2>One account. A clearer everyday experience.</h2>
          <div className="steps-grid">
            <div><span>01</span><h3>Get started</h3><p>Set up one PataPlug account for the services you use.</p></div>
            <div><span>02</span><h3>Choose what you need</h3><p>Move between supported everyday services in one place.</p></div>
            <div><span>03</span><h3>Stay in control</h3><p>Follow your bookings and payment activity transparently.</p></div>
          </div>
        </section>

        <section className="ride-preview" id="get-started">
          <div><div className="eyebrow">PATAPlUG MOVE</div><h2>Where would you like to go?</h2><p>We're preparing the first mobility experience. Live ride requests will be enabled once local operations are ready.</p></div>
          <form className="destination-form" onSubmit={submitRide}>
            <label htmlFor="destination">Your destination</label>
            <div className="destination-input"><MapPin size={18} /><input id="destination" value={destination} onChange={(e) => setDestination(e.target.value)} placeholder="Enter a destination" /><button type="submit" aria-label="Continue"><ArrowRight size={18} /></button></div>
            {notice && <p className="form-notice" role="status">{notice}</p>}
          </form>
        </section>
      </main>

      <footer id="about">
        <a className="brand" href="/"><span className="brand-mark">P</span><span>PataPlug</span></a>
        <p>One platform. Everyday possibilities.</p>
        <span className="footer-meta">Kenya · {platform?.default_currency || "KES"} · © {new Date().getFullYear()} PataPlug</span>
      </footer>
    </div>
  );
}
