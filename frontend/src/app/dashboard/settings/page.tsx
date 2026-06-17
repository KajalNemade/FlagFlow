"use client";
import { Card, Button, FormGroup, Input, PageHeader } from "@/components/ui";

export default function SettingsPage() {
  return (
    <>
      <PageHeader title="Workspace settings" />
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <Card>
          <div className="font-medium mb-3">General</div>
          <FormGroup label="Workspace name"><Input defaultValue="FlagFlow Demo" /></FormGroup>
          <FormGroup label="Slug"><Input defaultValue="flagflow-demo" /></FormGroup>
          <Button variant="primary" size="sm">Save changes</Button>
        </Card>
        <Card>
          <div className="font-medium mb-2">Plan</div>
          <div className="bg-[var(--purple3)] rounded-xl p-4 mb-3">
            <div className="font-semibold text-[var(--purple)] text-[16px]">Free plan</div>
            <div className="text-[13px] text-[var(--purple2)] mt-1">10 flags · 3 environments · 1 member</div>
          </div>
          <Button variant="primary" size="sm">Upgrade to Pro</Button>
          <div className="border-t border-[var(--border)] mt-4 pt-4">
            <div className="font-medium text-[var(--red)] mb-2">Danger zone</div>
            <Button variant="danger" size="sm" className="w-full justify-center">Delete workspace</Button>
          </div>
        </Card>
      </div>
    </>
  );
}
