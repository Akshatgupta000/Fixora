import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertCircle,
  ArrowRight,
  Award,
  BarChart3,
  Clock,
  FolderKanban,
  HandHelping,
  MapPin,
  MessageSquare,
  RefreshCw,
  Users,
} from "lucide-react";
import api from "@/services/api";
import { useAuthStore } from "@/store/auth";
import {
  MetricCard,
  PageHeader,
  StatusBadge,
  fixoraCardClass,
  fixoraSecondaryBtnClass,
} from "@/components/ui/FixoraUI";
import CivicMetrics from "./dashboard/CivicMetrics";
import type {
  AdminDashboardSummary,
  CommunityHomeResponse,
  DashboardSummary,
} from "./dashboard/types";

interface CommunityProfileResponse {
  volunteer_applications?: Array<{
    id: number;
    project_id: number;
    project_title: string;
    status: string;
    created_at: string | null;
  }>;
  resource_contributions?: Array<{
    id: number;
    project_title: string;
    resource_name: string;
    quantity: number;
    status: string;
  }>;
}

export default function CommunityAnalyticsPage() {
  const { user } = useAuthStore();
  const isAdmin = user?.role === "admin";

  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [adminSummary, setAdminSummary] =
    useState<AdminDashboardSummary | null>(null);
  const [community, setCommunity] = useState<CommunityHomeResponse | null>(
    null,
  );
  const [profile, setProfile] = useState<CommunityProfileResponse | null>(null);
  const [projectsList, setProjectsList] = useState<
    Array<{ id: number; status: string }>
  >([]);
  const [summaryFailed, setSummaryFailed] = useState(false);
  const [loading, setLoading] = useState(true);
  const [daysFilter, setDaysFilter] = useState<string>("all");

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    try {
      const summaryUrl =
        daysFilter === "all"
          ? "/api/v1/dashboard/summary"
          : `/api/v1/dashboard/summary?days=${daysFilter}`;

      const reqs: Promise<unknown>[] = [
        api
          .get<DashboardSummary>(summaryUrl)
          .then((r) => {
            setSummary(r.data);
            setSummaryFailed(false);
          })
          .catch(() => {
            setSummary(null);
            setSummaryFailed(true);
          }),
        api
          .get<CommunityHomeResponse>("/api/v1/community/home")
          .then((r) => setCommunity(r.data))
          .catch(() => setCommunity(null)),
        api
          .get<CommunityProfileResponse>("/api/v1/profile/community")
          .then((r) => setProfile(r.data))
          .catch(() => setProfile(null)),
        api
          .get<Array<{ id: number; status: string }>>(
            "/api/v1/projects/discover?page_size=100",
          )
          .then((r) => setProjectsList(Array.isArray(r.data) ? r.data : []))
          .catch(() => setProjectsList([])),
      ];

      if (isAdmin) {
        reqs.push(
          api
            .get<AdminDashboardSummary>("/api/v1/dashboard/admin-summary")
            .then((r) => setAdminSummary(r.data))
            .catch(() => setAdminSummary(null)),
        );
      }

      await Promise.all(reqs);
    } finally {
      setLoading(false);
    }
  }, [daysFilter, isAdmin]);

  useEffect(() => {
    void loadAnalytics();
  }, [loadAnalytics]);

  const contrib = community?.my_contributions;
  const myGroupsCount =
    contrib?.communities_joined ?? community?.my_communities?.length ?? 0;
  const issuesSupportedCount = contrib?.issues_supported ?? 0;
  const activeProjects = community?.active_projects ?? [];
  const needingResources = community?.projects_needing_resources ?? [];
  const volunteerApps = profile?.volunteer_applications ?? [];
  const resourceContribs = profile?.resource_contributions ?? [];
  const confirmedResourcesCount =
    contrib?.confirmed_resource_contributions ??
    resourceContribs.filter((c) => c.status === "confirmed").length;
  const activeProjectStatuses = new Set([
    "open_for_volunteers",
    "in_progress",
    "planning",
    "active",
  ]);
  const activeProjectsCount =
    projectsList.length > 0
      ? projectsList.filter((p) =>
          activeProjectStatuses.has((p.status || "").toLowerCase()),
        ).length
      : activeProjects.length;
  const completedProjectsCount =
    projectsList.length > 0
      ? projectsList.filter(
          (p) => (p.status || "").toLowerCase() === "completed",
        ).length
      : activeProjects.filter((p) => p.status === "completed").length;
  const timeframeLabel =
    daysFilter === "all"
      ? "All Time"
      : daysFilter === "30"
        ? "Last 30 Days"
        : "Last 7 Days";

  const eligibleTotal =
    summary?.community_response_rate?.eligible_report_count ??
    summary?.stats?.total_feedback ??
    0;
  const resolvedTotal =
    summary?.community_response_rate?.resolved_count ??
    summary?.stats?.resolved_count ??
    0;
  const openTotal = Math.max(0, eligibleTotal - resolvedTotal);

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6 lg:px-8">
      <PageHeader
        eyebrow={
          <>
            <BarChart3 className="h-3.5 w-3.5 text-blue-600" />
            Civic Analytics & Impact
          </>
        }
        title="Your Impact & Community Insights"
        subtitle="Personal participation records alongside live, database-backed public community metrics."
        actions={
          <>
            <select
              aria-label="Community insights timeframe"
              value={daysFilter}
              onChange={(e) => setDaysFilter(e.target.value)}
              className="rounded-full border border-blue-200/80 bg-white/90 px-3.5 py-2 text-xs font-medium text-blue-950 shadow-2xs focus:border-blue-500 focus:outline-none"
            >
              <option value="all">All Time (Public Scope)</option>
              <option value="30">Last 30 Days</option>
              <option value="7">Last 7 Days</option>
            </select>

            <button
              type="button"
              onClick={() => void loadAnalytics()}
              disabled={loading}
              className={fixoraSecondaryBtnClass}
            >
              <RefreshCw
                className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`}
              />
              Refresh
            </button>

            {isAdmin && (
              <Link
                to="/analytics"
                className="inline-flex items-center gap-1.5 rounded-full bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
              >
                Admin AI Analytics <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            )}
          </>
        }
      />

      {/* Section 1: My Impact (Personal) */}
      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="font-serif text-2xl text-slate-900">
              My Impact{" "}
              <span className="ml-1 rounded-full bg-slate-100 px-2 py-0.5 font-sans text-[11px] font-medium text-slate-600">
                All Time
              </span>
            </h2>
            <p className="text-xs text-slate-500">
              Your individual civic contributions across Fixora (not affected by
              community timeframe filter).
            </p>
          </div>
          <Link
            to="/settings/profile"
            className="text-xs font-medium text-violet-700 hover:text-violet-900"
          >
            View profile →
          </Link>
        </div>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
          <div className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-xs">
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <MessageSquare className="h-3.5 w-3.5 text-violet-600" />
              Issues Reported
            </div>
            <p className="mt-2 text-2xl font-semibold text-slate-900">
              {(contrib?.issues_reported ?? 0).toLocaleString()}
            </p>
            <p className="mt-0.5 text-[11px] text-slate-500">
              {issuesSupportedCount.toLocaleString()} supported
            </p>
          </div>

          <div className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-xs">
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <Users className="h-3.5 w-3.5 text-violet-600" />
              Communities Joined
            </div>
            <p className="mt-2 text-2xl font-semibold text-slate-900">
              {myGroupsCount.toLocaleString()}
            </p>
          </div>

          <div className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-xs">
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <FolderKanban className="h-3.5 w-3.5 text-violet-600" />
              Projects Joined
            </div>
            <p className="mt-2 text-2xl font-semibold text-slate-900">
              {(contrib?.projects_joined ?? 0).toLocaleString()}
            </p>
          </div>

          <div className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-xs">
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <HandHelping className="h-3.5 w-3.5 text-violet-600" />
              Volunteer Apps
            </div>
            <p className="mt-2 text-2xl font-semibold text-slate-900">
              {(contrib?.volunteer_applications ?? 0).toLocaleString()}
            </p>
          </div>

          <div className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-xs">
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <Award className="h-3.5 w-3.5 text-emerald-600" />
              Resources Pledged
            </div>
            <p className="mt-2 text-2xl font-semibold text-slate-900">
              {(contrib?.resource_contributions ?? 0).toLocaleString()}
            </p>
          </div>

          <div className="rounded-2xl border border-amber-200/80 bg-amber-50/60 p-4 shadow-xs">
            <div className="flex items-center gap-2 text-xs text-amber-800">
              <Clock className="h-3.5 w-3.5 text-amber-700" />
              Confirmed Hours
            </div>
            <p className="mt-2 text-sm font-semibold text-slate-900">
              Not yet tracked
            </p>
            <p className="mt-0.5 text-[11px] text-slate-600">
              Verified time-logs unavailable
            </p>
          </div>
        </div>
      </section>

      {/* Section 2: Community Insights + Participation Trends & Impact Overview */}
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Community Insights (reuses CivicMetrics & /api/v1/dashboard/summary) */}
        <section className="space-y-3 lg:col-span-5">
          <div>
            <h2 className="font-serif text-2xl text-slate-900">
              Community Insights{" "}
              <span className="ml-1 rounded-full bg-violet-50 px-2 py-0.5 font-sans text-[11px] font-medium text-violet-700">
                {timeframeLabel}
              </span>
            </h2>
            <p className="text-xs text-slate-500">
              Public community-wide metrics (excludes private & rejected
              reports).
            </p>
          </div>

          <div className="rounded-3xl border border-slate-200/80 bg-gradient-to-b from-[#EFF6FF] to-[#F8FAFC] p-4 shadow-xs">
            {loading && !summary ? (
              <div className="space-y-3 p-2">
                <div className="h-6 w-40 animate-pulse rounded-full bg-white/80" />
                <div className="h-14 w-32 animate-pulse rounded-2xl bg-white/80" />
                <div className="h-24 w-full animate-pulse rounded-2xl bg-white/80" />
              </div>
            ) : (
              <CivicMetrics
                data={summary}
                adminData={adminSummary}
                isAdmin={isAdmin}
                failed={summaryFailed}
                onRetry={() => void loadAnalytics()}
              />
            )}
          </div>

          {/* Issue Status & Top Reported Areas */}
          <div className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-xs">
            <h3 className="font-serif text-lg text-slate-900">
              Issue Status & Top Areas
            </h3>
            <div className="mt-3 grid grid-cols-2 gap-2.5">
              <div className="rounded-xl bg-emerald-50/70 p-3">
                <p className="text-[11px] font-medium text-emerald-800">
                  Addressed / Resolved
                </p>
                <p className="mt-1 text-xl font-semibold text-emerald-950">
                  {resolvedTotal.toLocaleString()}
                </p>
              </div>
              <div className="rounded-xl bg-amber-50/70 p-3">
                <p className="text-[11px] font-medium text-amber-800">
                  Active / Open
                </p>
                <p className="mt-1 text-xl font-semibold text-amber-950">
                  {openTotal.toLocaleString()}
                </p>
              </div>
            </div>

            {(summary?.location_distribution?.length ?? 0) > 0 ? (
              <div className="mt-4 space-y-2">
                <p className="text-xs font-medium text-slate-600">
                  Top Reported Localities
                </p>
                {summary?.location_distribution.map((loc) => (
                  <div
                    key={loc.name}
                    className="flex items-center justify-between rounded-xl bg-slate-50 px-3 py-2 text-xs"
                  >
                    <span className="inline-flex items-center gap-1.5 font-medium text-slate-800">
                      <MapPin className="h-3.5 w-3.5 text-violet-600" />
                      {loc.name}
                    </span>
                    <span className="text-slate-600">
                      {loc.value} {loc.value === 1 ? "report" : "reports"}
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="mt-3 text-xs text-slate-500">
                No locality data recorded for this scope.
              </p>
            )}
          </div>
        </section>

        {/* Right 7 cols: Participation Trends + Impact Overview */}
        <div className="space-y-6 lg:col-span-7">
          {/* Participation Trends */}
          <section className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-xs">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="flex items-center gap-2 font-serif text-2xl text-slate-900">
                  <Activity className="h-5 w-5 text-violet-600" />
                  Participation Trends
                </h2>
                <p className="text-xs text-slate-500">
                  Your recent project roles, volunteer applications, and active
                  community projects.
                </p>
              </div>
              <Link
                to="/volunteer"
                className="text-xs font-medium text-violet-700 hover:text-violet-900"
              >
                Volunteer hub →
              </Link>
            </div>

            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              <div className="rounded-xl border border-slate-100 bg-slate-50/70 p-4">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-600">
                  My Recent Projects
                </h3>
                {(contrib?.recent_projects?.length ?? 0) > 0 ? (
                  <div className="mt-2.5 space-y-2">
                    {contrib?.recent_projects.map((p) => (
                      <Link
                        key={p.id}
                        to={`/community-projects/${p.id}`}
                        className="flex items-center justify-between rounded-lg bg-white px-3 py-2 text-xs shadow-2xs hover:bg-violet-50/50"
                      >
                        <span className="truncate font-medium text-slate-800">
                          {p.title}
                        </span>
                        <span className="ml-2 shrink-0 rounded-full bg-violet-50 px-2 py-0.5 text-[11px] capitalize text-violet-700">
                          {p.my_role}
                        </span>
                      </Link>
                    ))}
                  </div>
                ) : (
                  <p className="mt-2 text-xs text-slate-500">
                    You have not joined any projects yet.
                  </p>
                )}
              </div>

              <div className="rounded-xl border border-slate-100 bg-slate-50/70 p-4">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-600">
                  Volunteer Applications ({volunteerApps.length})
                </h3>
                {volunteerApps.length > 0 ? (
                  <div className="mt-2.5 space-y-2">
                    {volunteerApps.slice(0, 4).map((app) => (
                      <Link
                        key={app.id}
                        to={`/community-projects/${app.project_id}`}
                        className="flex items-center justify-between rounded-lg bg-white px-3 py-2 text-xs shadow-2xs hover:bg-violet-50/50"
                      >
                        <span className="truncate font-medium text-slate-800">
                          {app.project_title}
                        </span>
                        <span className="ml-2 shrink-0 rounded-full bg-slate-100 px-2 py-0.5 text-[11px] capitalize text-slate-700">
                          {app.status}
                        </span>
                      </Link>
                    ))}
                  </div>
                ) : (
                  <p className="mt-2 text-xs text-slate-500">
                    No volunteer applications submitted yet.
                  </p>
                )}
              </div>
            </div>
          </section>

          {/* Impact Overview */}
          <section className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-xs">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="font-serif text-2xl text-slate-900">
                  Impact Overview
                </h2>
                <p className="text-xs text-slate-500">
                  Distinguishes confirmed contributions from outstanding
                  project needs.
                </p>
              </div>
              <Link
                to="/community-projects"
                className="text-xs font-medium text-violet-700 hover:text-violet-900"
              >
                All projects →
              </Link>
            </div>

            <div className="mt-4 grid gap-3 sm:grid-cols-3">
              <div className="rounded-xl bg-slate-50 p-3.5">
                <p className="text-xs text-slate-500">Active Projects</p>
                <p className="mt-1 text-2xl font-semibold text-slate-900">
                  {activeProjectsCount.toLocaleString()}
                </p>
              </div>
              <div className="rounded-xl bg-emerald-50/70 p-3.5">
                <p className="text-xs text-emerald-800">Completed Projects</p>
                <p className="mt-1 text-2xl font-semibold text-emerald-950">
                  {completedProjectsCount.toLocaleString()}
                </p>
              </div>
              <div className="rounded-xl bg-violet-50/70 p-3.5">
                <p className="text-xs text-violet-800">
                  My Confirmed Resources
                </p>
                <p className="mt-1 text-2xl font-semibold text-violet-950">
                  {confirmedResourcesCount.toLocaleString()}
                </p>
              </div>
            </div>

            <div className="mt-4">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-600">
                Projects Needing Verified Resources
              </h3>
              {needingResources.length > 0 ? (
                <div className="mt-2 space-y-2">
                  {needingResources.slice(0, 4).map((item) => (
                    <Link
                      key={item.requirement_id}
                      to={`/community-projects/${item.project_id}`}
                      className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50/60 px-3.5 py-2.5 text-xs hover:border-violet-200 hover:bg-violet-50/30"
                    >
                      <div>
                        <p className="font-medium text-slate-900">
                          {item.resource_name}
                        </p>
                        <p className="text-[11px] text-slate-500">
                          {item.project_title}
                        </p>
                      </div>
                      <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-medium text-amber-900">
                        {item.remaining} {item.unit || "needed"}
                      </span>
                    </Link>
                  ))}
                </div>
              ) : (
                <div className="mt-2 flex items-center gap-2 rounded-xl bg-slate-50 px-3.5 py-3 text-xs text-slate-500">
                  <AlertCircle className="h-4 w-4 text-slate-400" />
                  No outstanding resource requirements at the moment.
                </div>
              )}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}

