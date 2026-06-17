"use client";
import Link from "next/link";
import { useAnalyticsOverview, useFlags, useAuditLogs } from "@/hooks/useApi";
import { MetricCard, Card, Button, Spinner, EmptyState } from "@/components/ui";

function BarChart({ data }: { data: { label: string; value: number }[] }) {
  const max = Math.max(...data.map((d) => d.value), 1);
  return (
    <div className="flex items-end gap-1.5 h-[120px] px-1 mt-2">
      {data.map((d, i) => (
        <div key={i} className="flex flex-col items-center gap-1 flex-1">
          <span className="text-[9px] text-[var(--text3)]">{d.value > 1000 ? `${(d.value / 1000).toFixed(1)}k` : d.value}</span>
          <div
            className={`rounded-t w-full transition-all ${i === data.length - 2 ? "bg-[var(--purple)]" : "bg-[var(--purple3)]"}`}
            style={{ height: `${Math.round((d.value / max) * 100)}px` }}
          />
          <span className="text-[9px] text-[var(--text3)]">{d.label}</span>
        </div>
      ))}
    </div>
  );
}

export default function DashboardPage() {
  const { data: overview, isLoading: oLoading } = useAnalyticsOverview();
  const { data: flags, isLoading: fLoading } = useFlags();
  const { data: audit } = useAuditLogs(1);

  const recentFlags = (flags ?? []).slice(0, 5);
  const recentAudit = (audit?.items ?? []).slice(0, 5);

  return (
    <>
      <div className="flex justify-between items-start mb-5">
        <div>
          <h1 className="text-xl font-semibold">Dashboard</h1>
          <p className="text-[13px] text-[var(--text2)] mt-0.5">Welcome back 👋</p>
        </div>
        <Link href="/dashboard/flags">
          <Button variant="primary">+ New flag</Button>
        </Link>
      </div>

      {/* Metrics */}
      {oLoading ? (
        <div className="flex justify-center py-8"><Spinner /></div>
      ) : (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-5">
          {(overview?.metrics ?? []).map((m: any, i: number) => (
            <MetricCard key={i} label={m.label} value={m.value} />
          ))}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-5">
        {/* Chart */}
        <Card>
          <div className="font-medium mb-1">Evaluations — last 7 days</div>
          {overview?.chart_data?.length > 0 ? (
            <BarChart data={overview.chart_data} />
          ) : (
            <div className="text-center py-8 text-[var(--text3)] text-[13px]">No evaluation data yet</div>
          )}
        </Card>

        {/* Recent flags */}
        <Card>
          <div className="flex justify-between items-center mb-3">
            <div className="font-medium">Recent flags</div>
            <Link href="/dashboard/flags" className="text-[12px] text-[var(--purple)] hover:underline">View all</Link>
          </div>
          {fLoading ? <Spinner /> : recentFlags.length === 0 ? (
            <EmptyState title="No flags yet" description="Create your first feature flag to get started." />
          ) : (
            <div>
              {recentFlags.map((f: any) => (
                <div key={f.key} className="flex items-center justify-between py-2 border-b border-[var(--border)] last:border-0">
                  <div>
                    <code className="text-[12px] text-[var(--purple)]">{f.key}</code>
                    <div className="text-[11px] text-[var(--text3)]">{f.name}</div>
                  </div>
                  <div className="flex gap-1">
                    {(f.environments ?? []).filter((e: any) => e.enabled).length > 0 ? (
                      <span className="bg-[var(--green2)] text-[#166534] text-[10px] px-1.5 py-0.5 rounded-full font-medium">
                        {(f.environments ?? []).filter((e: any) => e.enabled).length} active
                      </span>
                    ) : (
                      <span className="bg-[var(--bg3)] text-[var(--text3)] text-[10px] px-1.5 py-0.5 rounded-full">disabled</span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      {/* Recent audit */}
      <Card>
        <div className="flex justify-between items-center mb-3">
          <div className="font-medium">Recent activity</div>
          <Link href="/dashboard/audit" className="text-[12px] text-[var(--purple)] hover:underline">View all</Link>
        </div>
        {recentAudit.length === 0 ? (
          <div className="text-[13px] text-[var(--text3)] text-center py-4">No activity yet</div>
        ) : (
          <div className="space-y-2">
            {recentAudit.map((a: any) => (
              <div key={a.id} className="flex items-start gap-2.5 py-2 border-b border-[var(--border)] last:border-0">
                <div className="w-2 h-2 rounded-full bg-[var(--purple)] mt-1.5 flex-shrink-0" />
                <div>
                  <span className="text-[13px]">
                    <strong>{a.actor_email}</strong> {a.action.replace(/_/g, " ")}{" "}
                    <code className="text-[var(--purple)] text-[11px]">{a.entity_name}</code>
                  </span>
                  <div className="text-[11px] text-[var(--text3)] mt-0.5">
                    {new Date(a.created_at).toLocaleString()}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </>
  );
}
