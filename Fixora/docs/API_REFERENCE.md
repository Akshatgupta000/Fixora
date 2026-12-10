# Fixora — API Reference

All endpoints below are mounted under `/api/v1` (except `GET /health`). Interactive OpenAPI docs are available at `/api/docs` and `/api/redoc`.

## Authentication (`/api/v1/auth`)
- `POST /auth/register` — Public registration (always creates `citizen` role).
- `POST /auth/login` — Email/password login (sets HttpOnly JWT cookie + returns token).
- `POST /auth/logout` — Clears auth cookie.
- `GET /auth/me` — Current authenticated user profile.
- `PATCH /auth/profile`, `PUT /auth/password`, `DELETE /auth/profile` — Self-service profile & password.
- `GET /auth/users`, `GET /auth/users/{user_id}`, `PATCH /auth/users/{user_id}/role`, `PATCH /auth/users/{user_id}/status`, `GET /auth/audit-logs` — **Admin only**.

## Feedback & Issues (`/api/v1/feedback`)
- `GET /feedback` — Paginated public issues (or `mine=true` for user's own).
- `POST /feedback` — Submit issue (supports multipart image upload).
- `GET /feedback/{id}`, `PUT /feedback/{id}`, `DELETE /feedback/{id}` — Detail, update, delete.
- `POST /feedback/{id}/analyze`, `GET /feedback/{id}/similar` — AI analysis & similarity.
- `POST /feedback/status`, `POST /feedback/{id}/reopen`, `POST /feedback/{id}/priority`, `POST /feedback/{id}/priority/override` — Status & priority workflows.
- `POST /feedback/vote`, `GET /feedback/{id}/votes` — Upvote/downvote.
- `GET/POST /feedback/{id}/comments`, `PUT/DELETE /feedback/comments/{comment_id}`, `POST /feedback/comments/{comment_id}/toggle-pin` — Issue discussions.
- `POST/DELETE /feedback/{id}/follow`, `GET /feedback/{id}/community` — Issue following & linked projects.

## Communities & Groups (`/api/v1/groups`)
- `GET /groups` — Public group discovery (supports `search`, `category`, `location`, `page`, `page_size`).
- `POST /groups` — Create group (creator becomes `owner`).
- `GET /groups/{id}`, `PATCH /groups/{id}`, `DELETE /groups/{id}` — Private groups return `403` to non-members.
- `POST /groups/{id}/join`, `POST /groups/{id}/leave` — Join public / request private / leave.
- `POST /groups/{id}/members/{user_id}/review`, `PATCH /groups/{id}/members/{user_id}/role`, `DELETE /groups/{id}/members/{user_id}` — Member management.
- `POST /groups/{id}/verification-request` — Request verification.
- `GET /groups/admin/verification-requests`, `POST /groups/admin/verification-requests/{req_id}/review` — **Admin only**.

## Community Projects (`/api/v1/projects`)
- `GET /projects/discover` — Discover public projects.
- `POST /projects/community` — Create standalone/group project.
- `GET /projects/{id}/workspace`, `PATCH /projects/{id}/community` — Project workspace & updates.
- `POST /projects/{id}/issues/{feedback_id}` — Link issue to project.
- `POST /projects/{id}/volunteer`, `POST /projects/{id}/volunteer/withdraw`, `POST /projects/{id}/volunteer/{app_id}/review` — Volunteer workflow.
- `POST /projects/{id}/tasks`, `PATCH /projects/tasks/{task_id}`, `POST /projects/{id}/updates` — Execution tracking.
- `POST /projects/{id}/resources`, `POST /projects/{id}/resources/{req_id}/contribute`, `PATCH /projects/resources/contributions/{contrib_id}` — Resource pledges & confirmations.
- `POST /projects/{id}/group-collaborations`, `POST /projects/group-collaborations/{collab_id}/respond` — Group collaboration invites.
- `POST /projects/{id}/impact-report` — Submit impact report.
- `GET/POST /projects/{id}/comments`, `PATCH/DELETE /projects/comments/{comment_id}`, `POST /projects/comments/{comment_id}/report` — Project discussions (`403` for non-members on private projects).

## Analytics, Profile, Map, Chat & Notifications
- `GET /dashboard/summary` — Citizen/community analytics (optional `location`, `days`).
- `GET /community/home`, `GET/PATCH /profile/community` — Personal metrics & community home feed.
- `GET /dashboard/admin-summary`, `GET /analytics`, `POST /analytics/generate-ai`, `POST /analytics/clear-cache` — **Admin only**.
- `GET /map/feedback`, `GET /map/geocode`, `GET /map/reverse-geocode` — Map & Nominatim proxy.
- `GET/POST /chat/conversations`, `GET/DELETE /chat/conversations/{id}`, `POST /chat/conversations/{id}/messages` — AI Assistant.
- `GET /notifications`, `GET /notifications/unread-count`, `POST /notifications/{id}/read`, `POST /notifications/read-all` — Notifications.

