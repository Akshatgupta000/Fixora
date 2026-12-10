# Fixora — Project Overview

## Vision & Mission

Fixora is an AI-powered, community-driven civic collaboration and impact platform built on a core philosophy:

> *"People identify problems. Communities organize themselves. Organizations contribute resources. Together, they create real-world impact."*

Its mission is to bridge the gap between passive civic complaint reporting and coordinated, measurable community action.

## Problem Statement

Traditional civic feedback systems treat residents solely as ticket submitters:
- Reports are filed into queues with limited transparency.
- Neighbours, student clubs, NGOs, and local groups have no shared space to organize around common issues.
- Volunteer recruitment and physical/material resource coordination happen outside the platform.
- Unverified pledges and self-reported updates are often conflated with confirmed outcomes.

## Target Users

Fixora uses a **unified individual user account** (`citizen` role) so any person can participate across multiple roles without separate account silos:
- **Residents & Citizens:** Report local issues, vote/follow updates, join neighbourhood groups, and volunteer.
- **Students, Educators & Community Organizers:** Form university clubs, residential societies, or interest groups and lead projects.
- **NGOs & Partner Groups:** Create verified groups, collaborate on projects, and contribute resources.
- **Platform Administrators (`admin` role):** Moderate users, review group verification requests, oversee AISHE university/industry matching, and monitor AI analytics.

## Core Product Modules

1. **Citizen Portal & Sidebar Workspace:** Persistent collapsible sidebar (`AppLayout.tsx`) with dedicated workspaces for Home, Issues, Communities, Projects, Volunteer, Map, AI Assistant, Analytics, Profile, and Settings.
2. **Issue Management:** Public/private issue creation, image attachments, geolocation, voting, following, threaded comments, and status lifecycle tracking.
3. **Communities & Groups:** Public/private groups, role-based membership (`owner`, `admin`, `project_lead`, `coordinator`, `member`), and platform admin verification.
4. **Community Projects:** Individual or group-owned projects linked to issues, with tasks, updates, threaded discussions, group collaborations, and impact reports.
5. **Volunteer & Resource Coordination:** Volunteer application/review workflow and resource requirements distinguishing **pledged** vs. **confirmed** contributions.
6. **AI Capabilities:** Advisory issue sentiment/urgency/category analysis, conversational AI Assistant, issue clustering, and AISHE partner matching.
7. **Analytics & Impact:** Separate personal impact tracking (`All Time`) and public community insights (`All Time`, `30 Days`, `7 Days`).

## Current Implementation Status

Core citizen workflows, community groups, projects, volunteers, resources, impact reporting, RBAC, and analytics are implemented in the repository. Verified volunteer hour time-logging is not yet implemented in the database and is explicitly shown as `"Not yet tracked"` in the UI.

