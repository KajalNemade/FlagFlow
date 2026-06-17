"use client";
import { useState } from "react";
import { useMe } from "@/hooks/useApi";
import { authApi } from "@/lib/api";
import { useAuthStore } from "@/store/auth";
import { Button, Card, FormGroup, Input, PageHeader, Spinner, Tabs } from "@/components/ui";
import { toast } from "sonner";
import { useQueryClient } from "@tanstack/react-query";

const TABS = [
  { id: "overview", label: "Overview" },
  { id: "edit",     label: "Edit profile" },
  { id: "security", label: "Security" },
];

export default function ProfilePage() {
  const { data: user, isLoading } = useMe();
  const { setUser } = useAuthStore();
  const qc = useQueryClient();
  const [tab, setTab] = useState("overview");
  const [form, setForm] = useState({ full_name: "", avatar_url: "" });
  const [saving, setSaving] = useState(false);

  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm(p => ({ ...p, [k]: e.target.value }));

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    try {
      const updated = await authApi.updateMe({ full_name: form.full_name || user?.full_name });
      setUser(updated);
      qc.invalidateQueries({ queryKey: ["me"] });
      toast.success("Profile updated");
    } catch { toast.error("Update failed"); }
    setSaving(false);
  }

  if (isLoading) return <div className="flex justify-center py-12"><Spinner /></div>;

  const initials = user?.full_name?.split(" ").map((n: string) => n[0]).join("").slice(0, 2).toUpperCase() ?? "??";

  return (
    <>
      <PageHeader title="Profile & account" />
      <Tabs tabs={TABS} active={tab} onChange={setTab} />

      {tab === "overview" && (
        <Card>
          <div className="flex items-center gap-4 mb-5">
            <div className="w-20 h-20 rounded-full bg-[var(--purple3)] text-[var(--purple)] flex items-center justify-center text-[28px] font-semibold">
              {initials}
            </div>
            <div>
              <div className="text-[18px] font-semibold">{user?.full_name}</div>
              <div className="text-[var(--text2)] text-[13px]">{user?.email}</div>
              <span className="inline-block mt-1.5 bg-[var(--purple3)] text-[var(--purple)] text-[11px] font-semibold px-2 py-0.5 rounded-full">
                Pro plan
              </span>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4 text-[13px]">
            <div><div className="text-[12px] text-[var(--text3)] mb-1">Member since</div>{new Date(user?.created_at).toLocaleDateString()}</div>
            <div><div className="text-[12px] text-[var(--text3)] mb-1">Email verified</div>{user?.email_verified ? "✅ Yes" : "❌ No"}</div>
          </div>
        </Card>
      )}

      {tab === "edit" && (
        <Card className="max-w-md">
          <form onSubmit={handleSave}>
            <FormGroup label="Full name">
              <Input defaultValue={user?.full_name} onChange={set("full_name")} />
            </FormGroup>
            <FormGroup label="Email">
              <Input defaultValue={user?.email} disabled className="opacity-60" />
            </FormGroup>
            <Button variant="primary" type="submit" disabled={saving}>{saving ? "Saving..." : "Save changes"}</Button>
          </form>
        </Card>
      )}

      {tab === "security" && (
        <Card className="max-w-md">
          <div className="font-medium mb-3">Password</div>
          <p className="text-[13px] text-[var(--text2)] mb-3">Password changes are not supported in the demo.</p>
          <div className="border-t border-[var(--border)] pt-4 mt-2">
            <div className="font-medium mb-2">Two-factor authentication</div>
            <p className="text-[13px] text-[var(--text2)] mb-3">Add an extra layer of security (coming soon).</p>
            <Button disabled>Enable 2FA</Button>
          </div>
        </Card>
      )}
    </>
  );
}
