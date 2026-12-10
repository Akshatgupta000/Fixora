# Fixora — Roadmap

## Implemented
- Unified `citizen` and `admin` authentication with JWT HttpOnly cookies, role-selected login UI, and operator-only admin CLI (`create_admin.py`).
- Persistent collapsible dark-sidebar application shell (`AppLayout.tsx`) with mobile drawer and single main scroll area.
- Citizen Home overview (`/dashboard`), dedicated Issue discovery & discussion (`/feedback`), Communities & Group verification (`/groups`, `/admin/group-verifications`), Community Projects with tasks, discussions, group collaborations, volunteer review, resource pledges/confirmations, and impact reports (`/community-projects`).
- Interactive Leaflet map (`/map`), AI Assistant (`/chat`), and separated Citizen Analytics (`/community-analytics`) vs. Admin AI Analytics (`/analytics`).
- Backend integration test suites covering RBAC, community collaboration, and citizen dashboard analytics.

## Partially Implemented
- **Volunteer Hours Tracking:** Volunteer applications and project memberships are tracked, but verified numeric volunteer hours are not yet recorded in the database (UI displays `"Not yet tracked"`).
- **Automated Frontend Unit Tests & Linting:** `src/test/App.test.tsx` and ESLint scripts exist, but require installing optional dev dependencies (`@testing-library/react`, `vitest`, `eslint-plugin-react-hooks`).

## Planned Enhancements
- Verified volunteer time-logging per project milestone/task.
- Cloud object storage adapter (S3/GCS) for `storage_service.py` attachments.
- Automated CI workflow running backend `pytest`, frontend `vitest`, `tsc`, and Playwright/browser E2E checks.
- Granular per-category notification preferences.

