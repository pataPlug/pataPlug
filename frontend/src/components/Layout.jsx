import { NavLink, Link, useLocation } from "react-router-dom";
import { House, Compass, MessageCircle, Wallet, UserRound, LogOut, Briefcase } from "lucide-react";
import { useAuth } from "../auth/AuthProvider.jsx";

export default function Layout({ children }) {
  const { user, logout } = useAuth();
  const location = useLocation();
  const isAuth = location.pathname === "/auth";
  const isAdminArea = location.pathname.startsWith("/admin");

  // Admin authentication and operations use a separate, private application shell.
  if (isAdminArea) return <div className="admin-app-shell">{children}</div>;

  return (
    <div className={isAuth ? "app-shell auth-shell" : "app-shell"}>
      <header className="topbar">
        <Link to="/" className="brand"><span className="brand-mark">P</span>PataPlug</Link>
        <div className="top-actions">
          <span>Kenya</span>
          {user ? <>
            <Link to="/account" className="avatar">{(user.email || "P").slice(0, 1).toUpperCase()}</Link>
            <button className="signout-button" onClick={logout} title="Sign out"><LogOut size={17}/></button>
          </> : <Link className="signin-link" to="/auth">Sign in</Link>}
        </div>
      </header>
      {isAuth ? <main className="auth-main">{children}</main> : <>
        <div className="content-wrap">
          <aside className="sidebar">
            <p className="nav-caption">WORKSPACE</p>
            <NavLink to="/"><House/>Home</NavLink>
            <a href="/#services"><Compass/>Explore services</a>
            <NavLink to="/services/pchat"><MessageCircle/>Messages</NavLink>
            <NavLink to="/services/ppay"><Wallet/>PPay</NavLink>
            <NavLink to="/account"><UserRound/>My account</NavLink>
            <NavLink to="/provider"><Briefcase/>Provider portal</NavLink>
            <div className="sidebar-note"><b>One platform.</b><span>Many everyday services.</span></div>
          </aside>
          <main className="main-content">{children}</main>
        </div>
        <nav className="mobile-nav">
          <NavLink to="/"><House/><span>Home</span></NavLink>
          <a href="/#services"><Compass/><span>Explore</span></a>
          <NavLink to="/services/nenva"><span className="nav-n">N</span><span>Nenva</span></NavLink>
          <NavLink to="/services/ppay"><Wallet/><span>PPay</span></NavLink>
          <NavLink to="/account"><UserRound/><span>Account</span></NavLink>
        </nav>
      </>}
    </div>
  );
}
