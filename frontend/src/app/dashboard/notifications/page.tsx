"use client";
import { useNotifications, useMarkAllNotificationsRead } from "@/hooks/useApi";
import { Button, Card, PageHeader, Spinner } from "@/components/ui";

export default function NotificationsPage() {
  const { data: notifications = [], isLoading } = useNotifications();
  const markAll = useMarkAllNotificationsRead();
  const unread = notifications.filter((n: any) => !n.read).length;

  return (
    <>
      <PageHeader title="Notifications" subtitle="Recent alerts and system events">
        {unread > 0 && (
          <Button size="sm" onClick={() => markAll.mutate()}>Mark all read ({unread})</Button>
        )}
      </PageHeader>

      {isLoading ? (
        <div className="flex justify-center py-8"><Spinner /></div>
      ) : notifications.length === 0 ? (
        <Card>
          <div className="text-center py-10 text-[var(--text3)]">
            <div className="text-4xl mb-2">🔔</div>
            <div className="font-medium text-[var(--text2)]">All caught up!</div>
            <div className="text-[13px] mt-1">No notifications yet.</div>
          </div>
        </Card>
      ) : (
        <div className="space-y-2">
          {notifications.map((n: any) => (
            <div
              key={n.id}
              className={`flex gap-3 px-4 py-3 bg-[var(--bg)] border border-[var(--border)] rounded-xl ${!n.read ? "border-[var(--purple3)]" : ""}`}
            >
              <div className={`w-2 h-2 rounded-full mt-1.5 flex-shrink-0 ${n.read ? "bg-[var(--text3)]" : "bg-[var(--purple)]"}`} />
              <div className="flex-1">
                <div className="text-[13px] font-medium text-[var(--text)]">{n.title}</div>
                <div className="text-[12px] text-[var(--text2)] mt-0.5">{n.body}</div>
                <div className="text-[11px] text-[var(--text3)] mt-1">{new Date(n.created_at).toLocaleString()}</div>
              </div>
            </div>
          ))}
        </div>
      )}
    </>
  );
}
