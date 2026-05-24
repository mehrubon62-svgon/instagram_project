import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { useAuth } from "@/store/authStore";
import { apiErrorMessage } from "@/api/client";
import { toast } from "@/store/toastStore";

export default function LoginPage() {
  const { signIn, hasToken } = useAuth();
  const nav = useNavigate();
  const [u, setU] = useState("");
  const [p, setP] = useState("");
  const [loading, setLoading] = useState(false);

  if (hasToken) return <Navigate to="/feed" replace />;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      await signIn(u, p);
      nav("/feed", { replace: true });
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen w-full max-w-app mx-auto px-6 flex flex-col justify-center bg-bg">
      <h1 className="text-3xl font-bold text-center mb-8">Insta</h1>
      <form onSubmit={submit} className="space-y-3">
        <Input
          placeholder="Username or email"
          value={u}
          onChange={(e) => setU(e.target.value)}
          autoCapitalize="none"
        />
        <Input
          placeholder="Password"
          type="password"
          value={p}
          onChange={(e) => setP(e.target.value)}
        />
        <Button type="submit" full size="lg" loading={loading} disabled={!u || !p}>
          Sign In
        </Button>
      </form>
      <div className="text-center text-sm text-muted mt-6">
        Don't have an account?{" "}
        <Link to="/register" className="text-accent">
          Create one
        </Link>
      </div>
    </div>
  );
}
