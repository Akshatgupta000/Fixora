import { Link } from "react-router-dom";
import { BarChart3, Calendar, Plus, RefreshCw, Shield, Users } from "lucide-react";

interface Props {
  name?: string;
  isAdmin: boolean;
  refreshing?: boolean;
  onRefresh?: () => void;
}

function greeting(): string {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning";
  if (hour < 17) return "Good afternoon";
  return "Good evening";
}

function formattedToday(): string {
  return new Date().toLocaleDateString("en-US", {
    weekday: "short",
    month: "short",
    day: "numeric",
  });
}

const yellowCta =
  "inline-flex items-center gap-2 rounded-full bg-yellow-400 px-4 py-2 text-sm font-semibold text-slate-900 shadow-[0_8px_20px_-6px_rgba(234,179,8,0.55)] transition-all hover:-translate-y-0.5 hover:bg-yellow-300 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700";

const secondaryCta =
  "inline-flex items-center gap-2 rounded-full border border-white/80 bg-white/85 px-4 py-2 text-sm font-medium text-blue-900 shadow-xs transition-all hover:-translate-y-0.5 hover:bg-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700";

export default function DashboardHeader({
  name,
  isAdmin,
  refreshing = false,
  onRefresh,
}: Props) {
  const firstName = name?.trim().split(/\s+/)[0];
  const initial = (firstName?.charAt(0) || "F").toUpperCase();

  return (
    <header className="flex flex-wrap items-center justify-between gap-4 border-b border-blue-200/60 pb-4">
      <div className="flex min-w-0 items-center gap-3.5">
        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-blue-700 font-serif text-lg font-medium text-white shadow-sm ring-2 ring-white">
          {initial}
        </div>
        <div className="min-w-0">
          <h1 className="font-serif text-3xl font-normal tracking-tight text-blue-950 sm:text-4xl">
            {greeting()}
            {firstName ? `, ${firstName}!` : "!"}
          </h1>
          <p className="mt-0.5 truncate text-xs text-slate-600 sm:text-sm">
            {isAdmin
              ? "Platform governance is active. Here's your civic command overview."
              : "Your community is moving forward. Here's your civic overview."}
          </p>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2.5">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-white/80 px-3 py-1.5 text-xs font-medium text-blue-900 ring-1 ring-blue-100/80">
          {isAdmin ? (
            <Shield className="h-3.5 w-3.5 text-blue-700" />
          ) : (
            <Users className="h-3.5 w-3.5 text-blue-700" />
          )}
          {isAdmin ? "Admin workspace" : "Citizen workspace"}
        </span>

        <span className="hidden items-center gap-1.5 rounded-full bg-white/65 px-3 py-1.5 text-xs text-slate-600 ring-1 ring-white/80 sm:inline-flex">
          <Calendar className="h-3.5 w-3.5 text-blue-600" />
          {formattedToday()}
        </span>

        {onRefresh && (
          <button
            type="button"
            onClick={onRefresh}
            disabled={refreshing}
            title="Refresh dashboard data"
            aria-label="Refresh dashboard data"
            className="inline-flex h-9 w-9 items-center justify-center rounded-full border border-white/80 bg-white/80 text-blue-800 shadow-xs transition-colors hover:bg-white disabled:opacity-60"
          >
            <RefreshCw
              className={`h-4 w-4 ${refreshing ? "animate-spin" : ""}`}
            />
          </button>
        )}

        {isAdmin ? (
          <>
            <Link to="/feedback" className={secondaryCta}>
              <Plus className="h-4 w-4 text-blue-700" /> Submit Feedback
            </Link>
            <Link to="/analytics" className={yellowCta}>
              <BarChart3 className="h-4 w-4" /> AI Analytics
            </Link>
          </>
        ) : (
          <Link to="/feedback" className={yellowCta}>
            <Plus className="h-4 w-4" /> Submit Feedback
          </Link>
        )}
      </div>
    </header>
  );
}
