# Fixora — Feature Inventory

## 1. Citizen Portal & Navigation
- **Purpose:** Unified sidebar workspace for residents and community organizers.
- **Frontend:** [`AppLayout.tsx`](../frontend/src/layouts/AppLayout.tsx), [`Dashboard.tsx`](../frontend/src/pages/Dashboard.tsx) (`/dashboard`).
- **Backend:** `GET /api/v1/community/home`, `GET /api/v1/dashboard/summary`, `GET /api/v1/auth/me`.
- **Status:** Implemented.

## 2. Issue Management
- **Purpose:** Report, discover, vote, follow, comment on, and track local civic issues.
- **Frontend:** [`Feedback/Index.tsx`](../frontend/src/pages/Feedback/Index.tsx) (`/feedback`), [`Feedback/Show.tsx`](../frontend/src/pages/Feedback/Show.tsx) (`/feedback/:id`).
- **Backend:** `feedback.py`, `comments.py`, `votes.py`, `community_profile.py` (`/api/v1/feedback/*`).
- **Database:** `Feedback`, `FeedbackVote`, `FeedbackComment`, `FeedbackStatus`, `FeedbackFollow`, `AIAnalysis`.
- **Permissions:** Public issues (`is_public=True`) are visible to all; private issues are restricted to the author and admins. Linking an issue to a project does not auto-resolve the issue.
- **Status:** Implemented.

## 3. Communities & Groups
- **Purpose:** Organize local neighbourhoods, student clubs, NGOs, and societies.
- **Frontend:** [`Groups/Index.tsx`](../frontend/src/pages/Groups/Index.tsx) (`/groups`), [`Groups/Detail.tsx`](../frontend/src/pages/Groups/Detail.tsx) (`/groups/:id`).
- **Backend:** [`groups.py`](../backend/app/api/v1/groups.py) (`/api/v1/groups/*`).
- **Database:** `Group`, `GroupMembership`, `GroupVerificationRequest`.
- **Permissions:** Group roles (`owner`, `admin`, `project_lead`, `coordinator`, `member`). Private group details are blocked (`403`) for non-members. Group verification decisions require Platform `admin`.
- **Status:** Implemented.

## 4. Community Projects & Discussions
- **Purpose:** Execute collaborative civic initiatives owned by individuals or groups.
- **Frontend:** [`CommunityProjects/Index.tsx`](../frontend/src/pages/CommunityProjects/Index.tsx) (`/community-projects`), [`CommunityProjects/Detail.tsx`](../frontend/src/pages/CommunityProjects/Detail.tsx) (`/community-projects/:id`).
- **Backend:** [`community_projects.py`](../backend/app/api/v1/community_projects.py) (`/api/v1/projects/*`).
- **Database:** `Project`, `ProjectIssueLink`, `ProjectMember`, `ProjectTask`, `ProjectUpdate`, `ProjectComment`, `GroupProjectCollaboration`, `ImpactReport`.
- **Permissions:** Private projects (`visibility="private"`) restrict workspace and comment access (`403`) to project members and managers.
- **Status:** Implemented.

## 5. Volunteer & Resource Coordination
- **Purpose:** Recruit volunteers and manage material/equipment/skill contributions.
- **Frontend:** [`Volunteer.tsx`](../frontend/src/pages/Volunteer.tsx) (`/volunteer`), [`CommunityProjects/Detail.tsx`](../frontend/src/pages/CommunityProjects/Detail.tsx).
- **Backend:** `community_projects.py`, `community_profile.py`.
- **Database:** `VolunteerApplication`, `ResourceRequirement`, `ResourceContribution`.
- **Limitations:** Confirmed volunteer hours are not tracked in a numeric time-log table; UI displays `"Not yet tracked"`. Resource pledges remain separate from `confirmed` contributions until approved by a project manager.
- **Status:** Implemented (except volunteer hours logging).

## 6. Map, AI Assistant & Analytics
- **Map:** [`Map.tsx`](../frontend/src/pages/Map.tsx) (`/map`) + `GET /api/v1/map/feedback`, Nominatim geocode/reverse-geocode. Implemented.
- **AI Assistant:** [`Chat.tsx`](../frontend/src/pages/Chat.tsx) (`/chat`) + `/api/v1/chat/*`. Implemented (supports Gemini, OpenAI, and deterministic `mock` provider).
- **Citizen Analytics:** [`CommunityAnalytics.tsx`](../frontend/src/pages/CommunityAnalytics.tsx) (`/community-analytics`) + `/api/v1/dashboard/summary` & `/api/v1/community/home`. Implemented.

## 7. Administration Portal
- **Modules:** [`AdminUsers.tsx`](../frontend/src/pages/AdminUsers.tsx) (`/admin/users`), [`AdminGroupVerifications.tsx`](../frontend/src/pages/AdminGroupVerifications.tsx) (`/admin/group-verifications`), [`Analytics.tsx`](../frontend/src/pages/Analytics.tsx) (`/analytics`), [`Clusters.tsx`](../frontend/src/pages/Clusters.tsx), [`Challenges.tsx`](../frontend/src/pages/Challenges.tsx), [`Matching.tsx`](../frontend/src/pages/Matching.tsx), [`Universities.tsx`](../frontend/src/pages/Universities.tsx), [`Projects.tsx`](../frontend/src/pages/Projects.tsx).
- **Permissions:** Protected by `RequireAdmin` on frontend and `require_admin` on backend.
- **Status:** Implemented.

