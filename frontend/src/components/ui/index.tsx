"use client";
import { cn } from "@/lib/utils";
import { X } from "lucide-react";

// ── cn util ───────────────────────────────────────────────────────────────────
export { cn };

// ── Button ────────────────────────────────────────────────────────────────────
interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "default" | "primary" | "danger" | "ghost";
  size?: "sm" | "md" | "lg";
}

export function Button({ variant = "default", size = "md", className, ...props }: ButtonProps) {
  return (
    <button
      className={cn(
        "inline-flex items-center gap-1.5 rounded-lg font-medium cursor-pointer transition-all duration-150 border disabled:opacity-50 disabled:cursor-not-allowed",
        size === "sm" && "px-2.5 py-1.5 text-[12px]",
        size === "md" && "px-3.5 py-1.5 text-[13px]",
        size === "lg" && "px-5 py-2.5 text-[14px]",
        variant === "default" && "border-[var(--border)] bg-[var(--bg)] text-[var(--text)] hover:bg-[var(--bg3)]",
        variant === "primary" && "border-[var(--purple)] bg-[var(--purple)] text-white hover:bg-[var(--purple2)]",
        variant === "danger"  && "border-[var(--red2)] bg-[var(--red2)] text-[var(--red)] hover:opacity-90",
        variant === "ghost"   && "border-transparent bg-transparent text-[var(--text2)] hover:bg-[var(--bg3)]",
        className,
      )}
      {...props}
    />
  );
}

// ── Badge ─────────────────────────────────────────────────────────────────────
type BadgeVariant = "green" | "red" | "amber" | "blue" | "purple" | "gray";

const bv: Record<BadgeVariant, string> = {
  green:  "bg-[var(--green2)] text-[#166534]",
  red:    "bg-[var(--red2)]   text-[#991b1b]",
  amber:  "bg-[var(--amber2)] text-[#92400e]",
  blue:   "bg-[var(--blue2)]  text-[#1e40af]",
  purple: "bg-[var(--purple3)] text-[var(--purple2)]",
  gray:   "bg-[var(--bg3)]    text-[var(--text2)]",
};

export function Badge({ variant = "gray", className, children }: { variant?: BadgeVariant; className?: string; children: React.ReactNode }) {
  return (
    <span className={cn("inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-semibold", bv[variant], className)}>
      {children}
    </span>
  );
}

// ── Card ──────────────────────────────────────────────────────────────────────
export function Card({ className, children, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div className={cn("bg-[var(--bg)] border border-[var(--border)] rounded-xl p-5", className)} {...props}>
      {children}
    </div>
  );
}

// ── Input ─────────────────────────────────────────────────────────────────────
export function Input({ className, ...props }: React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn("w-full px-2.5 py-2 border border-[var(--border)] rounded-lg text-[13px] bg-[var(--bg)] outline-none focus:border-[var(--purple)] transition-colors", className)}
      {...props}
    />
  );
}

// ── Select ────────────────────────────────────────────────────────────────────
export function Select({ className, ...props }: React.SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select
      className={cn("w-full px-2.5 py-2 border border-[var(--border)] rounded-lg text-[13px] bg-[var(--bg)] outline-none focus:border-[var(--purple)] cursor-pointer", className)}
      {...props}
    />
  );
}

// ── Label ─────────────────────────────────────────────────────────────────────
export function Label({ className, ...props }: React.LabelHTMLAttributes<HTMLLabelElement>) {
  return <label className={cn("block text-[12px] font-medium text-[var(--text2)] mb-1.5", className)} {...props} />;
}

// ── FormGroup ─────────────────────────────────────────────────────────────────
export function FormGroup({ label, children, className }: { label: string; children: React.ReactNode; className?: string }) {
  return (
    <div className={cn("mb-3.5", className)}>
      <Label>{label}</Label>
      {children}
    </div>
  );
}

// ── Toggle ────────────────────────────────────────────────────────────────────
export function Toggle({ checked, onChange, disabled }: { checked: boolean; onChange?: (v: boolean) => void; disabled?: boolean }) {
  return (
    <label className={cn("ff-toggle", disabled && "opacity-50 cursor-not-allowed")}>
      <input type="checkbox" checked={checked} disabled={disabled} onChange={(e) => onChange?.(e.target.checked)} />
      <div className="ff-track" />
      <div className="ff-thumb" />
    </label>
  );
}

