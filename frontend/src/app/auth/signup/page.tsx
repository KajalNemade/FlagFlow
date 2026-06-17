"use client";
import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { authApi } from "@/lib/api";
import { useAuthStore } from "@/store/auth";
import { Button, FormGroup, Input } from "@/components/ui";
import { toast } from "sonner";

export default function SignupPage() {
  const router = useRouter();
  const { setUser } = useAuthStore();
  const [form, setForm] = useState({ full_name: "", email: "", password: "" });
  const [loading, setLoading] = useState(false);

  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm((p) => ({ ...p, [k]: e.target.value }));

  async function handleRegister(e: React.FormEvent) {
    e.preventDefault();
    if (form.password.length < 8) { toast.error("Password must be at least 8 characters"); return; }
    setLoading(true);
    try {
      const data = await authApi.register(form);
      localStorage.setItem("access_token", data.access_token);
      localStorage.setItem("refresh_token", data.refresh_token);
      setUser({ id: data.user_id, email: data.email, full_name: data.full_name });
      toast.success("Account created! Creating your workspace...");
      router.push("/dashboard");
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Registration failed");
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
          <div className="text-[22px] font-semibold">Create your account</div>
          <p className="text-[13px] text-[var(--text2)] mt-1">Free forever. No credit card needed.</p>
        </div>

        <form onSubmit={handleRegister}>
          <FormGroup label="Full name">
            <Input value={form.full_name} onChange={set("full_name")} required placeholder="Kajal Nemade" />
          </FormGroup>
          <FormGroup label="Email">
            <Input type="email" value={form.email} onChange={set("email")} required placeholder="you@example.com" />
          </FormGroup>
          <FormGroup label="Password">
            <Input type="password" value={form.password} onChange={set("password")} required placeholder="Min 8 characters" />
          </FormGroup>
          <Button variant="primary" className="w-full justify-center mt-2" size="lg" type="submit" disabled={loading}>
            {loading ? "Creating account..." : "Create account"}
          </Button>
        </form>

        <p className="text-center mt-4 text-[13px] text-[var(--text2)]">
          Have an account?{" "}
          <Link href="/auth/login" className="text-[var(--purple)] hover:underline">Sign in</Link>
        </p>
      </div>
    </div>
  );
}
