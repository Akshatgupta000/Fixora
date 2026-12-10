import { useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  BarChart3,
  Building2,
  CheckCircle,
  MapPin,
  RefreshCw,
  Smile,
  Sparkles,
} from "lucide-react";
import {
  cardSurface,
  type AdminDashboardSummary,
  type DashboardSummary,
} from "./types";

interface Props {
  data: DashboardSummary | null;
  adminData: AdminDashboardSummary | null;
  isAdmin: boolean;
  failed?: boolean;
  onRetry?: () => void;
}

export default function CivicMetrics({
  data,
  adminData,
  isAdmin,
  failed = false,
  onRetry,
}: Props) {
  const [showAllTypes, setShowAllTypes] = useState(false);
  if (isAdmin && adminData) {
    const resolvedPct =
      adminData.total_feedback > 0
        ? Math.min(
            100,
            Math.round(
              (adminData.resolved_feedback / adminData.total_feedback) * 100,
            ),
          )
        : 0;

    return (
      <div className="space-y-3">
        {/* Top platform context pill */}
        <div className="inline-flex items-center gap-2 rounded-full bg-white/85 px-3 py-1 text-xs font-medium text-blue-900 shadow-xs ring-1 ring-white">
          <Building2 className="h-3.5 w-3.5 text-blue-700" />
          Platform Governance
        </div>

        {/* Large metric directly on sky canvas */}
        <div className="px-1">
          <div className="font-sans text-5xl font-medium leading-none tracking-tight text-blue-950 sm:text-6xl">
            {adminData.total_users.toLocaleString()}
          </div>
          <p className="mt-1 text-xs font-medium text-slate-700 sm:text-sm">
            Registered Platform Users
          </p>
          <p className="mt-0.5 text-xs text-slate-500">
            {adminData.total_citizens.toLocaleString()} citizens ·{" "}
            {adminData.total_admins.toLocaleString()} admins
          </p>
        </div>

        {/* Featured Yellow Activity Card */}
        <div className="rounded-3xl bg-yellow-300/95 p-4 shadow-[0_14px_32px_-14px_rgba(202,138,4,0.55)]">
          <div className="flex items-center justify-between gap-2">
            <span className="text-[11px] font-semibold uppercase tracking-wide text-slate-800">
              Feedback Activity
            </span>
            <span className="rounded-full bg-white/85 px-2 py-0.5 text-[11px] font-medium text-slate-800">
              {resolvedPct}% resolved
            </span>
          </div>
          <div className="mt-3 grid grid-cols-3 gap-2 text-slate-900">
            <div>
              <div className="font-sans text-2xl font-semibold leading-none tracking-tight">
                {adminData.total_feedback.toLocaleString()}
              </div>
              <p className="mt-1 text-[11px] text-slate-800">Total</p>
            </div>
            <div>
              <div className="font-sans text-2xl font-semibold leading-none tracking-tight">
                {adminData.resolved_feedback.toLocaleString()}
              </div>
              <p className="mt-1 text-[11px] text-slate-800">Resolved</p>
            </div>
            <div>
              <div className="font-sans text-2xl font-semibold leading-none tracking-tight">
                {adminData.pending_feedback.toLocaleString()}
              </div>
              <p className="mt-1 text-[11px] text-slate-800">Pending</p>
            </div>
          </div>
        </div>

        {/* Supporting metrics */}
        <div className="grid grid-cols-2 gap-2.5">
          <div className={`${cardSurface} p-3.5`}>
            <div className="flex items-center gap-1.5 text-xs text-slate-500">
              <Sparkles className="h-3.5 w-3.5 text-blue-600" />
              AI Analyzed
            </div>
            <div className="mt-1.5 font-sans text-2xl font-semibold tracking-tight text-blue-950">
              {adminData.analyzed_feedback.toLocaleString()}
            </div>
          </div>
          <div className={`${cardSurface} p-3.5`}>
            <div className="flex items-center gap-1.5 text-xs text-slate-500">
              <AlertTriangle className="h-3.5 w-3.5 text-rose-600" />
              High / Critical
            </div>
            <div className="mt-1.5 font-sans text-2xl font-semibold tracking-tight text-blue-950">
              {adminData.high_critical_feedback.toLocaleString()}
            </div>
          </div>
        </div>

        {/* Innovation Ecosystem */}
        <section className={`${cardSurface} p-3.5`}>
          <div className="flex items-center justify-between">
            <h2 className="font-serif text-base text-blue-950">
              Innovation Ecosystem
            </h2>
            <Link
              to="/analytics"
              className="inline-flex items-center gap-1 text-xs font-medium text-blue-700 hover:text-blue-900"
            >
              Analytics <ArrowRight className="h-3 w-3" />
            </Link>
          </div>
          <div className="mt-2.5 grid grid-cols-3 gap-2 text-center">
            <div className="rounded-2xl bg-blue-50/70 px-2 py-2">
              <div className="font-serif text-lg text-blue-950">
                {adminData.active_organizations.toLocaleString()}
              </div>
              <p className="text-[11px] text-slate-600">Partners</p>
            </div>
            <div className="rounded-2xl bg-blue-50/70 px-2 py-2">
              <div className="font-serif text-lg text-blue-950">
                {adminData.active_challenges.toLocaleString()}
              </div>
              <p className="text-[11px] text-slate-600">Challenges</p>
            </div>
            <div className="rounded-2xl bg-blue-50/70 px-2 py-2">
              <div className="font-serif text-lg text-blue-950">
                {adminData.active_projects.toLocaleString()}
              </div>
              <p className="text-[11px] text-slate-600">Projects</p>
            </div>
          </div>
        </section>
      </div>
    );
  }

  if (failed && !data) {
    return (
      <div className={`${cardSurface} p-5 text-center`}>
        <AlertCircle className="mx-auto h-6 w-6 text-rose-500" />
        <p className="mt-2 text-sm font-medium text-blue-950">
          Could not load community analytics
        </p>
        <p className="mt-1 text-xs text-slate-500">
          Please retry to fetch live database statistics.
        </p>
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="mt-3 inline-flex items-center gap-1.5 rounded-full bg-blue-600 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-blue-700"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Retry
          </button>
        )}
      </div>
    );
  }

  const rr = data?.community_response_rate;
  const act = data?.community_activity;
  const total = rr?.eligible_report_count ?? act?.reports ?? data?.stats?.total_feedback ?? 0;
  const resolved = rr?.resolved_count ?? act?.resolved ?? data?.stats?.resolved_count ?? 0;
  const activeCitizens = act?.citizens ?? data?.stats?.active_citizens ?? 0;
  const resolvedPct =
    total > 0
      ? Math.min(
          100,
          Math.max(
            0,
            typeof rr?.percentage === "number" && Number.isFinite(rr.percentage)
              ? rr.percentage
              : Math.round((resolved / total) * 1000) / 10,
          ),
        )
      : null;

  const types = data?.feedback_by_type ?? [];
  const visibleTypes = showAllTypes ? types : types.slice(0, 5);

  const cs = data?.community_sentiment;
  const analyzedCount = cs?.analyzed_count ?? 0;
  const eligibleCount = cs?.eligible_count ?? total;
  const coveragePct =
    typeof cs?.coverage_percentage === "number" && Number.isFinite(cs.coverage_percentage)
      ? cs.coverage_percentage
      : 0;
  const sentimentRows =
    analyzedCount > 0
      ? [
          { name: "Positive", value: cs?.positive ?? 0, color: "#34D399" },
          { name: "Neutral", value: cs?.neutral ?? 0, color: "#A78BFA" },
          { name: "Negative", value: cs?.negative ?? 0, color: "#FB7185" },
        ]
      : [];

  const topAreaName = data?.top_area?.name ?? data?.location_distribution?.[0]?.name ?? null;
  const topAreaCount = data?.top_area?.report_count ?? data?.location_distribution?.[0]?.value ?? 0;

  return (
    <div className="space-y-3">
      {/* Compact community context pill */}
      <div className="inline-flex items-center gap-2 rounded-full bg-white/85 px-3 py-1 text-xs font-medium text-blue-900 shadow-xs ring-1 ring-white">
        <MapPin className="h-3.5 w-3.5 text-blue-700" />
        {topAreaName
          ? `Top area: ${topAreaName}${topAreaCount > 0 ? ` (${topAreaCount})` : ""}`
          : "Community Overview"}
      </div>

      {/* Large statistic directly on sky canvas */}
      <div className="px-1">
        <div className="font-sans text-5xl font-medium leading-none tracking-tight text-blue-950 sm:text-6xl">
          {resolvedPct !== null ? `${resolvedPct}%` : "—"}
        </div>
        <p className="mt-1 text-xs font-medium text-slate-700 sm:text-sm">
          Community Response Rate
        </p>
        {resolvedPct !== null ? (
          <div className="mt-2.5 max-w-xs">
            <div className="h-1.5 overflow-hidden rounded-full bg-white/80">
              <div
                className="h-full rounded-full bg-blue-700 transition-[width] duration-700 motion-reduce:transition-none"
                style={{ width: `${resolvedPct}%` }}
              />
            </div>
            <p className="mt-1 text-[11px] text-slate-500">
              {resolved.toLocaleString()} of {total.toLocaleString()} eligible
              reports addressed
            </p>
          </div>
        ) : (
          <p className="mt-1.5 text-[11px] text-slate-500">
            No eligible public reports yet.
          </p>
        )}
      </div>

      {/* Featured Yellow Community Activity Card */}
      <div className="rounded-3xl bg-yellow-300/95 p-4 shadow-[0_14px_32px_-14px_rgba(202,138,4,0.55)]">
        <div className="flex items-center justify-between gap-2">
          <span className="text-[11px] font-semibold uppercase tracking-wide text-slate-800">
            Community Activity
          </span>
          <span className="inline-flex items-center gap-1 rounded-full bg-white/85 px-2 py-0.5 text-[11px] font-medium text-slate-800">
            <CheckCircle className="h-3 w-3 text-emerald-600" /> Live
          </span>
        </div>
        <div className="mt-3 grid grid-cols-3 gap-2 text-slate-900">
          <div>
            <div className="font-sans text-2xl font-semibold leading-none tracking-tight">
              {resolved.toLocaleString()}
            </div>
            <p className="mt-1 text-[11px] text-slate-800">Resolved</p>
          </div>
          <div>
            <div className="font-sans text-2xl font-semibold leading-none tracking-tight">
              {total.toLocaleString()}
            </div>
            <p className="mt-1 text-[11px] text-slate-800">Reports</p>
          </div>
          <div>
            <div className="font-sans text-2xl font-semibold leading-none tracking-tight">
              {activeCitizens.toLocaleString()}
            </div>
            <p className="mt-1 text-[11px] text-slate-800">Citizens</p>
          </div>
        </div>
      </div>

      {/* Feedback by type */}
      <section className={`${cardSurface} p-3.5`}>
        <div className="mb-2 flex items-center justify-between gap-2">
          <h2 className="flex items-center gap-2 font-serif text-base text-blue-950">
            <BarChart3 className="h-4 w-4 text-blue-600" /> Feedback by type
          </h2>
          {types.length > 5 && (
            <button
              type="button"
              onClick={() => setShowAllTypes((prev) => !prev)}
              className="text-[11px] font-medium text-blue-700 hover:text-blue-900"
            >
              {showAllTypes ? "Show less" : `View all (${types.length})`}
            </button>
          )}
        </div>
        {visibleTypes.length > 0 ? (
          <div className="flex flex-wrap gap-1.5">
            {visibleTypes.map((t) => (
              <span
                key={t.name}
                className="inline-flex items-center gap-1.5 rounded-full bg-blue-50/85 px-2.5 py-0.5 text-xs font-medium text-slate-700"
              >
                <span
                  className="h-2 w-2 rounded-full"
                  style={{ backgroundColor: t.color }}
                />
                {t.name}
                <span className="text-slate-500">{t.value}</span>
              </span>
            ))}
          </div>
        ) : (
          <p className="text-xs text-slate-500">No categorized public reports yet.</p>
        )}
      </section>

      {/* Community sentiment */}
      <section className={`${cardSurface} p-3.5`}>
        <h2 className="mb-2 flex items-center gap-2 font-serif text-base text-blue-950">
          <Smile className="h-4 w-4 text-blue-600" /> Community sentiment
        </h2>
        {analyzedCount > 0 ? (
          <>
            <div className="space-y-2">
              {sentimentRows.map((s) => (
                <div key={s.name} className="flex items-center gap-2.5">
                  <span className="w-16 shrink-0 text-xs text-slate-600">
                    {s.name}
                  </span>
                  <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-blue-100/70">
                    <div
                      className="h-full rounded-full transition-[width] duration-500 motion-reduce:transition-none"
                      style={{
                        width: `${Math.min(100, Math.max(0, s.value))}%`,
                        backgroundColor: s.color,
                      }}
                    />
                  </div>
                  <span className="w-10 text-right text-xs font-medium text-slate-700">
                    {s.value}%
                  </span>
                </div>
              ))}
            </div>
            <p className="mt-2.5 text-[11px] text-slate-500">
              Based on {analyzedCount.toLocaleString()} analyzed{" "}
              {analyzedCount === 1 ? "issue" : "issues"} out of{" "}
              {eligibleCount.toLocaleString()} eligible{" "}
              {eligibleCount === 1 ? "issue" : "issues"} ({coveragePct}% coverage).
            </p>
            {cs?.low_sample && (
              <p className="mt-1.5 rounded-xl bg-amber-50/90 px-2.5 py-1.5 text-[11px] text-amber-800">
                Limited data: sentiment is based on only{" "}
                {analyzedCount.toLocaleString()} analyzed{" "}
                {analyzedCount === 1 ? "report" : "reports"}.
              </p>
            )}
          </>
        ) : (
          <p className="text-xs text-slate-500">
            Not enough analyzed reports to calculate community sentiment.
          </p>
        )}
      </section>
    </div>
  );
}

