"use client";
import { useAnalyticsOverview } from "@/hooks/useApi";
import { Card, MetricCard, PageHeader, Spinner } from "@/components/ui";

function BarChart({ data }: { data: { label: string; value: number }[] }) {
  const max = Math.max(...data.map((d) => d.value), 1);
  return (
    <div className="flex items-end gap-1.5 h-[140px] px-1 mt-3">
      {data.map((d, i) => (
        <div key={i} className="flex flex-col items-center gap-1 flex-1">
          <span className="text-[10px] text-[var(--text2)]">{d.value > 999 ? `${(d.value/1000).toFixed(1)}k` : d.value}</span>
          <div
            className={`rounded-t w-full transition-all ${i === data.length - 2 ? "bg-[var(--purple)]" : "bg-[var(--purple3)]"}`}
            style={{ height: `${Math.max(4, Math.round((d.value / max) * 130))}px` }}
          />
          <span className="text-[10px] text-[var(--text3)]">{d.label}</span>
        </div>
      ))}
    </div>
  );
}

export default function AnalyticsPage() {
  const { data: overview, isLoading } = useAnalyticsOverview();

  if (isLoading) return <div className="flex justify-center py-12"><Spinner /></div>;

  return (
    <>
      <PageHeader title="Analytics" subtitle="Flag performance and evaluation trends" />

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-5">
        {(overview?.metrics ?? []).map((m: any, i: number) => (
          <MetricCard key={i} label={m.label} value={m.value} />
        ))}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <Card>
          <div className="font-medium">Evaluations — last 7 days</div>
          <BarChart data={overview?.chart_data ?? []} />
        </Card>

        <Card>
          <div className="font-medium mb-3">How it works</div>
          <div className="space-y-3">
            {[
              { step: "1", title: "Flag evaluated", desc: "Every SDK call is recorded with flag key, user key, and result." },
              { step: "2", title: "Consistent hashing", desc: "MurmurHash3(flag_key + user_key) % 10000 gives a stable bucket." },
              { step: "3", title: "Rule resolution", desc: "Kill switch → disabled → targeting → rollout → default." },
              { step: "4", title: "Async analytics", desc: "Evaluation events are buffered in Redis and batch-written every 5s." },
            ].map((s) => (
              <div key={s.step} className="flex gap-3">
                <div className="w-6 h-6 rounded-full bg-[var(--purple3)] text-[var(--purple)] flex items-center justify-center text-[12px] font-semibold flex-shrink-0">{s.step}</div>
                <div>
                  <div className="text-[13px] font-medium">{s.title}</div>
                  <div className="text-[12px] text-[var(--text2)]">{s.desc}</div>
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </>
  );
}
