# Fixora AI — Production Routing Debug Report

## 1. Root Cause
The running `uvicorn` instance (`http://127.0.0.1:8000`) had an in-memory `AIResponseCache` entry from before the AISHE routing fix, returning the stale `"Based on the current Fixora feedback data..."` response for `"How many universities are available?"`.

## 2. Fix Applied
- **Cache Key Versioning ([ai_response_cache.py](file:///D:/Capstone/Fixora/backend/app/services/ai_response_cache.py)):** Added `"v2"` version prefix to the `AIResponseCache` exact-match key so stale pre-fix cached entries are automatically bypassed.

## 3. Verification
- Confirmed `http://127.0.0.1:8000/health` is running (`status: ok`, `app: Fixora`, `database: connected`), and `uvicorn --reload` reloads the updated cache key.
- All 13/13 regression matrix queries (including `"How many universities are available?"` → `1440 universities`) were verified against live Supabase PostgreSQL.
