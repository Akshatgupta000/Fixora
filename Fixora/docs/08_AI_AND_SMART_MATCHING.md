# 08 — AI Functionality & Smart Matching System

## 1. AI Provider Architecture (`backend/app/integrations/ai/`)
- **Configurable Providers (`factory.py`)**: `AI_PROVIDER` selects `gemini` (`GeminiProvider`), `openai` (`OpenAIProvider`), or `mock` (`MockAIProvider`).
- **Reliability & Fallbacks**:
  - `GeminiProvider` sets an explicit `HttpOptions(timeout=AI_REQUEST_TIMEOUT * 1000)` (default 25,000 ms) so requests never hang indefinitely.
  - On missing API keys, network failure, or timeout, `ai_service.py` and `chat_service.py` automatically fall back to deterministic/`MockAIProvider` behavior and record `is_fallback = True` on `AIAnalysis`.

## 2. Classification: Deterministic vs External AI vs Simulated
| Capability | Implementation Type | Source File |
|---|---|---|
| Feedback Classification, Sentiment, Spam/Toxicity | External AI (`Gemini`/`OpenAI`) with `MockAIProvider` deterministic fallback | `services/ai_service.py` |
| Duplicate / Similar Feedback Detection | Deterministic word-overlap similarity | `services/ai_service.py` (`find_similar_feedback`) |
| Priority & Urgency Scoring (5 weighted factors) | Deterministic weighted formula (`0.30/0.25/0.20/0.15/0.10`) | `services/priority_service.py` |
| Problem Clustering & Deduplicated Population | Deterministic token cosine similarity (`Max(P) + 0.7 * Sum(Others)`) | `services/clustering_service.py` |
| AI Analytics Snapshots | External AI summary + DB aggregates, cached with progress key | `services/ai_service.py` |
| AI Chat | Privacy-scoped DB retrieval + `TokenOptimizationService` + External AI / Mock | `services/chat_service.py` |
| Capability Extraction & Smart Matching (8-dim) | Deterministic domain/capability rules & weighted scoring | `services/smart_matching_service.py` |
| AISHE Outreach Discovery | Deterministic SQL & directory-field ranking (no fabricated capabilities) | `services/smart_matching_service.py` |

## 3. Smart Matching Workflow
```mermaid
flowchart TD
    FB["Civic Feedback / Problem Cluster"] --> CE["Capability Extraction (extract_challenge_capabilities)"]
    CE --> IC["InnovationChallenge (domain, subdomain, required_capabilities)"]
    IC --> EL{"Eligible Registered Partners? (available_for_matching & not REJECTED/SUSPENDED)"}
    EL -->|Yes| SM["8-Dimension Deterministic Scoring (100%)"]
    EL -->|No / 0 Partners| DIAG["Eligibility Diagnostics + Link to AISHE Onboarding"]
    SM --> REC["SmartMatchRecommendation (STRONG/MODERATE/SUPPORTING/LOW + Missing Capabilities)"]
    IC --> OUT["AISHE Outreach Discovery (Unregistered Directory Candidates)"]
    REC --> REV["Admin Review (Approve / Shortlist / Reject)"]
    REV --> COL["Collaboration Workflow -> Project Workspace (IRL-0..9)"]
```

## 4. 8-Dimension Scoring Weights (`SMART_MATCH_WEIGHTS`)
1. **Domain & Subdomain Match**: `25%`
2. **Technical / Research Capability Match**: `20%`
3. **Geographic Proximity**: `15%` (district match or Haversine distance)
4. **Resource / Lab / Infrastructure Readiness**: `15%`
5. **Funding / Mentorship / Pilot Support Fit**: `10%`
6. **Past Civic Impact & Track Record**: `5%`
7. **Availability & Capacity Fit**: `5%`
8. **Verification & Credibility**: `5%` (`VERIFIED` = 90 base, `PENDING_VERIFICATION` = 45 base, `+10` if AISHE-linked)

## 5. Why Zero Matching Partners Can Occur
- No rows exist in `organizations` (current local DB state: `0` organizations).
- All organizations are `REJECTED`, `SUSPENDED`, or `available_for_matching = False`.
- `verified_only=True` is enabled while partners are still `PENDING_VERIFICATION` or `DRAFT`.
- `eligibility_diagnostics` in `POST /api/v1/matching/challenges/{id}/run` surfaces the exact counts and reason.
