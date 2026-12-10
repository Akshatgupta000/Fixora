# Fixora — Database Design

Fixora uses **SQLAlchemy 2.0** ORM models managed by **Alembic** migrations (`backend/migrations/versions/`, current head: `b2c3d4e5f6a7`).

## Core Entity Groups

### 1. Users & Audit
- `users` (`User`): `id`, `name`, `email` (unique), `password` (bcrypt hash), `role` (`citizen` | `admin`), `is_active`, `bio`, `location`, `skills` (JSON), `interests` (JSON), `availability`.
- `audit_events` (`AuditEvent`): `id`, `actor_id`, `actor_role`, `action`, `resource_type`, `resource_id`, `reason`, `details` (JSON), `created_at`.

### 2. Issues & Feedback (`models.py`, `community.py`)
- `feedback` (`Feedback`): `id`, `user_id` (`FK users.id`), `title`, `body`, `location`, `is_public` (bool), `sentiment`, `status` (default `under_review`), `feedback_type` (default `suggestion`), `urgency_level`, `department_assigned`, `latitude`, `longitude`, `address`, `image_url`, `severity`, `created_at`.
- `feedback_votes` (`FeedbackVote`): `feedback_id`, `user_id`, `vote` (`upvote` | `downvote`).
- `feedback_comments` (`FeedbackComment`): threaded comments (`parent_id` self-FK), `is_pinned`.
- `feedback_statuses` (`FeedbackStatus`): status transition audit trail.
- `feedback_follows` (`FeedbackFollow`): unique `(feedback_id, user_id)`.
- `a_i_analyses` (`AIAnalysis`): `feedback_id` (unique FK `feedback.id`), `sentiment`, `suggested_tags`, `summary`, `severity`, `urgency`, `is_spam`, `is_toxic`, `is_fallback`, `processing_status`, `analysis_date`.

### 3. Communities & Groups (`community.py`)
- `groups` (`Group`): `id`, `name`, `slug` (unique), `description`, `category`, `location`, `visibility` (`public` | `private`), `creator_id` (`FK users.id`), `member_count`, `verification_status` (`unverified` | `pending` | `verified` | `rejected`), `verification_type`.
- `group_memberships` (`GroupMembership`): unique `(group_id, user_id)`, `role` (`owner` | `admin` | `project_lead` | `coordinator` | `member`), `status` (`active` | `pending` | `rejected`).
- `group_verification_requests` (`GroupVerificationRequest`): `group_id`, `requested_by_id`, `verification_type`, `supporting_info`, `legal_registration_ref`, `status`, `reviewed_by_id`, `review_notes`.

### 4. Projects, Volunteers, Resources & Impact (`models.py`, `community.py`)
- `projects` (`Project`): supports both challenge-linked (`challenge_id` nullable, `team_id` nullable) and standalone/group community projects (`owner_user_id`, `owner_group_id`, `title`, `description`, `category`, `location`, `visibility`, `status`, `progress_pct`, `required_volunteers`, `required_skills`).
- `project_issue_links` (`ProjectIssueLink`): unique `(project_id, feedback_id)`.
- `project_members` (`ProjectMember`): unique `(project_id, user_id)`, `role`, `assigned_responsibility`.
- `volunteer_applications` (`VolunteerApplication`): unique `(project_id, user_id)`, `status` (`pending` | `accepted` | `rejected` | `withdrawn`).
- `project_tasks` (`ProjectTask`), `project_updates` (`ProjectUpdate`), `project_milestones` (`ProjectMilestone`).
- `project_comments` (`ProjectComment`): `project_id`, `user_id`, `parent_id` (self-FK), `content`, `is_flagged`, `flag_reason`.
- `resource_requirements` (`ResourceRequirement`): `quantity_needed`, `quantity_fulfilled`, `unit`.
- `resource_contributions` (`ResourceContribution`): `quantity`, `status` (`pledged` | `confirmed` | `rejected`), `verified_by_id`.
- `group_project_collaborations` (`GroupProjectCollaboration`): unique `(project_id, group_id)`, `role_description`, `status`.
- `impact_reports` (`ImpactReport`): `project_id`, `summary`, `beneficiaries_count`, `before_evidence`, `after_evidence`, `verification_status` (`self_reported` | `verified`).

### 5. Notifications & AISHE
- `notifications` (`Notification`): `user_id`, `title`, `message`, `link`, `is_read`, `created_at`.
- `aishe_institutions` (`AISHEInstitution`) and organization capability tables (`organizations`, `departments`, `faculty`, `laboratories`, `industry_capabilities`).

