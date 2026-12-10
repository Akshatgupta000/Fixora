# 06 — Database Schema & Migrations Documentation

## Database Architecture
- **Local Development**: PostgreSQL 16 (`postgresql+psycopg`, `localhost:5432`, database `fixora`, user `fixora`).
- **Automated Testing**: In-memory SQLite (`sqlite:///:memory:`) via `backend/tests/conftest.py`.
- **Production**: Supabase PostgreSQL (never accessed or modified by local dev scripts).
- **Total Tables**: **43 unique SQLAlchemy tables** (`39` in `backend/app/models/models.py` + `4` in `backend/app/models/aishe.py`, with zero overlapping table names).

## Entity-Relationship Diagram (Core Civic, AISHE & Matching)
```mermaid
erDiagram
    users ||--o{ feedback : submits
    users ||--o{ audit_events : triggers
    users ||--o{ notifications : receives
    feedback ||--o| a_i_analyses : has
    feedback ||--o| priority_assessments : has
    feedback ||--o{ cluster_members : belongs_to
    problem_clusters ||--o{ cluster_members : groups
    problem_clusters ||--o{ innovation_challenges : spawns
    aishe_universities ||--o{ aishe_colleges : parent_of
    aishe_universities ||--o| organizations : linked_unique
    aishe_colleges ||--o| organizations : linked_unique
    organizations ||--o{ university_departments : has
    organizations ||--o{ faculty_profiles : has
    organizations ||--o{ laboratories : has
    organizations ||--o| industry_capabilities : has
    innovation_challenges ||--o{ smart_match_recommendations : scores
    organizations ||--o{ smart_match_recommendations : matched_in
    smart_match_recommendations ||--o{ collaborations : initiates
    innovation_challenges ||--o{ projects : produces
    projects ||--o{ collaborations : links
    projects ||--o{ pilots : runs
    projects ||--o{ deployments : deploys
    projects ||--o{ impact_assessments : measures
```

## Complete Table Inventory (43 Tables)
| Group | Tables |
|---|---|
| **Auth & Governance** | `users` (10 cols), `audit_events` (10 cols), `notifications` (10 cols) |
| **Feedback & Engagement** | `feedback` (29 cols), `feedback_comments` (8 cols), `feedback_votes` (6 cols), `feedback_statuses` (9 cols), `categories` (5 cols), `feedback_categories` (5 cols), `changelogs` (5 cols), `departaments` (9 cols — legacy spelling preserved) |
| **AI & Clustering** | `a_i_analyses` (20 cols), `a_i_model_metrics` (11 cols), `priority_assessments` (13 cols), `priority_decisions` (10 cols), `problem_clusters` (15 cols), `cluster_members` (5 cols), `conversations` (9 cols), `messages` (8 cols) |
| **AISHE Directory & ETL** | `aishe_universities` (14 cols, 1,440 rows), `aishe_colleges` (20 cols, 54,333 rows), `data_import_batches` (13 cols), `data_quality_issues` (13 cols) |
| **Partner Organizations** | `organizations` (26 cols), `university_departments` (9 cols), `faculty_profiles` (16 cols), `laboratories` (11 cols), `industry_capabilities` (12 cols) |
| **Challenges, Matching & Projects** | `innovation_challenges` (27 cols), `university_recommendations` (16 cols), `industry_recommendations` (15 cols), `smart_match_recommendations` (28 cols), `teams` (7 cols), `team_members` (6 cols), `proposals` (18 cols), `proposal_reviews` (6 cols), `projects` (18 cols), `project_milestones` (13 cols), `irl_transitions` (9 cols), `collaborations` (19 cols), `pilots` (18 cols), `deployments` (19 cols), `impact_assessments` (26 cols) |

## Critical Constraints & Business Rules
- **AISHE-to-Organization Uniqueness**: `ck_organizations_single_aishe_link` ensures an organization links to at most one AISHE university OR one AISHE college; partial unique indexes `uq_organizations_aishe_university_id` and `uq_organizations_aishe_college_id` prevent duplicate registrations.
- **Smart Match Uniqueness**: `uq_smart_match_challenge_org` on `(challenge_id, organization_id)` in `smart_match_recommendations`.

## Alembic Migration History (Current Head: `dfc8f5798186`)
1. `3fdddd41deda` — `initial_schema`
2. `1ac7575b03b7` — `add_jansamadhan_civic_innovation_tables`
3. `8b4e9c21d4a1` — `add_feedback_image_url`
4. `c3a1d9e0f2b1` — `add_user_is_active`
5. `7c304870ab20` — `add_aishe_tables`
6. `fc1d9506ab81` — `add_smart_matching_and_collaboration_workflow`
7. `dfc8f5798186` (**head**) — `add_aishe_unique_links_and_org_verification_metadata`
