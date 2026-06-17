"use client";
import { useEnvironments } from "@/hooks/useApi";
import { Badge, Button, Card, PageHeader, Spinner } from "@/components/ui";

function envStatus(slug: string) {
  if (slug === "production") return "green" as const;
  if (slug === "staging") return "amber" as const;
  return "blue" as const;
}

export default function EnvironmentsPage() {
  const { data: envs = [], isLoading } = useEnvironments();

  if (isLoading) return <div className="flex justify-center py-12"><Spinner /></div>;

  return (
    <>
      <PageHeader title="Environments" subtitle="Separate configs for dev, staging, and production">
        <Button variant="primary">+ New environment</Button>
      </PageHeader>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {envs.map((env: any) => (
          <Card key={env.id}>
            <div className="flex justify-between items-start mb-3">
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <div className="w-3 h-3 rounded-full" style={{ background: env.color }} />
                  <div className="font-semibold">{env.name}</div>
                </div>
                <Badge variant={envStatus(env.slug)}>
                  {env.is_production ? "Production" : env.slug === "staging" ? "Testing" : "Dev"}
                </Badge>
              </div>
              {env.is_production && <span title="Production environment" className="text-[var(--text3)]">🔒</span>}
            </div>

            <div className="text-[13px] text-[var(--text2)] mb-3">
              {env.description ?? `${env.name} environment for testing and deployment`}
            </div>

            <div className="text-[11px] text-[var(--text3)] font-medium mb-1.5 uppercase tracking-wide">Environment ID</div>
            <div className="font-mono text-[11px] bg-[var(--bg3)] px-2.5 py-1.5 rounded-lg text-[var(--text2)] break-all">
              {env.id}
            </div>

            <div className="mt-3 pt-3 border-t border-[var(--border)] flex gap-2">
              <Button size="sm">View API keys</Button>
              {!env.is_production && <Button size="sm" variant="danger">Delete</Button>}
            </div>
          </Card>
        ))}
      </div>
    </>
  );
}
