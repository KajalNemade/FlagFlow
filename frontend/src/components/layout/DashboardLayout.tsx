"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import { cn } from "@/lib/utils";
import { authApi } from "@/lib/api";
import { useAuthStore } from "@/store/auth";
import { useNotifications } from "@/hooks/useApi";
import { useQuery } from "@tanstack/react-query";

const NAV = [
  { href: "/dashboard",                 icon: "⊞", label: "Dashboard" },
  { href: "/dashboard/flags",           icon: "⚑", label: "Feature flags" },
  { href: "/dashboard/environments",    icon: "◉", label: "Environments" },
  { href: "/dashboard/analytics",       icon: "▦", label: "Analytics" },
  { href: "/dashboard/audit",           icon: "⊘", label: "Audit log" },
];

const SETTINGS_NAV = [
  { href: "/dashboard/team",            icon: "◎", label: "Team" },
  { href: "/dashboard/sdk",             icon: "⌨", label: "SDK setup" },
  { href: "/dashboard/notifications",   icon: "◎", label: "Notifications", badge: true },
  { href: "/dashboard/profile",         icon: "◉", label: "Profile" },
  { href: "/dashboard/settings",        icon: "⚙", label: "Settings" },
];

function NavItem({ href, icon, label, badge, count }: { href: string; icon: string; label: string; badge?: boolean; count?: number }) {
  const pathname = usePathname();
  const active = pathname === href || (href !== "/dashboard" && pathname.startsWith(href));
  return (
    <Link
      href={href}
      className={cn(
        "flex items-center gap-2 px-2.5 py-[7px] rounded-lg text-[13px] no-underline transition-all",
        active ? "bg-[var(--purple3)] text-[var(--purple)] font-medium" : "text-[var(--text2)] hover:bg-[var(--bg3)] hover:text-[var(--text)]",
      )}
    >
      <span className="w-4 text-center text-[14px]">{icon}</span>
      <span className="flex-1">{label}</span>
      {badge && count && count > 0 && (
        <span className="bg-[var(--purple3)] text-[var(--purple)] text-[10px] font-bold px-1.5 rounded-full">
          {count}
        </span>
      )}
    </Link>
  );
}

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const { setUser, user, workspaceSlug, logout } = useAuthStore();
  const { data: notifications } = useNotifications();
  const unread = (notifications ?? []).filter((n: any) => !n.read).length;

  const { data: meData, isError } = useQuery({
    queryKey: ["me"],
    queryFn: authApi.me,
    retry: false,
  });

  useEffect(() => {
    if (meData) setUser(meData);
    if (isError) router.push("/auth/login");
  }, [meData, isError]);

  function handleLogout() {
    const rt = typeof window !== "undefined" ? localStorage.getItem("refresh_token") : null;
    if (rt) authApi.logout(rt).catch(() => {});
    logout();
    router.push("/auth/login");
  }

  const initials = user?.full_name?.split(" ").map((n) => n[0]).join("").slice(0, 2).toUpperCase() ?? "KN";

  return (
    <div className="flex flex-col min-h-screen">
      {/* Topnav */}
      <nav className="bg-[var(--bg)] border-b border-[var(--border)] h-14 flex items-center justify-between px-5 sticky top-0 z-40">
        <Link href="/" className="flex items-center gap-2 font-semibold text-[15px] no-underline text-[var(--text)]">
          <div className="w-7 h-7 bg-[var(--purple)] rounded-lg flex items-center justify-center text-white text-[12px] font-bold">FF</div>
          FlagFlow
        </Link>
        <div className="flex items-center gap-3">
          <Link href="/dashboard/notifications" className="relative">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" className="text-[var(--text2)]">
              <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9M13.73 21a2 2 0 0 1-3.46 0"/>
            </svg>
            {unread > 0 && (
              <span className="absolute -top-1 -right-1 bg-[var(--red)] text-white text-[9px] font-bold w-4 h-4 rounded-full flex items-center justify-center">
                {unread > 9 ? "9+" : unread}
              </span>
            )}
          </Link>
          <button
            onClick={handleLogout}
            className="w-8 h-8 rounded-full bg-[var(--purple3)] text-[var(--purple)] flex items-center justify-center text-[12px] font-semibold cursor-pointer"
            title={user?.email ?? "User"}
          >
            {initials}
          </button>
        </div>
      </nav>

      <div className="flex flex-1">
        {/* Sidebar */}
        <aside className="w-[220px] bg-[var(--bg)] border-r border-[var(--border)] p-3 flex flex-col gap-0.5 flex-shrink-0 hidden md:flex">
          <div className="text-[11px] font-semibold text-[var(--text3)] uppercase tracking-wider px-2 py-2 pt-3">Main</div>
          {NAV.map((n) => <NavItem key={n.href} {...n} />)}
          <div className="text-[11px] font-semibold text-[var(--text3)] uppercase tracking-wider px-2 py-2 pt-4">Settings</div>
          {SETTINGS_NAV.map((n) => (
            <NavItem key={n.href} {...n} badge={n.badge} count={n.badge ? unread : 0} />
          ))}
          <div className="mt-auto pt-2">
            <Link href="/" className="flex items-center gap-2 px-2.5 py-[7px] rounded-lg text-[13px] no-underline text-[var(--text2)] hover:bg-[var(--bg3)]">
              <span className="w-4 text-center">⌂</span> Landing page
            </Link>
          </div>
        </aside>

        {/* Content */}
        <main className="flex-1 overflow-auto p-6">{children}</main>
      </div>
    </div>
  );
}
