import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import {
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
  Compass,
  Users,
} from "lucide-react";
import api from "@/services/api";
import { useAuthStore } from "@/store/auth";
import {
  EmptyState,
  ErrorState,
  MetricCard,
  PageHeader,
  StatusBadge,
  fixoraCardClass,
  fixoraCardHoverClass,
  fixoraPrimaryBtnClass,
  fixoraSecondaryBtnClass,
} from "@/components/ui/FixoraUI";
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
      {/* A. Welcome Header */}
      <PageHeader
        eyebrow={todayLabel}
        title={`${getGreeting()}, ${firstName}.`}
        subtitle="Your civic overview — track your impact, recent activity, and local opportunities."
        actions={
          <>
            <button
              type="button"
              onClick={() => void fetchHome(true)}
              disabled={refreshing}
              className={fixoraSecondaryBtnClass}
            >
              <RefreshCw
                className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`}
              />
              Refresh
            </button>
            <Link
              to="/notifications"
              aria-label="Notifications"
              className="inline-flex h-9 w-9 items-center justify-center rounded-full border border-blue-200/80 bg-white/90 text-blue-900 shadow-2xs hover:bg-blue-50"
            >
              <Bell className="h-4 w-4" />
            </Link>
            <Link
              to="/settings/profile"
              className="inline-flex items-center gap-2 rounded-full border border-blue-200/80 bg-white/90 py-1 pl-1 pr-3 text-xs font-medium text-blue-950 shadow-2xs hover:bg-blue-50"
            >
              <span className="flex h-7 w-7 items-center justify-center rounded-full bg-blue-600 text-[11px] font-semibold text-white">
                {firstName.charAt(0).toUpperCase()}
              </span>
              <span className="hidden sm:inline">{user?.name || "Profile"}</span>
            </Link>
          </>
        }
      />

      {isAdmin && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-3xl border border-blue-200/80 bg-white/85 px-5 py-3 text-xs text-blue-950 shadow-2xs">
          <div className="flex items-center gap-2">
            <Shield className="h-4 w-4 text-blue-600" />
            <span>
              <strong>Platform Admin:</strong> Governance tools, group
              verifications, and AI analytics are available in the sidebar.
            </span>
          </div>
          <Link
            to="/analytics"
            className="font-semibold text-blue-700 hover:text-blue-900"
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
              className="h-28 animate-pulse rounded-3xl border border-white/70 bg-white/75"
            />
          ))}
        </div>
      ) : (
        <section
          aria-label="Personal overview"
          className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"
        >
          <Link to="/feedback" className="block h-full">
            <MetricCard
              label="Issues Reported"
              value={issuesReported.toLocaleString()}
              icon={MessageSquare}
              className={`${fixoraCardHoverClass} flex h-full flex-col justify-between`}
            />
          </Link>
          <Link to="/community-projects" className="block h-full">
            <MetricCard
              label="Projects Joined"
              value={projectsJoined.toLocaleString()}
              icon={FolderKanban}
              className={`${fixoraCardHoverClass} flex h-full flex-col justify-between`}
            />
          </Link>
          <Link to="/groups" className="block h-full">
            <MetricCard
              label="Communities Joined"
              value={communitiesJoined.toLocaleString()}
              icon={Users}
              className={`${fixoraCardHoverClass} flex h-full flex-col justify-between`}
            />
          </Link>
          <Link to="/volunteer" className="block h-full">
            <MetricCard
              label="Volunteer Hours"
              value={<span className="text-base font-semibold">Not yet tracked</span>}
              hint={`${contrib?.volunteer_applications ?? 0} application(s) submitted`}
              icon={Clock}
              accent="amber"
              className={`${fixoraCardHoverClass} flex h-full flex-col justify-between`}
            />
          </Link>
        </section>
      )}

      {/* C. Quick Actions (3 Clear Actions) */}
      <section aria-label="Quick actions" className="grid gap-3 sm:grid-cols-3">
        <Link
          to="/feedback"
          className="group flex items-center justify-between rounded-full bg-amber-300 px-5 py-3.5 text-sm font-semibold text-slate-900 shadow-sm transition hover:-translate-y-0.5 hover:bg-amber-200"
        >
          <span className="inline-flex items-center gap-2">
            <Plus className="h-4 w-4" />
            Report an Issue
          </span>
          <span className="grid h-7 w-7 place-items-center rounded-full bg-white transition-transform group-hover:translate-x-0.5">
            <ArrowRight className="h-3.5 w-3.5" />
          </span>
        </Link>

        <Link
          to="/groups"
          className={`${fixoraCardClass} ${fixoraCardHoverClass} flex items-center justify-between px-5 py-3.5 text-sm font-semibold text-blue-950`}
        >
          <span className="inline-flex items-center gap-2">
            <Users className="h-4 w-4 text-blue-600" />
            Create a Community
          </span>
          <ArrowRight className="h-4 w-4 text-blue-500" />
        </Link>

        <Link
          to="/community-projects"
          className={`${fixoraCardClass} ${fixoraCardHoverClass} flex items-center justify-between px-5 py-3.5 text-sm font-semibold text-blue-950`}
        >
          <span className="inline-flex items-center gap-2">
            <FolderKanban className="h-4 w-4 text-blue-600" />
            Start a Project
          </span>
          <ArrowRight className="h-4 w-4 text-blue-500" />
        </Link>
      </section>

      {loadFailed && !summary && !community && (
        <ErrorState
          message="Could not load workspace updates."
          onRetry={() => void fetchHome(false)}
        />
      )}

      {/* D & E: Recent Community Activity + Recommended Opportunities */}
      <div className="grid gap-6 lg:grid-cols-12">
        {/* D. Recent Community Activity (Max 5) */}
        <section className={`${fixoraCardClass} p-5 sm:p-6 lg:col-span-7`}>
          <div className="flex items-center justify-between border-b border-blue-100/80 pb-3">
            <div>
              <h2 className="font-serif text-2xl text-blue-950">
                Recent Community Activity
              </h2>
              <p className="text-xs text-slate-500">
                Latest public issues and community project updates.
              </p>
            </div>
            <Link
              to="/feedback"
              className="text-xs font-semibold text-blue-700 hover:text-blue-900"
            >
              View All →
            </Link>
          </div>

          {loading ? (
            <div className="mt-4 space-y-2.5">
              {[1, 2, 3].map((i) => (
                <div
                  key={i}
                  className="h-14 animate-pulse rounded-2xl bg-blue-50/70"
                />
              ))}
            </div>
          ) : activityFeed.length > 0 ? (
            <div className="mt-3 divide-y divide-blue-100/60">
              {activityFeed.map((item) => (
                <Link
                  key={item.key}
                  to={item.href}
                  className="flex items-center justify-between gap-3 rounded-2xl px-2 py-3 transition-colors hover:bg-blue-50/60"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-blue-950">
                      {item.title}
                    </p>
                    <p className="mt-0.5 truncate text-xs text-slate-500">
                      {item.subtitle}
                    </p>
                  </div>
                  {item.badge && <StatusBadge status={item.badge} />}
                </Link>
              ))}
            </div>
          ) : (
            <div className="pt-4">
              <EmptyState
                title="No recent community activity yet"
                description="Report an issue or start a project to kick things off."
              />
            </div>
          )}
        </section>

        {/* E. Recommended Opportunities */}
        <section className="space-y-4 lg:col-span-5">
          {/* Recommended Communities */}
          <div className={`${fixoraCardClass} p-5`}>
            <div className="flex items-center justify-between">
              <h2 className="flex items-center gap-2 font-serif text-xl text-blue-950">
                <Compass className="h-4 w-4 text-blue-600" />
                Recommended Communities
              </h2>
              <Link
                to="/groups"
                className="text-xs font-semibold text-blue-700 hover:text-blue-900"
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
                    className="block rounded-2xl border border-blue-100/80 bg-blue-50/45 px-3.5 py-2.5 transition-colors hover:border-blue-300 hover:bg-blue-50"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="truncate text-sm font-medium text-blue-950">
                        {g.name}
                      </span>
                      <span className="shrink-0 text-[11px] text-slate-500">
                        {g.member_count} members
                      </span>
                    </div>
                    <p className="mt-0.5 flex items-center gap-1 text-[11px] text-slate-500">
                      <MapPin className="h-3 w-3 text-blue-600" />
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
          <div className={`${fixoraCardClass} p-5`}>
            <div className="flex items-center justify-between">
              <h2 className="flex items-center gap-2 font-serif text-xl text-blue-950">
                <HandHelping className="h-4 w-4 text-blue-600" />
                Volunteer Opportunities
              </h2>
              <Link
                to="/volunteer"
                className="text-xs font-semibold text-blue-700 hover:text-blue-900"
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
                    className="block rounded-2xl border border-blue-100/80 bg-blue-50/45 px-3.5 py-2.5 transition-colors hover:border-blue-300 hover:bg-blue-50"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="truncate text-sm font-medium text-blue-950">
                        {p.title}
                      </span>
                      <span className="shrink-0 rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-medium text-amber-800">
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
