import type { ReactNode } from "react";
import { AlertCircle, RefreshCw } from "lucide-react";
import { cn } from "@/lib/utils";

export const fixoraCardClass =
  "rounded-3xl border border-white/85 bg-white/90 shadow-[0_12px_36px_-14px_rgba(30,64,175,0.15)] backdrop-blur-sm";

export const fixoraCardHoverClass =
  "transition-all duration-200 hover:-translate-y-0.5 hover:shadow-[0_18px_42px_-14px_rgba(30,64,175,0.22)]";

export const fixoraPrimaryBtnClass =
  "inline-flex items-center justify-center gap-2 rounded-full bg-amber-300 px-5 py-2.5 text-sm font-semibold text-slate-900 shadow-xs transition hover:-translate-y-0.5 hover:bg-amber-200 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 disabled:opacity-60";

export const fixoraSecondaryBtnClass =
  "inline-flex items-center justify-center gap-2 rounded-full border border-blue-200/80 bg-white/90 px-4 py-2 text-sm font-medium text-blue-950 shadow-2xs transition hover:bg-blue-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 disabled:opacity-60";

interface PageHeaderProps {
  eyebrow?: ReactNode;
  title: string;
  subtitle?: string;
  actions?: ReactNode;
  className?: string;
}

export function PageHeader({
  eyebrow,
  title,
  subtitle,
  actions,
  className,
}: PageHeaderProps) {
  return (
    <header
      className={cn(
        "flex flex-wrap items-end justify-between gap-4 border-b border-blue-200/50 pb-5",
        className,
      )}
    >
      <div>
        {eyebrow && (
          <div className="mb-1.5 inline-flex items-center gap-1.5 rounded-full bg-white/85 px-3 py-1 text-xs font-medium text-blue-800 shadow-2xs ring-1 ring-white">
            {eyebrow}
          </div>
        )}
        <h1 className="font-serif text-3xl tracking-tight text-blue-950 sm:text-4xl">
          {title}
        </h1>
        {subtitle && (
          <p className="mt-1 text-sm text-slate-600">{subtitle}</p>
        )}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2.5">{actions}</div>}
    </header>
  );
}

interface MetricCardProps {
  label: string;
  value: ReactNode;
  hint?: string;
  icon: React.ComponentType<{ className?: string }>;
  accent?: "blue" | "amber" | "emerald";
  className?: string;
}

export function MetricCard({
  label,
  value,
  hint,
  icon: Icon,
  accent = "blue",
  className,
}: MetricCardProps) {
  const iconTone =
    accent === "amber"
      ? "bg-amber-100 text-amber-700"
      : accent === "emerald"
        ? "bg-emerald-100 text-emerald-700"
        : "bg-blue-50 text-blue-700";

  return (
    <div className={cn(fixoraCardClass, "p-4 sm:p-5", className)}>
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-medium text-slate-600">{label}</span>
        <span
          className={cn(
            "inline-flex h-8 w-8 items-center justify-center rounded-xl",
            iconTone,
          )}
        >
          <Icon className="h-4 w-4" />
        </span>
      </div>
      <div className="mt-2.5 font-sans text-2xl font-semibold tracking-tight text-blue-950">
        {value}
      </div>
      {hint && <p className="mt-1 text-[11px] text-slate-500">{hint}</p>}
    </div>
  );
}

const STATUS_BADGE_MAP: Record<string, string> = {
  resolved: "bg-emerald-50 text-emerald-800 ring-emerald-200",
  implemented: "bg-indigo-50 text-indigo-800 ring-indigo-200",
  addressed: "bg-emerald-50 text-emerald-800 ring-emerald-200",
  in_progress: "bg-blue-50 text-blue-800 ring-blue-200",
  under_review: "bg-amber-50 text-amber-800 ring-amber-200",
  submitted: "bg-slate-100 text-slate-700 ring-slate-200",
  verified: "bg-blue-50 text-blue-800 ring-blue-200",
  rejected: "bg-rose-50 text-rose-800 ring-rose-200",
  accepted: "bg-emerald-50 text-emerald-800 ring-emerald-200",
  confirmed: "bg-emerald-50 text-emerald-800 ring-emerald-200",
  pledged: "bg-amber-50 text-amber-800 ring-amber-200",
  pending: "bg-amber-50 text-amber-800 ring-amber-200",
};

export function StatusBadge({
  status,
  className,
}: {
  status: string;
  className?: string;
}) {
  const key = (status || "").trim().toLowerCase().replace(/\s+/g, "_");
  const tone = STATUS_BADGE_MAP[key] || "bg-slate-100 text-slate-700 ring-slate-200";
  const label = status.replace(/_/g, " ");
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2.5 py-0.5 text-[11px] font-medium capitalize ring-1",
        tone,
        className,
      )}
    >
      {label}
    </span>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className={cn(fixoraCardClass, "px-6 py-10 text-center")}>
      <p className="font-serif text-xl text-blue-950">{title}</p>
      {description && (
        <p className="mx-auto mt-1 max-w-md text-xs text-slate-600">
          {description}
        </p>
      )}
      {action && <div className="mt-4 flex justify-center">{action}</div>}
    </div>
  );
}

export function ErrorState({
  message = "Could not load this section.",
  onRetry,
}: {
  message?: string;
  onRetry?: () => void;
}) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-3xl border border-rose-200 bg-rose-50/90 px-5 py-4 text-xs text-rose-900">
      <span className="inline-flex items-center gap-2 font-medium">
        <AlertCircle className="h-4 w-4 text-rose-600" />
        {message}
      </span>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="inline-flex items-center gap-1.5 rounded-full bg-white px-3 py-1 font-semibold text-rose-800 shadow-2xs ring-1 ring-rose-200 hover:bg-rose-100"
        >
          <RefreshCw className="h-3 w-3" /> Retry
        </button>
      )}
    </div>
  );
}

export function LoadingSkeleton({ rows = 3 }: { rows?: number }) {
  return (
    <div className="space-y-3">
      {Array.from({ length: rows }).map((_, i) => (
        <div
          key={i}
          className="h-20 animate-pulse rounded-3xl border border-white/70 bg-white/70"
        />
      ))}
    </div>
  );
}

