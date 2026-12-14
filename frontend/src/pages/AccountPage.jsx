import { UserRound, ShieldCheck, LogOut } from "lucide-react";
import { useAuth } from "../auth/AuthProvider.jsx";

export default function AccountPage() {
  const { user, logout } = useAuth();

  return (
    <section className="workspace-panel account-panel">
      <div className="account-icon"><UserRound/></div>
      <p className="eyebrow">YOUR PROFILE</p>
      <h1>My account</h1>
      <p className="muted">{user?.email}</p>
      <div className="account-note"><ShieldCheck/>Your service requests are linked to your signed-in account.</div>
      <button className="secondary-button" onClick={logout}><LogOut size={16}/> Sign out</button>
    </section>
  );
}
