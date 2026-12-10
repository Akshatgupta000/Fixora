import { Link } from "react-router-dom";
import {
  Activity,
  Award,
  FolderKanban,
  HandHelping,
  MapPin,
  Package,
  RefreshCw,
  Sparkles,
  Users,
} from "lucide-react";
import { cardSurface, type CommunityHomeResponse } from "./types";

interface Props {
  community: CommunityHomeResponse | null;
  failed: boolean;
  onRetry: () => void;
}

export default function CommunityHubSections({
  community,
  failed,
  onRetry,
}: Props) {
  if (failed && !community) {
    return (
      <section className={`${cardSurface} p-6 text-center`}>
        <p className="font-serif text-xl text-blue-950">
          Could not load community hub.
        </p>
        <p className="mt-1 text-xs text-slate-600">
          Your core dashboard metrics are still available above.
        </p>
        <button
          type="button"
          onClick={onRetry}
          className="mt-3 inline-flex items-center gap-1.5 rounded-full bg-blue-700 px-4 py-1.5 text-xs font-medium text-white hover:bg-blue-800"
        >
          <RefreshCw className="h-3.5 w-3.5" /> Retry
        </button>
      </section>
    );
  }

  if (!community) return null;

  return (
    <div className="space-y-4">
      {/* 1. Recommended Communities (clearly distinguished from all communities) */}
      <section className={`${cardSurface} p-4`}>
        <div className="flex items-center justify-between gap-2">
          <div>
            <h2 className="flex items-center gap-1.5 font-serif text-lg text-blue-950">
              <Sparkles className="h-4 w-4 text-blue-600" />
              Recommended Communities
            </h2>
            <p className="text-[11px] text-slate-500">
              Suggested based on your location, interests &amp; skills
            </p>
          </div>
          <Link
            to="/groups"
            className="shrink-0 text-xs font-medium text-blue-700 hover:underline"
          >
            All communities
          </Link>
        </div>

        {community.recommended_groups.length === 0 ? (
          <p className="mt-3 text-xs text-slate-500">
            No public communities yet.{" "}
            <Link to="/groups" className="text-blue-700 underline">
              Create one
            </Link>
            .
          </p>
        ) : (
          <div className="mt-3 space-y-2">
            {community.recommended_groups.map((g) => (
              <Link
                key={g.id}
                to={`/groups/${g.id}`}
                className="block rounded-2xl bg-blue-50/70 px-3 py-2.5 transition-colors hover:bg-blue-100/70"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate text-xs font-semibold text-blue-950">
                    {g.name}
                  </span>
                  <span className="shrink-0 text-[11px] text-slate-500">
                    {g.member_count} members
                  </span>
                </div>
                <p className="mt-0.5 text-[11px] text-blue-700">
                  {g.match_reason || "Active public community"}
                </p>
              </Link>
            ))}
          </div>
        )}
      </section>

      {/* 2. My Communities & 3. My Contributions */}
      <section className={`${cardSurface} p-4`}>
        <div className="flex items-center justify-between">
          <h2 className="flex items-center gap-1.5 font-serif text-lg text-blue-950">
            <Users className="h-4 w-4 text-blue-600" /> My Communities
          </h2>
          <Link to="/groups" className="text-xs text-blue-700 hover:underline">
            Explore
          </Link>
        </div>
        {community.my_communities.length === 0 ? (
          <p className="mt-2 text-xs text-slate-500">
            You haven&apos;t joined a community yet.
          </p>
        ) : (
          <div className="mt-2.5 flex flex-wrap gap-1.5">
            {community.my_communities.map((g) => (
              <Link
                key={g.id}
                to={`/groups/${g.id}`}
                className="inline-flex items-center gap-1.5 rounded-full bg-blue-50 px-3 py-1 text-xs font-medium text-blue-900 hover:bg-blue-100"
              >
                {g.name}
                <span className="text-[10px] capitalize text-blue-600">
                  ({g.my_role.replace(/_/g, " ")})
                </span>
              </Link>
            ))}
          </div>
        )}

        <div className="mt-4 border-t border-blue-50 pt-3">
          <div className="flex items-center justify-between">
            <h3 className="flex items-center gap-1.5 font-serif text-base text-blue-950">
              <Award className="h-4 w-4 text-yellow-600" /> My Contributions
            </h3>
            <Link
              to="/settings/profile"
              className="text-xs text-blue-700 hover:underline"
            >
              View profile
            </Link>
          </div>
          <div className="mt-2 grid grid-cols-3 gap-2 text-center">
            <div className="rounded-2xl bg-blue-50/70 p-2">
              <div className="text-sm font-semibold text-blue-950">
                {community.my_contributions.issues_reported}
              </div>
              <div className="text-[10px] text-slate-600">Issues</div>
            </div>
            <div className="rounded-2xl bg-blue-50/70 p-2">
              <div className="text-sm font-semibold text-blue-950">
                {community.my_contributions.projects_joined}
              </div>
              <div className="text-[10px] text-slate-600">Projects</div>
            </div>
            <div className="rounded-2xl bg-blue-50/70 p-2">
              <div className="text-sm font-semibold text-blue-950">
                {community.my_contributions.resource_contributions}
              </div>
              <div className="text-[10px] text-slate-600">Resources</div>
            </div>
          </div>
        </div>
      </section>

      {/* 4. Active Projects & Volunteer Opportunities */}
      <section className={`${cardSurface} p-4`}>
        <div className="flex items-center justify-between">
          <h2 className="flex items-center gap-1.5 font-serif text-lg text-blue-950">
            <FolderKanban className="h-4 w-4 text-blue-600" /> Active Projects
            &amp; Volunteering
          </h2>
          <Link
            to="/community-projects"
            className="text-xs text-blue-700 hover:underline"
          >
            All projects
          </Link>
        </div>

        {community.active_projects.length === 0 ? (
          <p className="mt-2 text-xs text-slate-500">
            No active community projects yet.{" "}
            <Link to="/community-projects" className="text-blue-700 underline">
              Start one
            </Link>
            .
          </p>
        ) : (
          <div className="mt-2.5 space-y-2">
            {community.active_projects.map((p) => (
              <Link
                key={p.id}
                to={`/community-projects/${p.id}`}
                className="flex items-center justify-between gap-2 rounded-2xl bg-blue-50/70 px-3 py-2 text-xs hover:bg-blue-100/70"
              >
                <div className="min-w-0">
                  <p className="truncate font-semibold text-blue-950">
                    {p.title}
                  </p>
                  <p className="inline-flex items-center gap-2 text-[11px] text-slate-600">
                    <span className="inline-flex items-center gap-0.5">
                      <HandHelping className="h-3 w-3 text-blue-600" />
                      {p.required_volunteers > 0
                        ? `Needs ${p.required_volunteers}`
                        : "Open"}
                    </span>
                    {p.location && (
                      <span className="inline-flex items-center gap-0.5">
                        <MapPin className="h-3 w-3" /> {p.location}
                      </span>
                    )}
                  </p>
                </div>
                <span className="shrink-0 rounded-full bg-white px-2 py-0.5 text-[11px] font-semibold text-blue-800">
                  {p.progress_pct}%
                </span>
              </Link>
            ))}
          </div>
        )}
      </section>

      {/* 5. Projects Needing Resources & 6. Recent Community Activity */}
      <section className={`${cardSurface} p-4`}>
        <div className="flex items-center justify-between">
          <h2 className="flex items-center gap-1.5 font-serif text-lg text-blue-950">
            <Package className="h-4 w-4 text-blue-600" /> Projects Needing
            Resources
          </h2>
          <Link
            to="/volunteer"
            className="text-xs text-blue-700 hover:underline"
          >
            Contribute
          </Link>
        </div>

        {community.projects_needing_resources.length === 0 ? (
          <p className="mt-2 text-xs text-slate-500">
            No open resource requests right now.
          </p>
        ) : (
          <div className="mt-2.5 space-y-1.5">
            {community.projects_needing_resources.map((r) => (
              <Link
                key={r.requirement_id}
                to={`/community-projects/${r.project_id}`}
                className="flex items-center justify-between rounded-xl bg-amber-50/70 px-3 py-2 text-xs hover:bg-amber-100/70"
              >
                <span className="truncate font-medium text-slate-800">
                  {r.resource_name} ·{" "}
                  <span className="text-slate-500">{r.project_title}</span>
                </span>
                <span className="shrink-0 font-semibold text-amber-900">
                  {r.remaining} {r.unit || "left"}
                </span>
              </Link>
            ))}
          </div>
        )}

        <div className="mt-4 border-t border-blue-50 pt-3">
          <h3 className="flex items-center gap-1.5 font-serif text-base text-blue-950">
            <Activity className="h-4 w-4 text-blue-600" /> Recent Community
            Activity
          </h3>
          {community.recent_activity.length === 0 ? (
            <p className="mt-1.5 text-xs text-slate-500">
              No recent project updates yet.
            </p>
          ) : (
            <div className="mt-2 space-y-1.5">
              {community.recent_activity.map((act) => (
                <Link
                  key={act.id}
                  to={`/community-projects/${act.project_id}`}
                  className="block rounded-xl bg-blue-50/50 px-3 py-2 text-xs hover:bg-blue-100/60"
                >
                  <p className="font-medium text-blue-950">{act.title}</p>
                  <p className="text-[11px] text-slate-500">
                    {act.project_title} · by {act.author_name}
                  </p>
                </Link>
              ))}
            </div>
          )}
        </div>
      </section>

      {/* 7. Nearby Community Issues */}
      {community.recent_issues.length > 0 && (
        <section className={`${cardSurface} p-4`}>
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-1.5 font-serif text-lg text-blue-950">
              <MapPin className="h-4 w-4 text-blue-600" /> Nearby Community
              Issues
            </h2>
            <Link
              to="/feedback"
              className="text-xs text-blue-700 hover:underline"
            >
              Explore issues
            </Link>
          </div>
          <div className="mt-2.5 space-y-1.5">
            {community.recent_issues.map((iss) => (
              <Link
                key={iss.id}
                to={`/feedback/${iss.id}`}
                className="flex items-center justify-between gap-2 rounded-xl bg-blue-50/60 px-3 py-2 text-xs hover:bg-blue-100/60"
              >
                <span className="truncate font-medium text-blue-950">
                  {iss.title}
                </span>
                <span className="shrink-0 text-[11px] text-slate-500">
                  {iss.location || "Local"}
                </span>
              </Link>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}

