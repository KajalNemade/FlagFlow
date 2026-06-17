"use client";
import { useState } from "react";
import { useFlags, useCreateFlag, useToggleFlag, useDeleteFlag, useKillSwitch, useUpdateRollout, useEnvironments } from "@/hooks/useApi";
import { Button, Card, Toggle, Progress, Badge, Modal, FormGroup, Input, Select, SearchBar, Tabs, PageHeader, Spinner, EmptyState } from "@/components/ui";
import { envBadgeVariant } from "@/lib/utils";
import { toast } from "sonner";

function CreateFlagModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { data: envs } = useEnvironments();
  const create = useCreateFlag();
  const [form, setForm] = useState({ key: "", name: "", description: "", flag_type: "boolean", tags: "" });
  const set = (k: keyof typeof form) => (e: any) => setForm(p => ({ ...p, [k]: e.target.value }));

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    create.mutate({ ...form, tags: form.tags ? form.tags.split(",").map(t => t.trim()) : [] }, {
      onSuccess: () => { onClose(); setForm({ key: "", name: "", description: "", flag_type: "boolean", tags: "" }); },
    });
  }

  return (
    <Modal open={open} onClose={onClose} title="Create feature flag">
      <form onSubmit={handleSubmit}>
        <FormGroup label="Flag key (e.g. new_checkout_flow)">
          <Input value={form.key} onChange={set("key")} placeholder="my_feature_flag" required pattern="[a-z0-9_-]+" />
        </FormGroup>
        <FormGroup label="Name">
          <Input value={form.name} onChange={set("name")} placeholder="My feature flag" required />
        </FormGroup>
        <FormGroup label="Description">
          <Input value={form.description} onChange={set("description")} placeholder="What does this flag control?" />
        </FormGroup>
        <FormGroup label="Type">
          <Select value={form.flag_type} onChange={set("flag_type")}>
            <option value="boolean">Boolean (on/off)</option>
            <option value="string">String</option>
            <option value="number">Number</option>
            <option value="json">JSON</option>
          </Select>
        </FormGroup>
        <FormGroup label="Tags (comma-separated)">
          <Input value={form.tags} onChange={set("tags")} placeholder="payments, checkout" />
        </FormGroup>
        <div className="flex justify-end gap-2 mt-5">
          <Button onClick={onClose} type="button">Cancel</Button>
          <Button variant="primary" type="submit" disabled={create.isPending}>
            {create.isPending ? "Creating..." : "Create flag"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}

function RolloutModal({ flag, env, current, open, onClose }: { flag: string; env: string; current: number; open: boolean; onClose: () => void }) {
  const [pct, setPct] = useState(current);
  const update = useUpdateRollout();
  return (
    <Modal open={open} onClose={onClose} title="Update rollout percentage">
      <div className="mb-4">
        <div className="text-[13px] text-[var(--text2)] mb-3">
          Flag: <code className="text-[var(--purple)]">{flag}</code> in <strong>{env}</strong>
        </div>
        <div className="flex items-center gap-3 mb-2">
          <input type="range" min={0} max={100} value={pct} onChange={(e) => setPct(+e.target.value)} className="flex-1" />
          <span className="text-[20px] font-semibold min-w-[48px]">{pct}%</span>
        </div>
        <Progress value={pct} />
        <p className="text-[12px] text-[var(--text3)] mt-2">
          Users receive a consistent bucket via MurmurHash3. Same user always gets the same result.
        </p>
      </div>
      <div className="flex justify-end gap-2">
        <Button onClick={onClose}>Cancel</Button>
        <Button variant="primary" onClick={() => update.mutate({ key: flag, env, pct }, { onSuccess: onClose })} disabled={update.isPending}>
          Update rollout
        </Button>
      </div>
    </Modal>
  );
}

const TABS = [
  { id: "all", label: "All flags" },
  { id: "active", label: "Active" },
  { id: "inactive", label: "Inactive" },
];

export default function FlagsPage() {
  const [search, setSearch] = useState("");
  const [tab, setTab] = useState("all");
  const [createOpen, setCreateOpen] = useState(false);
  const [rolloutModal, setRolloutModal] = useState<{ flag: string; env: string; current: number } | null>(null);

  const { data: flags = [], isLoading } = useFlags(search);
  const toggleFlag = useToggleFlag();
  const deleteFlag = useDeleteFlag();
  const killSwitch = useKillSwitch();

  const filtered = flags.filter((f: any) => {
    const hasActive = (f.environments ?? []).some((e: any) => e.enabled);
    if (tab === "active") return hasActive;
    if (tab === "inactive") return !hasActive;
    return true;
  });

  function handleDelete(key: string, permanent: boolean) {
    if (permanent) { toast.error("Cannot delete a permanent flag"); return; }
    if (!confirm(`Delete flag "${key}"?`)) return;
    deleteFlag.mutate(key);
  }

  return (
    <>
      <PageHeader title="Feature flags" subtitle="Manage flags across all environments">
        <SearchBar placeholder="Search flags..." value={search} onChange={setSearch} />
        <Button variant="primary" onClick={() => setCreateOpen(true)}>+ New flag</Button>
      </PageHeader>

      <Tabs tabs={TABS} active={tab} onChange={setTab} />

      {isLoading ? (
        <div className="flex justify-center py-12"><Spinner /></div>
      ) : filtered.length === 0 ? (
        <Card>
          <EmptyState
            title="No flags found"
            description={search ? "Try a different search term" : "Create your first feature flag to get started."}
            action={!search && <Button variant="primary" onClick={() => setCreateOpen(true)}>+ Create flag</Button>}
          />
        </Card>
      ) : (
        <Card className="p-0">
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-[13px]">
              <thead>
                <tr>
                  {["Flag key", "Name", "Type", "Environment status", "Rollout", "Updated", ""].map((h) => (
                    <th key={h} className="text-left px-3 py-2.5 border-b border-[var(--border)] text-[var(--text2)] font-medium text-[12px]">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {filtered.map((f: any) => (
                  <tr key={f.key} className="hover:bg-[var(--bg3)] transition-colors">
                    <td className="px-3 py-[11px] border-b border-[var(--border)]">
                      <code className="text-[12px] text-[var(--purple)]">{f.key}</code>
                      {f.permanent && <span className="ml-1 text-[10px] text-[var(--amber)]">🔒</span>}
                    </td>
                    <td className="px-3 py-[11px] border-b border-[var(--border)] text-[var(--text2)]">{f.name}</td>
                    <td className="px-3 py-[11px] border-b border-[var(--border)]">
                      <Badge variant="gray">{f.flag_type}</Badge>
                    </td>
                    <td className="px-3 py-[11px] border-b border-[var(--border)]">
                      <div className="flex gap-2 flex-wrap">
                        {(f.environments ?? []).map((env: any) => (
                          <div key={env.environment_slug} className="flex items-center gap-1.5">
                            <Badge variant={envBadgeVariant(env.environment_slug)}>{env.environment_slug.slice(0, 3)}</Badge>
                            <Toggle
                              checked={env.enabled}
                              onChange={(v) => toggleFlag.mutate({ key: f.key, env: env.environment_slug, enabled: v })}
                            />
                            {env.kill_switch && <span title="Kill switch active" className="text-[var(--red)] text-[10px]">🛑</span>}
                          </div>
                        ))}
                      </div>
                    </td>
                    <td className="px-3 py-[11px] border-b border-[var(--border)]">
                      {(f.environments ?? []).slice(0, 1).map((env: any) => (
                        <div key={env.environment_slug} className="flex items-center gap-2 cursor-pointer" onClick={() => setRolloutModal({ flag: f.key, env: env.environment_slug, current: env.rollout_percentage })}>
                          <Progress value={env.rollout_percentage} className="w-[60px]" />
                          <span className="text-[12px] text-[var(--text2)]">{env.rollout_percentage}%</span>
                        </div>
                      ))}
                    </td>
                    <td className="px-3 py-[11px] border-b border-[var(--border)] text-[12px] text-[var(--text3)]">
                      {new Date(f.updated_at).toLocaleDateString()}
                    </td>
                    <td className="px-3 py-[11px] border-b border-[var(--border)]">
                      <div className="flex gap-1">
                        {(f.environments ?? []).slice(0, 1).map((env: any) => (
                          <Button key={env.environment_slug} size="sm" variant="danger" title="Kill switch"
                            onClick={() => killSwitch.mutate({ key: f.key, env: env.environment_slug, active: !env.kill_switch })}>
                            {env.kill_switch ? "🟢" : "🛑"}
                          </Button>
                        ))}
                        <Button size="sm" variant="danger" onClick={() => handleDelete(f.key, f.permanent)}>✕</Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      <CreateFlagModal open={createOpen} onClose={() => setCreateOpen(false)} />
      {rolloutModal && (
        <RolloutModal
          {...rolloutModal}
          open={true}
          onClose={() => setRolloutModal(null)}
        />
      )}
    </>
  );
}
