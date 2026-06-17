"use client";
import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { authApi } from "@/lib/api";
import { useAuthStore } from "@/store/auth";
import { Button, FormGroup, Input } from "@/components/ui";
import { toast } from "sonner";

export default function LoginPage() {
  const router = useRouter();
  const { setUser } = useAuthStore();
  const [email, setEmail] = useState("demo@flagflow.dev");
  const [password, setPassword] = useState("flagflow123");
  const [loading, setLoading] = useState(false);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      const data = await authApi.login({ email, password });
      localStorage.setItem("access_token", data.access_token);
      localStorage.setItem("refresh_token", data.refresh_token);
      setUser({ id: data.user_id, email: data.email, full_name: data.full_name });
      router.push("/dashboard");
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Invalid credentials");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-[var(--bg3)] px-4">
      <div className="bg-[var(--bg)] border border-[var(--border)] rounded-xl p-8 w-full max-w-[380px]">
        <div className="text-center mb-6">
          <div className="flex items-center justify-center gap-2 font-semibold text-[17px] mb-3">
            <div className="w-7 h-7 bg-[var(--purple)] rounded-lg flex items-center justify-center text-white text-[12px] font-bold">FF</div>
            FlagFlow
          </div>
          <div className="text-[22px] font-semibold">Welcome back</div>
          <p className="text-[13px] text-[var(--text2)] mt-1">Demo: demo@flagflow.dev / flagflow123</p>
        </div>

        <form onSubmit={handleLogin}>
          <FormGroup label="Email">
            <Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required placeholder="you@example.com" />
          </FormGroup>
          <FormGroup label="Password">
            <Input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required placeholder="••••••••" />
          </FormGroup>
          <Button variant="primary" className="w-full justify-center mt-2" size="lg" type="submit" disabled={loading}>
            {loading ? "Signing in..." : "Sign in"}
          </Button>
        </form>

        <p className="text-center mt-4 text-[13px] text-[var(--text2)]">
          No account?{" "}
          <Link href="/auth/signup" className="text-[var(--purple)] hover:underline">Sign up free</Link>
        </p>
      </div>
    </div>
  );
}
