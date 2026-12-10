# 01 — Fixora Project Overview

## Plain-Language Summary
**Fixora** is a civic problem-solving platform that connects citizens, municipal/government administrators, universities, startups, and industry partners:
1. **Citizens** report local civic issues (e.g., water leaks, uncollected garbage, broken streetlights) with photos and interactive map coordinates, vote on issues, comment, and track resolution.
2. **Admins** use AI-assisted analysis, deterministic priority scoring, and cosine-similarity clustering to group duplicate complaints into **Problem Clusters** and **Innovation Challenges**.
3. **Universities & Industry Partners** are onboarded (including directly from India's official **AISHE** directory of 1,440 universities and 54,333 colleges), verified by Admins, and matched to challenges using an **8-dimension explainable Smart Matching Engine**.
4. **Collaborations & Projects** progress through structured approval workflows and **Innovation Readiness Levels (IRL-0 to IRL-9)** with pilot tracking, deployments, and verified impact assessments.

## Technical Overview
- **Backend**: FastAPI (`backend/app/main.py`) exposing 115 OpenAPI endpoints across 14 modular v1 routers (`backend/app/api/v1/router.py`), backed by SQLAlchemy 2.x ORM (`43` tables) and Alembic migrations on PostgreSQL 16.
- **Frontend**: React 19 + TypeScript SPA (`frontend/src/App.tsx`) using Vite (`port 5174` with `/api` and `/uploads` proxy to `localhost:8000`), Tailwind CSS v4, Zustand state management, Axios HTTP client, and Leaflet maps.
- **AI & Deterministic Intelligence**: Configurable `AIProvider` (`gemini`, `openai`, `mock`) with automatic timeout fallback for classification, sentiment, analytics snapshots, and RAG-style civic chat, paired with deterministic weighted algorithms for Priority Scoring (`priority_service.py`), Clustering (`clustering_service.py`), Smart Matching (`smart_matching_service.py`), and IRL/Impact (`lifecycle_service.py`).

## End-to-End Civic Innovation Workflow
```text
Citizen Feedback -> Image/Geo Validation -> AI Analysis & Priority Score
   -> Problem Clustering -> Innovation Challenge + Capability Extraction
   -> AISHE Directory / Partner Registration -> Admin Verification
   -> 8-Dimension Smart Matching -> Collaboration Request & Approval
   -> Project Workspace (IRL-0..IRL-9) -> Pilot & Deployment -> Verified Impact
```

## Key Differentiators
- **AISHE Separation of Concerns**: Official AISHE identity records (`aishe_universities`, `aishe_colleges`) are kept separate from verified Partner Organizations (`organizations`) via partial unique foreign keys, preventing capability fabrication.
- **Explainable Scoring**: Priority, Smart Matching, and Impact scores emit transparent per-factor `dimension_breakdown` / `factor_breakdown` JSON payloads with evidence and gap analysis (`missing_capabilities`).
- **Privacy-First Civic Data**: Private citizen feedback is strictly isolated from other citizens across Feedback endpoints, Map (`/api/v1/map/feedback`), and AI Chat (`ChatService`).
