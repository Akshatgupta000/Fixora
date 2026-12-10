import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import {
  AlertCircle,
  ArrowRight,
  Bell,
  Clock,
  FolderKanban,
  HandHelping,
  MapPin,
  MessageSquare,
  Plus,
  RefreshCw,
  Shield,
  Sparkles,
  Users,
} from "lucide-react";
import api from "@/services/api";
import { useAuthStore } from "@/store/auth";
import type { CommunityHomeResponse, DashboardSummary } from "./dashboard/types";

function getGreeting(): string {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning";
  if (hour < 17) return "Good afternoon";
  return "Good evening";
}

interface ActivityEntry {
  key: string;
  kind: "issue" | "project";
  title: string;
  subtitle: string;
  href: string;
  dateIso: string;
  badge?: string;
}

export default function DashboardPage() {
  const { user } = useAuthStore();
  const isAdmin = user?.role === "admin";
  const firstName = (user?.name || "Neighbour").trim().split(/\s+/)[0];
  const todayLabel = new Intl.DateTimeFormat("en-US", {
    weekday: "long",
    month: "short",
    day: "numeric",
  }).format(new Date());

  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [community, setCommunity] = useState<CommunityHomeResponse | null>(
    null,
  );
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [loadFailed, setLoadFailed] = useState(false);
  const isMounted = useRef(true);

  const fetchHome = useCallback(async (silent = false) => {
    if (silent) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }

    try {
      const [sumRes, comRes] = await Promise.allSettled([
        api.get<DashboardSummary>("/api/v1/dashboard/summary"),
        api.get<CommunityHomeResponse>("/api/v1/community/home"),
      ]);

      if (!isMounted.current) return;

      let anyFailed = false;
      if (sumRes.status === "fulfilled") {
        setSummary(sumRes.value.data);
      } else {
        setSummary(null);
        anyFailed = true;
      }

      if (comRes.status === "fulfilled") {
        setCommunity(comRes.value.data);
      } else {
        setCommunity(null);
        anyFailed = true;
      }

      setLoadFailed(anyFailed);
      if (anyFailed && !silent) {
        toast.error("Some home workspace data could not be loaded.");
      }
    } finally {
      if (isMounted.current) {
        setLoading(false);
        setRefreshing(false);
      }
    }
  }, []);

  useEffect(() => {
    isMounted.current = true;
    void fetchHome(false);
    return () => {
      isMounted.current = false;
    };
  }, [fetchHome]);

  const contrib = community?.my_contributions;
  const issuesReported = contrib?.issues_reported ?? 0;
  const projectsJoined = contrib?.projects_joined ?? 0;
  const communitiesJoined =
    contrib?.communities_joined ?? community?.my_communities?.length ?? 0;

  // Combine up to 5 recent relevant activities (issues + project updates)
  const activityFeed: ActivityEntry[] = [
    ...(summary?.recent_feedback ?? []).map((fb) => ({
      key: `issue-${fb.id}`,
      kind: "issue" as const,
      title: fb.title,
      subtitle: `${fb.department || "Community"} · ${fb.user?.name || "Citizen"}`,
      href: `/feedback/${fb.id}`,
      dateIso: fb.created_at || "",
      badge: fb.status,
    })),
    ...(community?.recent_activity ?? []).map((act) => ({
      key: `proj-${act.id}`,
      kind: "project" as const,
      title: act.title,
      subtitle: `${act.project_title} · ${act.author_name}`,
      href: `/community-projects/${act.project_id}`,
      dateIso: act.created_at || "",
      badge: "Project Update",
    })),
  ]
    .sort((a, b) => (b.dateIso || "").localeCompare(a.dateIso || ""))
    .slice(0, 5);

  const recommendedGroups = (community?.recommended_groups ?? []).slice(0, 3);
  const volunteerOpps = (community?.volunteer_opportunities ?? []).slice(0, 3);

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:px-6 lg:px-8">
      {/* A. Compact Welcome Header */}
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200/80 pb-5">
        <div>
          <p className="text-xs font-medium text-slate-500">{todayLabel}</p>
          <h1 className="mt-1 font-serif text-3xl text-slate-900 sm:text-4xl">
            {getGreeting()}, {firstName}.
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Your civic overview — track your impact, recent activity, and local
            opportunities.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={() => void fetchHome(true)}
            disabled={refreshing}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-700 shadow-2xs hover:bg-slate-50 disabled:opacity-60"
          >
            <RefreshCw
              className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`}
            />
            Refresh
          </button>

          <Link
            to="/notifications"
            aria-label="Notifications"
            className="inline-flex h-9 w-9 items-center justify-center rounded-xl border border-slate-200 bg-white text-slate-600 shadow-2xs hover:bg-slate-50 hover:text-slate-900"
          >
            <Bell className="h-4 w-4" />
          </Link>

          <Link
            to="/settings/profile"
            className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 shadow-2xs hover:bg-slate-50"
          >
            <span className="flex h-6 w-6 items-center justify-center rounded-full bg-violet-600 text-[11px] font-semibold text-white">
              {firstName.charAt(0).toUpperCase()}
            </span>
            <span className="hidden sm:inline">{user?.name || "Profile"}</span>
          </Link>
        </div>
      </header>

      {isAdmin && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-violet-200 bg-violet-50/70 px-4 py-3 text-xs text-violet-950">
          <div className="flex items-center gap-2">
            <Shield className="h-4 w-4 text-violet-700" />
            <span>
              <strong>Platform Admin:</strong> Governance tools, group
              verifications, and AI analytics are available in the sidebar.
            </span>
          </div>
          <Link
            to="/analytics"
            className="font-semibold text-violet-700 hover:text-violet-900"
          >
            Open Admin AI Analytics →
          </Link>
        </div>
      )}

      {/* B. Personal Overview (4 Compact Metric Cards) */}
      {loading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <div
              key={i}
              className="h-24 animate-pulse rounded-2xl border border-slate-200 bg-white"
            />
          ))}
        </div>
      ) : (
        <section aria-label="Personal overview" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Link
            to="/feedback"
            className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-2xs transition-colors hover:border-violet-300"
          >
            <div className="flex items-center justify-between text-xs text-slate-500">
              <span>Issues Reported</span>
              <MessageSquare className="h-4 w-4 text-violet-600" />
            </div>
            <p className="mt-2 text-2xl font-semibold text-slate-900">
              {issuesReported.toLocaleString()}
            </p>
          </Link>

          <Link
            to="/community-projects"
            className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-2xs transition-colors hover:border-violet-300"
          >
            <div className="flex items-center justify-between text-xs text-slate-500">
              <span>Projects Joined</span>
              <FolderKanban className="h-4 w-4 text-violet-600" />
            </div>
            <p className="mt-2 text-2xl font-semibold text-slate-900">
              {projectsJoined.toLocaleString()}
            </p>
          </Link>

          <Link
            to="/groups"
            className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-2xs transition-colors hover:border-violet-300"
          >
            <div className="flex items-center justify-between text-xs text-slate-500">
              <span>Communities Joined</span>
              <Users className="h-4 w-4 text-violet-600" />
            </div>
            <p className="mt-2 text-2xl font-semibold text-slate-900">
              {communitiesJoined.toLocaleString()}
            </p>
          </Link>

          <Link
            to="/volunteer"
            className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-2xs transition-colors hover:border-violet-300"
          >
            <div className="flex items-center justify-between text-xs text-slate-500">
              <span>Volunteer Hours</span>
              <Clock className="h-4 w-4 text-amber-600" />
            </div>
            <p className="mt-2 text-sm font-semibold text-slate-800">
              Not yet tracked
            </p>
            <p className="mt-0.5 text-[11px] text-slate-500">
              {contrib?.volunteer_applications ?? 0} application(s) submitted
            </p>
          </Link>
        </section>
      )}

      {/* C. Quick Actions (3 Prominent Actions) */}
      <section aria-label="Quick actions" className="grid gap-3 sm:grid-cols-3">
        <Link
          to="/feedback"
          className="flex items-center justify-between rounded-2xl bg-yellow-300/95 px-4 py-3.5 text-sm font-semibold text-slate-900 shadow-xs transition-colors hover:bg-yellow-300"
        >
          <span className="inline-flex items-center gap-2">
            <Plus className="h-4 w-4" />
            Report an Issue
          </span>
          <ArrowRight className="h-4 w-4" />
        </Link>

        <Link
          to="/groups"
          className="flex items-center justify-between rounded-2xl border border-slate-200/80 bg-white px-4 py-3.5 text-sm font-semibold text-slate-900 shadow-2xs transition-colors hover:border-violet-300 hover:bg-violet-50/40"
        >
          <span className="inline-flex items-center gap-2">
            <Users className="h-4 w-4 text-violet-600" />
            Create a Community
          </span>
          <ArrowRight className="h-4 w-4 text-slate-400" />
        </Link>

        <Link
          to="/community-projects"
          className="flex items-center justify-between rounded-2xl border border-slate-200/80 bg-white px-4 py-3.5 text-sm font-semibold text-slate-900 shadow-2xs transition-colors hover:border-violet-300 hover:bg-violet-50/40"
        >
          <span className="inline-flex items-center gap-2">
            <FolderKanban className="h-4 w-4 text-violet-600" />
            Start a Project
          </span>
          <ArrowRight className="h-4 w-4 text-slate-400" />
        </Link>
      </section>

      {loadFailed && !summary && !community && (
        <div className="flex items-center justify-between rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800">
          <span className="inline-flex items-center gap-2">
            <AlertCircle className="h-4 w-4" />
            Could not load workspace updates.
          </span>
          <button
            type="button"
            onClick={() => void fetchHome(false)}
            className="font-semibold underline"
          >
            Retry
          </button>
        </div>
      )}

      {/* D & E: Recent Community Activity + Recommended Opportunities */}
      <div className="grid gap-6 lg:grid-cols-12">
        {/* D. Recent Community Activity (Max 5) */}
        <section className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-2xs lg:col-span-7">
          <div className="flex items-center justify-between border-b border-slate-100 pb-3">
            <div>
              <h2 className="font-serif text-2xl text-slate-900">
                Recent Community Activity
              </h2>
              <p className="text-xs text-slate-500">
                Latest public issues and community project updates.
              </p>
            </div>
            <Link
              to="/feedback"
              className="text-xs font-semibold text-violet-700 hover:text-violet-900"
            >
              View All →
            </Link>
          </div>

          {loading ? (
            <div className="mt-4 space-y-2.5">
              {[1, 2, 3].map((i) => (
                <div
                  key={i}
                  className="h-14 animate-pulse rounded-xl bg-slate-100"
                />
              ))}
            </div>
          ) : activityFeed.length > 0 ? (
            <div className="mt-3 divide-y divide-slate-100">
              {activityFeed.map((item) => (
                <Link
                  key={item.key}
                  to={item.href}
                  className="flex items-center justify-between gap-3 py-3 transition-colors hover:bg-slate-50/70"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-slate-900">
                      {item.title}
                    </p>
                    <p className="mt-0.5 truncate text-xs text-slate-500">
                      {item.subtitle}
                    </p>
                  </div>
                  {item.badge && (
                    <span className="shrink-0 rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-medium text-slate-700">
                      {item.badge}
                    </span>
                  )}
                </Link>
              ))}
            </div>
          ) : (
            <div className="py-8 text-center">
              <p className="text-sm font-medium text-slate-700">
                No recent community activity yet.
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Report an issue or start a project to kick things off.
              </p>
            </div>
          )}
        </section>

        {/* E. Recommended Opportunities */}
        <section className="space-y-4 lg:col-span-5">
          {/* Recommended Communities */}
          <div className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-2xs">
            <div className="flex items-center justify-between">
              <h2 className="flex items-center gap-2 font-serif text-xl text-slate-900">
                <Sparkles className="h-4 w-4 text-violet-600" />
                Recommended Communities
              </h2>
              <Link
                to="/groups"
                className="text-xs font-medium text-violet-700 hover:text-violet-900"
              >
                Explore →
              </Link>
            </div>

            {recommendedGroups.length > 0 ? (
              <div className="mt-3 space-y-2">
                {recommendedGroups.map((g) => (
                  <Link
                    key={g.id}
                    to={`/groups/${g.id}`}
                    className="block rounded-xl border border-slate-100 bg-slate-50/70 px-3.5 py-2.5 transition-colors hover:border-violet-200 hover:bg-violet-50/40"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="truncate text-sm font-medium text-slate-900">
                        {g.name}
                      </span>
                      <span className="shrink-0 text-[11px] text-slate-500">
                        {g.member_count} members
                      </span>
                    </div>
                    <p className="mt-0.5 flex items-center gap-1 text-[11px] text-slate-500">
                      <MapPin className="h-3 w-3" />
                      {g.location || g.category}
                    </p>
                  </Link>
                ))}
              </div>
            ) : (
              <p className="mt-3 text-xs text-slate-500">
                No community recommendations yet.
              </p>
            )}
          </div>

          {/* Projects Accepting Volunteers */}
          <div className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-2xs">
            <div className="flex items-center justify-between">
              <h2 className="flex items-center gap-2 font-serif text-xl text-slate-900">
                <HandHelping className="h-4 w-4 text-violet-600" />
                Volunteer Opportunities
              </h2>
              <Link
                to="/volunteer"
                className="text-xs font-medium text-violet-700 hover:text-violet-900"
              >
                View all →
              </Link>
            </div>

            {volunteerOpps.length > 0 ? (
              <div className="mt-3 space-y-2">
                {volunteerOpps.map((p) => (
                  <Link
                    key={p.id}
                    to={`/community-projects/${p.id}`}
                    className="block rounded-xl border border-slate-100 bg-slate-50/70 px-3.5 py-2.5 transition-colors hover:border-violet-200 hover:bg-violet-50/40"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="truncate text-sm font-medium text-slate-900">
                        {p.title}
                      </span>
                      <span className="shrink-0 rounded-full bg-violet-100 px-2 py-0.5 text-[11px] font-medium text-violet-800">
                        {p.required_volunteers} needed
                      </span>
                    </div>
                    <p className="mt-0.5 text-[11px] text-slate-500">
                      {p.location || p.category || "Open to volunteers"}
                    </p>
                  </Link>
                ))}
              </div>
            ) : (
              <p className="mt-3 text-xs text-slate-500">
                No open volunteer opportunities right now.
              </p>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
