"""Two-layer (exact + semantic) bounded response cache for Fixora AI."""

from __future__ import annotations

import math
import re
import threading
import time
from collections import Counter
from dataclasses import dataclass
from typing import Any, Optional

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    _HAS_SKLEARN = True
except ImportError:  # pragma: no cover - fallback when optional local-ai deps are omitted
    TfidfVectorizer = None  # type: ignore[assignment,misc]
    cosine_similarity = None  # type: ignore[assignment]
    _HAS_SKLEARN = False

TTL_BY_CATEGORY = {
    "faq": 86400.0,
    "doc_rag": 3600.0,
    "aishe_stats": 60.0,
    "aishe_search": 300.0,
    "feedback_agg": 60.0,
}

REALTIME_BYPASS_RE = re.compile(r"\b(latest|real-?time|right\s+now|current\s+live)\b", re.IGNORECASE)


def normalize_query(text: str) -> str:
    cleaned = re.sub(r"[^\w\s]", " ", text.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


@dataclass
class CacheEntry:
    normalized_query: str
    category: str
    provider: str
    scope_key: str
    content: str
    model: str
    expires_at: float


class AIResponseCache:
    """Thread-safe bounded in-memory two-layer response cache with metrics."""

    _instance: Optional["AIResponseCache"] = None

    def __init__(self, max_entries: int = 500) -> None:
        self.max_entries = max_entries
        self._lock = threading.Lock()
        self._exact: dict[tuple[str, str, str], CacheEntry] = {}
        self.metrics = {
            "exact_hits": 0,
            "semantic_hits": 0,
            "misses": 0,
            "llm_calls_avoided": 0,
            "db_queries_avoided": 0,
        }

    @classmethod
    def get_instance(cls) -> "AIResponseCache":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @staticmethod
    def should_bypass(raw_query: str) -> bool:
        return bool(REALTIME_BYPASS_RE.search(raw_query))

    def get(
        self,
        raw_query: str,
        provider: str,
        scope_key: str,
        category: str,
        semantic_threshold: float = 0.80,
    ) -> Optional[CacheEntry]:
        if self.should_bypass(raw_query):
            with self._lock:
                self.metrics["misses"] += 1
            return None

        norm = normalize_query(raw_query)
        now = time.monotonic()

        with self._lock:
            # Layer A: Exact match
            key = ("v2", norm, provider, scope_key)
            entry = self._exact.get(key)
            if entry is not None:
                if now < entry.expires_at:
                    self.metrics["exact_hits"] += 1
                    self.metrics["llm_calls_avoided"] += 1
                    self.metrics["db_queries_avoided"] += 1
                    return entry
                del self._exact[key]

            # Layer B: Semantic match within same (provider, scope_key, category)
            candidates = [
                e
                for e in self._exact.values()
                if e.provider == provider
                and e.scope_key == scope_key
                and e.category == category
                and now < e.expires_at
            ]
            if candidates:
                corpus = [c.normalized_query for c in candidates]
                if _HAS_SKLEARN and TfidfVectorizer is not None and cosine_similarity is not None:
                    vec = TfidfVectorizer(ngram_range=(1, 2))
                    mat = vec.fit_transform([norm, *corpus])
                    sims = cosine_similarity(mat[0:1], mat[1:]).flatten()
                    best_idx = int(sims.argmax())
                    best_sim = float(sims[best_idx])
                else:
                    def _ngrams(s: str) -> Counter[str]:
                        w = s.split()
                        return Counter([*w, *(f"{w[i]} {w[i + 1]}" for i in range(len(w) - 1))])

                    q_cnt = _ngrams(norm)
                    q_norm = math.sqrt(sum(v * v for v in q_cnt.values())) or 1.0
                    best_idx = 0
                    best_sim = 0.0
                    for idx, cand in enumerate(corpus):
                        c_cnt = _ngrams(cand)
                        c_norm = math.sqrt(sum(v * v for v in c_cnt.values())) or 1.0
                        dot = sum(v * c_cnt.get(k, 0) for k, v in q_cnt.items())
                        sim = dot / (q_norm * c_norm)
                        if sim > best_sim:
                            best_sim = sim
                            best_idx = idx
                if best_sim >= semantic_threshold:
                    self.metrics["semantic_hits"] += 1
                    self.metrics["llm_calls_avoided"] += 1
                    self.metrics["db_queries_avoided"] += 1
                    return candidates[best_idx]

            self.metrics["misses"] += 1
            return None

    def set(
        self,
        raw_query: str,
        provider: str,
        scope_key: str,
        category: str,
        content: str,
        model: str,
        ttl_override: Optional[float] = None,
    ) -> None:
        if not content or not content.strip() or self.should_bypass(raw_query):
            return
        ttl = ttl_override if ttl_override is not None else TTL_BY_CATEGORY.get(category, 60.0)
        norm = normalize_query(raw_query)
        key = (norm, provider, scope_key)
        entry = CacheEntry(
            normalized_query=norm,
            category=category,
            provider=provider,
            scope_key=scope_key,
            content=content,
            model=model,
            expires_at=time.monotonic() + ttl,
        )
        with self._lock:
            if len(self._exact) >= self.max_entries and key not in self._exact:
                oldest_key = next(iter(self._exact))
                del self._exact[oldest_key]
            self._exact[key] = entry

    def invalidate(self, category: Optional[str] = None) -> int:
        with self._lock:
            if category is None:
                n = len(self._exact)
                self._exact.clear()
                return n
            keys = [k for k, v in self._exact.items() if v.category == category]
            for k in keys:
                del self._exact[k]
            return len(keys)
