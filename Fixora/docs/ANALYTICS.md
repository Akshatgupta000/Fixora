# Fixora — Analytics & Impact Methodology

Fixora strictly separates **Personal Impact** (authenticated user records) from **Community Insights** (public, non-rejected community-wide records).

## 1. Personal Impact (`GET /api/v1/community/home`)
All personal counters use `COUNT(DISTINCT ...)` SQL queries scoped to `current_user.id` (All Time):
- **Issues Reported:** Distinct `Feedback.id` created by the user.
- **Issues Supported:** Distinct `FeedbackVote.feedback_id` where `vote == "upvote"`.
- **Projects Joined:** Distinct `ProjectMember.project_id` (pending volunteer applications are excluded until accepted).
- **Communities Joined:** Distinct `GroupMembership.group_id` where `status == "active"`.
- **Resource Contributions:** Distinguishes total pledges (`resource_contributions`) from manager-confirmed contributions (`confirmed_resource_contributions`, `status == "confirmed"`).
- **Volunteer Hours:** Not yet tracked in a verified time-log table; UI displays `"Not yet tracked"`.

## 2. Community Insights (`GET /api/v1/dashboard/summary`)
Supports optional consistent query filters: `location` (case-insensitive trimmed substring) and `days` (`created_at >= now(UTC) - timedelta(days)`).

Shared eligible scope:
- `Feedback.is_public == True` (private issues are never included)
- `Feedback.status` is `NULL` or `lower(status)` not in `{"rejected", "invalid", "duplicate"}`

Metrics:
- **Community Response Rate:** `distinct(resolved | implemented | addressed) / distinct(eligible)` $\times$ `100` (returns `null` when eligible count is `0`, rendered as an empty state rather than a misleading `0%`).
- **Community Activity:** `resolved`, `reports` (eligible total), and `citizens` (distinct non-admin `User.id`s with $\ge 1$ eligible public report).
- **Feedback by Type:** Distinct eligible issues grouped by normalized `feedback_type` (empty/null $\rightarrow$ `"Other"`), sorted descending.
- **Community Sentiment:** Derived strictly from `AIAnalysis` rows where `processing_status == "completed"`, `is_spam == False`, and `sentiment` is `positive`/`neutral`/`negative`. Reports `analyzed_count`, `eligible_count`, `coverage_percentage`, and `low_sample = (0 < analyzed_count < 5)`.
- **Top Area:** Normalized (trimmed, whitespace-collapsed, case-insensitive) locality with highest distinct eligible report count.

