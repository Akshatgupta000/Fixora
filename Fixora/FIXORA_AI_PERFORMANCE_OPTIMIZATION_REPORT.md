# Fixora AI — Performance Optimization & Latency Report

## 1. Before vs. After Latency (Live Supabase PostgreSQL, `ap-southeast-1`)
- **Before Optimization:** `3,281 ms – 3,993 ms` per message (`~3.7 s` average), caused by running 13+ sequential Supabase queries + `DocRAGService` on every message.
- **After Optimization (8-question live Supabase benchmark):**
  - **Average:** `1,994 ms` (~46% reduction)
  - **P50:** `1,864 ms`
  - **P95:** `3,469 ms` (cold-start model unpickling + first uncached AISHE summary)
  - **Warm live-DB queries:** `1,377 ms – 1,999 ms`

## 2. Optimizations Implemented
- **60-second TTL Cache (`_AISHE_CACHE`):** Caches public/global AISHE counts and top-state rankings in `ChatService` (never caches user-specific/private feedback).
- **Short-Circuit Context:** When `_resolve_live_data_note()` resolves a live DB query, `ChatService` skips `_get_feedback_context()` and `DocRAGService.retrieve()`, eliminating unnecessary Supabase round-trips and TF-IDF scoring.

## 3. Files Modified
- `D:\Capstone\Fixora\backend\app\services\chat_service.py`

## 4. Remaining Bottleneck
- Each turn still performs remote TCP round-trips to Supabase (`aws-1-ap-southeast-1.pooler.supabase.com`) for `optimize_conversation_history`, the single `AIDataTools` query, and `db.commit()`.
