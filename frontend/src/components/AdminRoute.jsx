import { Navigate } from "react-router-dom";
import { useAuth } from "../auth/AuthProvider.jsx";

export default function AdminRoute({ children }) {
  const { user, ready } = useAuth();
  if (!ready) return <div className="loading-screen">Verifying administrator access…</div>;
  if (!user) return <Navigate to="/admin/login" replace />;
  if (user.role !== "admin" || user.email?.toLowerCase() !== "pataplug@gmail.com") {
    return <Navigate to="/" replace />;
  }
  return children;
}
