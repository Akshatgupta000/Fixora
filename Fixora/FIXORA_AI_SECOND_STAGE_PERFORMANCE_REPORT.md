# Fixora AI — Second-Stage Performance Report

## 1. Cold vs. Warm Cache Benchmark (8-Question Live Supabase Suite)
- **Cold Cache:** `avg = 2,141 ms`, `p50 = 1,945 ms`, `p95 = 3,669 ms`
- **Warm Cache (`_AISHE_QUERY_CACHE`):** `avg = 2,073 ms`, `p50 = 1,868 ms`, `p95 = 3,784 ms`
- **All 8/8 questions returned `200 OK`.**

## 2. Optimizations Implemented
- Added `_AISHE_QUERY_CACHE` (60s TTL) in `D:\Capstone\Fixora\backend\app\services\chat_service.py` keyed by `(query_type, entity, state_or_limit)` for public AISHE queries (`top_states`, `list_u_state`, `state_count`).
- Private/user-specific data is never cached.

## 3. Remaining Bottlenecks (Why <100 ms is not achievable with remote Supabase)
1. **Remote Network RTT (`ap-southeast-1`):** Every chat turn requires remote PostgreSQL round-trips (~400–600 ms each) for `optimize_conversation_history` and `db.commit()` of the user + assistant `Message` rows.
2. **Overall AISHE Summary (`Q1`):** `"How many universities and colleges are available?"` falls through to `LocalNLPProvider`, which still triggers `_get_feedback_context()` + `DocRAGService`.

## 4. Exact Files Modified
- `D:\Capstone\Fixora\backend\app\services\chat_service.py`
