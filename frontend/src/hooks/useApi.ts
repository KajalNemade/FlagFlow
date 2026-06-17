import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { flagApi, workspaceApi, envApi, analyticsApi, auditApi, notificationApi, authApi } from "@/lib/api";
import { useAuthStore } from "@/store/auth";
import { toast } from "sonner";

const useSlug = () => useAuthStore((s) => s.workspaceSlug);

// ── Auth ──────────────────────────────────────────────────────────────────────
export function useMe() {
  return useQuery({ queryKey: ["me"], queryFn: authApi.me, retry: false });
}

// ── Flags ─────────────────────────────────────────────────────────────────────
export function useFlags(search?: string) {
  const slug = useSlug();
  return useQuery({
    queryKey: ["flags", slug, search],
    queryFn: () => flagApi.list(slug, { search }),
  });
}

export function useFlag(key: string) {
  const slug = useSlug();
  return useQuery({
    queryKey: ["flag", slug, key],
    queryFn: () => flagApi.get(slug, key),
    enabled: !!key,
  });
}

export function useCreateFlag() {
  const slug = useSlug();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: object) => flagApi.create(slug, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["flags", slug] });
      toast.success("Flag created");
    },
    onError: (e: any) => toast.error(e?.response?.data?.detail ?? "Failed to create flag"),
  });
}

export function useToggleFlag() {
  const slug = useSlug();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ key, env, enabled }: { key: string; env: string; enabled: boolean }) =>
      flagApi.toggle(slug, key, env, enabled),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["flags", slug] }),
    onError: (e: any) => toast.error(e?.response?.data?.detail ?? "Toggle failed"),
  });
}

export function useKillSwitch() {
  const slug = useSlug();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ key, env, active }: { key: string; env: string; active: boolean }) =>
      flagApi.killSwitch(slug, key, env, active),
    onSuccess: (_, vars) => {
      qc.invalidateQueries({ queryKey: ["flags", slug] });
      toast.warning(vars.active ? "Kill switch activated" : "Kill switch deactivated");
    },
  });
}

export function useUpdateRollout() {
  const slug = useSlug();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ key, env, pct }: { key: string; env: string; pct: number }) =>
      flagApi.updateRollout(slug, key, env, pct),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["flags", slug] });
      toast.success("Rollout updated");
    },
  });
}

export function useDeleteFlag() {
  const slug = useSlug();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (key: string) => flagApi.delete(slug, key),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["flags", slug] });
      toast.success("Flag deleted");
    },
    onError: (e: any) => toast.error(e?.response?.data?.detail ?? "Delete failed"),
  });
}

// ── Workspaces ────────────────────────────────────────────────────────────────
export function useWorkspaces() {
  return useQuery({ queryKey: ["workspaces"], queryFn: workspaceApi.list });
}

export function useMembers() {
  const slug = useSlug();
  return useQuery({ queryKey: ["members", slug], queryFn: () => workspaceApi.members(slug) });
}

export function useInviteMember() {
  const slug = useSlug();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { email: string; role: string }) => workspaceApi.invite(slug, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["members", slug] });
      toast.success("Invitation sent");
    },
    onError: (e: any) => toast.error(e?.response?.data?.detail ?? "Invite failed"),
  });
}

export function useRemoveMember() {
  const slug = useSlug();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (memberId: string) => workspaceApi.removeMember(slug, memberId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["members", slug] });
      toast.success("Member removed");
    },
  });
}

// ── Environments ──────────────────────────────────────────────────────────────
export function useEnvironments() {
  const slug = useSlug();
  return useQuery({ queryKey: ["environments", slug], queryFn: () => envApi.list(slug) });
}

// ── Analytics ─────────────────────────────────────────────────────────────────
export function useAnalyticsOverview() {
  const slug = useSlug();
  return useQuery({
    queryKey: ["analytics", slug],
    queryFn: () => analyticsApi.overview(slug),
    refetchInterval: 30_000,
  });
}

// ── Audit ─────────────────────────────────────────────────────────────────────
export function useAuditLogs(page = 1) {
  const slug = useSlug();
  return useQuery({
    queryKey: ["audit", slug, page],
    queryFn: () => auditApi.list(slug, { page, page_size: 20 }),
  });
}

// ── Notifications ─────────────────────────────────────────────────────────────
export function useNotifications() {
  const slug = useSlug();
  return useQuery({
    queryKey: ["notifications", slug],
    queryFn: () => notificationApi.list(slug),
    refetchInterval: 15_000,
  });
}

export function useMarkAllNotificationsRead() {
  const slug = useSlug();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => notificationApi.markAllRead(slug),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["notifications", slug] }),
  });
}