// ── Progress ──────────────────────────────────────────────────────────────────
export function Progress({ value, className }: { value: number; className?: string }) {
  return (
    <div className={cn("bg-[var(--bg3)] rounded-full h-1.5 overflow-hidden", className)}>
      <div className="h-full rounded-full bg-[var(--purple)] transition-all" style={{ width: `${Math.min(100, Math.max(0, value))}%` }} />
    </div>
  );
}

// ── Modal ─────────────────────────────────────────────────────────────────────
export function Modal({ open, onClose, title, children }: { open: boolean; onClose: () => void; title: string; children: React.ReactNode }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <div className="bg-[var(--bg)] rounded-xl p-6 w-full max-w-[480px] shadow-xl">
        <div className="flex justify-between items-center mb-5">
          <div className="text-[16px] font-semibold">{title}</div>
          <button onClick={onClose} className="text-[var(--text3)] hover:text-[var(--text)] p-1">
            <X size={16} />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

// ── MetricCard ────────────────────────────────────────────────────────────────
export function MetricCard({ label, value, change, changeType }: { label: string; value: string; change?: string; changeType?: "up" | "down" }) {
  return (
    <div className="bg-[var(--bg)] border border-[var(--border)] rounded-xl px-5 py-4">
      <div className="text-[12px] text-[var(--text3)] font-medium mb-1.5">{label}</div>
      <div className="text-2xl font-semibold">{value}</div>
      {change && (
        <div className={cn("text-[12px] mt-1", changeType === "down" ? "text-[var(--red)]" : "text-[var(--green)]")}>{change}</div>
      )}
    </div>
  );
}

// ── PageHeader ────────────────────────────────────────────────────────────────
export function PageHeader({ title, subtitle, children }: { title: string; subtitle?: string; children?: React.ReactNode }) {
  return (
    <div className="flex justify-between items-start mb-5">
      <div>
        <h1 className="text-xl font-semibold text-[var(--text)]">{title}</h1>
        {subtitle && <p className="text-[13px] text-[var(--text2)] mt-0.5">{subtitle}</p>}
      </div>
      {children && <div className="flex gap-2">{children}</div>}
    </div>
  );
}

// ── Tabs ──────────────────────────────────────────────────────────────────────
export function Tabs({ tabs, active, onChange }: { tabs: { id: string; label: string }[]; active: string; onChange: (id: string) => void }) {
  return (
    <div className="flex gap-0 border-b border-[var(--border)] mb-5">
      {tabs.map((t) => (
        <button
          key={t.id}
          onClick={() => onChange(t.id)}
          className={cn(
            "px-3.5 py-2 text-[13px] border-b-2 -mb-px transition-all cursor-pointer bg-transparent",
            active === t.id ? "text-[var(--purple)] border-[var(--purple)] font-medium" : "text-[var(--text2)] border-transparent hover:text-[var(--text)]",
          )}
        >
          {t.label}
        </button>
      ))}
    </div>
  );
}

// ── SearchBar ─────────────────────────────────────────────────────────────────
export function SearchBar({ placeholder = "Search...", value, onChange }: { placeholder?: string; value?: string; onChange?: (v: string) => void }) {
  return (
    <div className="flex items-center gap-2 bg-[var(--bg3)] border border-[var(--border)] rounded-lg px-3 py-1.5 w-[220px]">
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="text-[var(--text3)]">
        <circle cx="11" cy="11" r="8" /><path d="m21 21-4.35-4.35" />
      </svg>
      <input className="border-none bg-transparent outline-none text-[13px] w-full text-[var(--text)]" placeholder={placeholder} value={value} onChange={(e) => onChange?.(e.target.value)} />
    </div>
  );
}

// ── Spinner ───────────────────────────────────────────────────────────────────
export function Spinner({ size = 20 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" className="animate-spin text-[var(--purple)]">
      <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" strokeOpacity="0.2" />
      <path d="M12 2a10 10 0 0 1 10 10" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
    </svg>
  );
}

// ── EmptyState ────────────────────────────────────────────────────────────────
export function EmptyState({ title, description, action }: { title: string; description?: string; action?: React.ReactNode }) {
  return (
    <div className="text-center py-14 px-5 text-[var(--text3)]">
      <div className="w-12 h-12 bg-[var(--bg3)] rounded-xl mx-auto mb-3 flex items-center justify-center">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" className="text-[var(--text3)]">
          <rect x="3" y="3" width="18" height="18" rx="2" /><path d="M9 9h6M9 13h6M9 17h4" />
        </svg>
      </div>
      <div className="font-medium text-[var(--text2)] mb-1">{title}</div>
      {description && <p className="text-[13px]">{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}
