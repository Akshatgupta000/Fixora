# 05 — Complete Frontend Documentation

## Application Entry & Build Setup
- **Entry**: `frontend/src/main.tsx` mounts `App.tsx`.
- **Vite Config (`frontend/vite.config.ts`)**: Runs dev server on `http://localhost:5174` (`strictPort: true`), proxies `/api` and `/uploads` to `http://localhost:8000`.
- **Dependencies (`frontend/package.json`)**: React 19, React Router DOM v7, Zustand v5, Axios, Tailwind CSS v4, Leaflet + `react-leaflet`, `lucide-react`, `react-markdown` + `remark-gfm`, `sonner`. *(Note: `recharts` is mentioned in `README.md` but is not installed in `package.json`.)*

## Route Guards & State Management
- **Auth Store (`frontend/src/store/auth.ts`)**: Zustand store holding `{ user, isAuthReady, setUser, setAuthReady, logout }`. On boot, `App.tsx` calls `GET /api/v1/auth/me` with cookies (`withCredentials: true` in `services/api.ts`).
- **Route Guards (`App.tsx`)**:
  - `RequireGuest`: redirects authenticated users to `/dashboard`.
  - `RequireAuth`: redirects unauthenticated users to `/login`.
  - `RequireAdmin`: redirects non-`admin` users to `/dashboard`.
- **Navigation (`layouts/AppLayout.tsx`)**: Sidebar items with `adminOnly: true` are hidden unless `user?.role === 'admin'`.

## Complete Frontend Route Inventory (17 Routes)
| Route | Guard | Page Component | Purpose |
|---|---|---|---|
| `/` | Public | `pages/Landing.tsx` | Public landing page (`components/landing/*`) |
| `/login` | `RequireGuest` | `pages/auth/Login.tsx` | Email/password login (`AuthLayout`) |
| `/register` | `RequireGuest` | `pages/auth/Register.tsx` | Citizen account registration |
| `/dashboard` | `RequireAuth` | `pages/Dashboard.tsx` | Citizen or Admin summary dashboard |
| `/feedback` | `RequireAuth` | `pages/Feedback/Index.tsx` | Feedback list, filters, & `ReportProblemForm` |
| `/feedback/:id` | `RequireAuth` | `pages/Feedback/Show.tsx` | Feedback detail, comments, votes, AI analysis & priority |
| `/clusters` | `RequireAdmin` | `pages/Clusters.tsx` | Problem clusters, auto-clustering, split & review |
| `/challenges` | `RequireAdmin` | `pages/Challenges.tsx` | Innovation challenges, legacy matching, teams, proposals |
| `/matching` | `RequireAdmin` | `pages/Matching.tsx` | 8-dim Smart Matching, AISHE outreach, Collaborations |
| `/universities` | `RequireAdmin` | `pages/Universities.tsx` | Partner Orgs, AISHE Universities (clickable detail -> register), AISHE Colleges |
| `/projects` | `RequireAdmin` | `pages/Projects.tsx` | Project workspace, IRL-0..9 progression, pilots, deployments, staged impact |
| `/analytics` | `RequireAdmin` | `pages/Analytics.tsx` | AI analytics generation & progress polling |
| `/admin/users` | `RequireAdmin` | `pages/AdminUsers.tsx` | User management, role/status updates, audit logs |
| `/map` | `RequireAuth` | `pages/Map.tsx` | Leaflet map of privacy-scoped geolocated feedback |
| `/chat` | `RequireAuth` | `pages/Chat.tsx` | Multi-turn AI chat assistant |
| `/notifications` | `RequireAuth` | `pages/Notifications.tsx` | User notifications & mark-read actions |
| `/settings/profile` | `RequireAuth` | `pages/settings/Profile.tsx` | Profile edit & account deletion |
| `/settings/password` | `RequireAuth` | `pages/settings/Password.tsx` | Password update |
| `*` | Fallback | `Navigate to="/dashboard"` | Catch-all redirect |

## Key Shared Components
- `components/feedback/ReportProblemForm.tsx`: Multi-field civic issue form with urgency selector, image upload (`ImageAttachmentField.tsx`), and interactive India map picker (`IndiaLocationPicker.tsx` backed by `/api/v1/map/geocode` and `/reverse-geocode`).
- `hooks/useDebounce.ts`: Debounces AISHE & partner search queries (`300-350ms`).
