"use client";
import { useState } from "react";
import { useMembers, useInviteMember, useRemoveMember } from "@/hooks/useApi";
import { Badge, Button, Card, FormGroup, Input, Modal, PageHeader, Select, Spinner } from "@/components/ui";

const PERMISSIONS = [
  { label: "View flags",            owner: true,  admin: true,  editor: true,  viewer: true  },
  { label: "Toggle flags",          owner: true,  admin: true,  editor: true,  viewer: false },
  { label: "Create / delete flags", owner: true,  admin: true,  editor: false, viewer: false },
  { label: "Manage team",           owner: true,  admin: true,  editor: false, viewer: false },
  { label: "Billing / settings",    owner: true,  admin: false, editor: false, viewer: false },
];

function roleBadge(role: string) {
  if (role === "owner") return "purple" as const;
  if (role === "admin") return "blue" as const;
  if (role === "editor") return "green" as const;
  return "gray" as const;
}

export default function TeamPage() {
  const { data: members = [], isLoading } = useMembers();
  const invite = useInviteMember();
  const remove = useRemoveMember();
  const [inviteOpen, setInviteOpen] = useState(false);
  const [form, setForm] = useState({ email: "", role: "viewer" });

  function handleInvite(e: React.FormEvent) {
    e.preventDefault();
    invite.mutate(form, { onSuccess: () => { setInviteOpen(false); setForm({ email: "", role: "viewer" }); } });
  }

  return (
    <>
      <PageHeader title="Team" subtitle="Manage members and permissions">
        <Button variant="primary" onClick={() => setInviteOpen(true)}>+ Invite member</Button>
      </PageHeader>

      {isLoading ? (
        <div className="flex justify-center py-8"><Spinner /></div>
      ) : (
        <Card className="p-0 mb-4">
          <table className="w-full border-collapse text-[13px]">
            <thead>
              <tr>
                {["Member", "Email", "Role", "Joined", ""].map((h) => (
                  <th key={h} className="text-left px-3 py-2.5 border-b border-[var(--border)] text-[var(--text2)] font-medium text-[12px]">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {members.map((m: any) => (
                <tr key={m.id} className="hover:bg-[var(--bg3)]">
                  <td className="px-3 py-[11px] border-b border-[var(--border)]">
                    <div className="flex items-center gap-2">
                      <div className="w-7 h-7 rounded-full bg-[var(--purple3)] text-[var(--purple)] flex items-center justify-center text-[11px] font-semibold">
                        {m.full_name?.split(" ").map((n: string) => n[0]).join("").slice(0, 2).toUpperCase()}
                      </div>
                      {m.full_name}
                    </div>
                  </td>
                  <td className="px-3 py-[11px] border-b border-[var(--border)] text-[var(--text2)]">{m.email}</td>
                  <td className="px-3 py-[11px] border-b border-[var(--border)]">
                    <Badge variant={roleBadge(m.role)}>{m.role}</Badge>
                  </td>
                  <td className="px-3 py-[11px] border-b border-[var(--border)] text-[var(--text2)]">
                    {new Date(m.joined_at).toLocaleDateString()}
                  </td>
                  <td className="px-3 py-[11px] border-b border-[var(--border)]">
                    {m.role !== "owner" && (
                      <Button size="sm" variant="danger" onClick={() => remove.mutate(m.id)}>Remove</Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}

      <Card>
        <div className="font-medium mb-3">Role permissions</div>
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-[13px]">
            <thead>
              <tr>
                <th className="text-left px-3 py-2 border-b border-[var(--border)] text-[12px] font-medium text-[var(--text2)]">Permission</th>
                {["Owner", "Admin", "Editor", "Viewer"].map((r) => (
                  <th key={r} className="text-center px-3 py-2 border-b border-[var(--border)] text-[12px] font-medium text-[var(--text2)]">{r}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {PERMISSIONS.map((p) => (
                <tr key={p.label} className="hover:bg-[var(--bg3)]">
                  <td className="px-3 py-[9px] border-b border-[var(--border)]">{p.label}</td>
                  {[p.owner, p.admin, p.editor, p.viewer].map((v, i) => (
                    <td key={i} className="px-3 py-[9px] border-b border-[var(--border)] text-center">{v ? "✅" : "❌"}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <Modal open={inviteOpen} onClose={() => setInviteOpen(false)} title="Invite team member">
        <form onSubmit={handleInvite}>
          <FormGroup label="Email address">
            <Input type="email" value={form.email} onChange={(e) => setForm(p => ({ ...p, email: e.target.value }))} required placeholder="colleague@company.com" />
          </FormGroup>
          <FormGroup label="Role">
            <Select value={form.role} onChange={(e) => setForm(p => ({ ...p, role: e.target.value }))}>
              <option value="admin">Admin</option>
              <option value="editor">Editor</option>
              <option value="viewer">Viewer</option>
            </Select>
          </FormGroup>
          <div className="flex justify-end gap-2 mt-4">
            <Button type="button" onClick={() => setInviteOpen(false)}>Cancel</Button>
            <Button variant="primary" type="submit" disabled={invite.isPending}>
              {invite.isPending ? "Sending..." : "Send invitation"}
            </Button>
          </div>
        </form>
      </Modal>
    </>
  );
}
