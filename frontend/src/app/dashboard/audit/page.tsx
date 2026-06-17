"use client";
import { useState } from "react";
import { useAuditLogs } from "@/hooks/useApi";
import { Badge, Button, Card, PageHeader, Spinner } from "@/components/ui";
import { actionBadgeVariant, envBadgeVariant } from "@/lib/utils";

export default function AuditPage() {
  const [page, setPage] = useState(1);
  const { data, isLoading } = useAuditLogs(page);

  return (
    <>
      <PageHeader title="Audit log" subtitle="Every change — who made it, when, and what changed" />

      {isLoading ? (
        <div className="flex justify-center py-12"><Spinner /></div>
      ) : (
        <Card className="p-0">
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-[13px]">
              <thead>
                <tr>
                  {["Time", "Actor", "Action", "Entity", "Change"].map((h) => (
                    <th key={h} className="text-left px-3 py-2.5 border-b border-[var(--border)] text-[var(--text2)] font-medium text-[12px]">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {(data?.items ?? []).map((a: any) => (
                  <tr key={a.id} className="hover:bg-[var(--bg3)]">
                    <td className="px-3 py-[11px] border-b border-[var(--border)] text-[12px] text-[var(--text3)] whitespace-nowrap">
                      {new Date(a.created_at).toLocaleString()}
                    </td>
                    <td className="px-3 py-[11px] border-b border-[var(--border)]">
                      {a.actor_email ?? "System"}
                    </td>
                    <td className="px-3 py-[11px] border-b border-[var(--border)]">
                      <Badge variant={actionBadgeVariant(a.action)}>{a.action.replace(/_/g, " ")}</Badge>
                    </td>
                    <td className="px-3 py-[11px] border-b border-[var(--border)]">
                      <div className="flex items-center gap-1.5">
                        <Badge variant="gray">{a.entity_type.replace(/_/g, " ")}</Badge>
                        {a.entity_name && <code className="text-[11px] text-[var(--purple)]">{a.entity_name}</code>}
                      </div>
                    </td>
                    <td className="px-3 py-[11px] border-b border-[var(--border)] text-[12px] text-[var(--text2)]">
                      {a.new_value ? JSON.stringify(a.new_value).slice(0, 60) : "—"}
                    </td>
                  </tr>
                ))}
                {(data?.items ?? []).length === 0 && (
                  <tr><td colSpan={5} className="text-center py-10 text-[var(--text3)]">No audit entries yet</td></tr>
                )}
              </tbody>
            </table>
          </div>
          {data && data.total > data.page_size && (
            <div className="flex justify-between items-center px-4 py-3 border-t border-[var(--border)]">
              <span className="text-[12px] text-[var(--text3)]">
                Page {data.page} of {Math.ceil(data.total / data.page_size)} ({data.total} total)
              </span>
              <div className="flex gap-2">
                <Button size="sm" onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1}>← Prev</Button>
                <Button size="sm" onClick={() => setPage(p => p + 1)} disabled={!data.has_next}>Next →</Button>
              </div>
            </div>
          )}
        </Card>
      )}
    </>
  );
}
