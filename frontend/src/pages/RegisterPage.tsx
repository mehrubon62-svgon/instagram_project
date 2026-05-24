import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { useAuth } from "@/store/authStore";
import { apiErrorMessage } from "@/api/client";
import { toast } from "@/store/toastStore";

export default function RegisterPage() {
  const { signUp, hasToken } = useAuth();
  const nav = useNavigate();
  const [form, setForm] = useState({ username: "", email: "", password: "", full_name: "" });
  const [loading, setLoading] = useState(false);

  if (hasToken) return <Navigate to="/feed" replace />;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      await signUp(form);
      nav("/feed", { replace: true });
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen w-full max-w-app mx-auto px-6 flex flex-col justify-center bg-bg">
      <h1 className="text-3xl font-bold text-center mb-8">Create Account</h1>
      <form onSubmit={submit} className="space-y-3">
        <Input
          placeholder="Username"
          value={form.username}
          onChange={(e) => setForm({ ...form, username: e.target.value })}
          autoCapitalize="none"
        />
        <Input
          placeholder="Email"
          type="email"
          value={form.email}
          onChange={(e) => setForm({ ...form, email: e.target.value })}
          autoCapitalize="none"
        />
        <Input
          placeholder="Full name (optional)"
          value={form.full_name}
          onChange={(e) => setForm({ ...form, full_name: e.target.value })}
        />
        <Input
          placeholder="Password"
          type="password"
          value={form.password}
          onChange={(e) => setForm({ ...form, password: e.target.value })}
        />
        <Button
          type="submit"
          full
          size="lg"
          loading={loading}
          disabled={!form.username || !form.email || !form.password}
        >
          Create Account
        </Button>
      </form>
      <div className="text-center text-sm text-muted mt-6">
        Already have an account?{" "}
        <Link to="/login" className="text-accent">
          Sign In
        </Link>
      </div>
    </div>
  );
}
