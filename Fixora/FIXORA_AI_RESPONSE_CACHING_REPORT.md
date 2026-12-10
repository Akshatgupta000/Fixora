# Fixora AI — Intelligent Response-Based Caching Report

## 1. Architecture Implemented
Created [ai_response_cache.py](file:///D:/Capstone/Fixora/backend/app/services/ai_response_cache.py) (`AIResponseCache`) and integrated it into [chat_service.py](file:///D:/Capstone/Fixora/backend/app/services/chat_service.py):
- **Layer A (Exact-Query Cache):** Normalizes query (lowercase, strip punctuation, collapse whitespace) and keys by `(normalized_query, provider_name, scope_key)`.
- **Layer B (Semantic-Query Cache):** Uses `TfidfVectorizer` + cosine similarity (`>= 0.80`) within the same `(provider_name, scope_key, category)` bucket.
- **TTLs:** `faq` (24h), `doc_rag` (1h), `aishe_stats` (60s), `aishe_search` (5m), `feedback_agg` (60s), bounded at `500` entries.
- **Security:** User-scoped keys (`user:{id}`), real-time bypass (`latest`, `real-time`, `right now`), and no caching of errors or empty responses.

## 2. Test Results
- `CACHE_TESTS_PASSED`: Verified exact hits, user isolation (`user:1` vs `user:2`), real-time bypass, TTL expiration, and category invalidation (`exact_hits: 2`, `llm_calls_avoided: 2`, `db_queries_avoided: 2`).

## 3. Exact Files Modified / Added
- `D:\Capstone\Fixora\backend\app\services\ai_response_cache.py` *(new)*
- `D:\Capstone\Fixora\backend\app\services\chat_service.py` *(modified)*
