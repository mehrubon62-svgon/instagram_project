import { Navigate } from "react-router-dom";
import { useAuth } from "@/store/authStore";

export function PrivateRoute({ children }: { children: React.ReactNode }) {
  const { hasToken, loading } = useAuth();
  if (loading) {
    return <div className="min-h-screen flex items-center justify-center text-muted">Loading…</div>;
  }
  if (!hasToken) return <Navigate to="/login" replace />;
  return <>{children}</>;
}
