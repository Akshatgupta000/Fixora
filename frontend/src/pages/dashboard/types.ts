export interface DashboardSummary {
  stats: {
    total_feedback: number;
    active_citizens: number;
    response_rate: string;
    resolved_count: number;
  };
  community_response_rate?: {
    percentage: number | null;
    resolved_count: number;
    eligible_report_count: number;
  };
  community_activity?: {
    resolved: number;
    reports: number;
    citizens: number;
  };
  feedback_by_type: Array<{ name: string; value: number; color: string }>;
  sentiment_distribution: Array<{ name: string; value: number; color: string }>;
  community_sentiment?: {
    positive: number;
    neutral: number;
    negative: number;
    analyzed_count: number;
    eligible_count: number;
    coverage_percentage: number;
    low_sample: boolean;
  };
  location_distribution: Array<{ name: string; value: number; color: string }>;
  top_area?: {
    name: string | null;
    report_count: number;
  };
  generated_at?: string | null;
  recent_feedback: Array<{
    id: number;
    title: string;
    type: string;
    created_at: string;
    user: { name: string };
    votes: number;
    comments: number;
    status: string;
    department: string;
  }>;
}

export type FeedbackItem = DashboardSummary["recent_feedback"][number];

export interface AdminDashboardSummary {
  total_users: number;
  total_citizens: number;
  total_admins: number;
  total_feedback: number;
  analyzed_feedback: number;
  pending_feedback: number;
  resolved_feedback: number;
  high_critical_feedback: number;
  active_organizations: number;
  active_challenges: number;
  active_projects: number;
}

/** Shared "floating white card" surface used across the dashboard. */
export const cardSurface =
  "rounded-3xl border border-white/70 bg-white/85 shadow-[0_10px_40px_-12px_rgba(30,64,175,0.18)] backdrop-blur-sm";

export const cardHover =
  "transition-all duration-200 motion-safe:hover:-translate-y-0.5 hover:shadow-[0_16px_44px_-12px_rgba(30,64,175,0.28)]";

export const statusStyles: Record<string, string> = {
  "Under Review": "bg-amber-50 text-amber-800 ring-amber-200",
  "In Progress": "bg-blue-50 text-blue-800 ring-blue-200",
  Resolved: "bg-emerald-50 text-emerald-800 ring-emerald-200",
  Implemented: "bg-violet-50 text-violet-800 ring-violet-200",
  Rejected: "bg-rose-50 text-rose-800 ring-rose-200",
};

export interface CommunityHomeResponse {
  recent_issues: Array<{
    id: number;
    title: string;
    location: string | null;
    status: string | null;
    severity: string | null;
    created_at: string | null;
  }>;
  recommended_groups: Array<{
    id: number;
    name: string;
    category: string;
    location: string | null;
    member_count: number;
    verification_status: string;
    match_reason?: string;
  }>;
  active_projects: Array<{
    id: number;
    title: string;
    location: string | null;
    category: string | null;
    status: string;
    progress_pct: number;
    required_volunteers: number;
  }>;
  volunteer_opportunities: Array<{
    id: number;
    title: string;
    location: string | null;
    category: string | null;
    required_volunteers: number;
    required_skills: string[];
    status: string;
  }>;
  projects_needing_resources: Array<{
    requirement_id: number;
    project_id: number;
    project_title: string;
    resource_name: string;
    resource_type: string;
    remaining: number;
    unit: string | null;
  }>;
  recent_activity: Array<{
    id: number;
    project_id: number;
    project_title: string;
    title: string;
    author_name: string;
    created_at: string | null;
  }>;
  my_communities: Array<{
    id: number;
    name: string;
    category: string;
    member_count: number;
    my_role: string;
  }>;
  my_contributions: {
    issues_reported: number;
    issues_supported?: number;
    projects_joined: number;
    communities_joined?: number;
    volunteer_applications: number;
    resource_contributions: number;
    confirmed_resource_contributions?: number;
    recent_projects: Array<{
      id: number;
      title: string;
      status: string;
      my_role: string;
    }>;
  };
}
