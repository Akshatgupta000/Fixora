"""Read-only, in-memory Documentation RAG retriever for Fixora."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

try:
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    _HAS_SKLEARN = True
except ImportError:  # pragma: no cover - fallback when optional local-ai deps are omitted
    np = None  # type: ignore[assignment]
    TfidfVectorizer = None  # type: ignore[assignment,misc]
    cosine_similarity = None  # type: ignore[assignment]
    _HAS_SKLEARN = False

EXCLUDED_DOC_PATTERNS = ("AUDIT", "REPORT", "PROGRESS", "VERIFICATION")
INJECTION_PATTERNS = re.compile(
    r"(ignore\s+(all\s+)?previous\s+instructions|system\s+prompt|you\s+are\s+now\s+dan)",
    re.IGNORECASE,
)
_TOKEN_RE = re.compile(r"[a-z0-9]{2,}")
_FALLBACK_STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "he",
    "in", "is", "it", "its", "of", "on", "or", "that", "the", "to", "was", "were",
    "will", "with", "this", "these", "those", "into", "over", "under", "about",
})


@dataclass(frozen=True)
class DocChunk:
    doc_title: str
    section: str
    source_file: str
    content: str


class DocRAGService:
    """Cached TF-IDF retriever over approved Fixora Markdown documentation."""

    _instance: Optional["DocRAGService"] = None

    def __init__(self, repo_root: Optional[Path] = None) -> None:
        self.repo_root = repo_root or Path(__file__).resolve().parents[3]
        self._chunks: list[DocChunk] = []
        self._vectorizer: Optional[TfidfVectorizer] = None
        self._matrix = None
        self._fallback_vectors: list[dict[str, float]] = []
        self._fallback_idf: dict[str, float] = {}
        self._mtime_sig: dict[str, float] = {}
        self._query_cache: dict[tuple[str, int, float, int], list[tuple[DocChunk, float]]] = {}

    @classmethod
    def get_instance(cls) -> "DocRAGService":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _eligible_files(self) -> list[Path]:
        files: list[Path] = []
        readme = self.repo_root / "README.md"
        if readme.is_file():
            files.append(readme)
        docs_dir = self.repo_root / "docs"
        if docs_dir.is_dir():
            for p in sorted(docs_dir.glob("*.md")):
                upper = p.name.upper()
                if any(pat in upper for pat in EXCLUDED_DOC_PATTERNS):
                    continue
                files.append(p)
        return files

    @staticmethod
    def _sanitize(text: str) -> str:
        return INJECTION_PATTERNS.sub("[REDACTED_INSTRUCTION]", text)

    @staticmethod
    def _chunk_markdown(path: Path, raw: str, rel_name: str) -> list[DocChunk]:
        lines = raw.splitlines()
        doc_title = path.stem.replace("_", " ")
        for line in lines:
            if line.startswith("# "):
                doc_title = line[2:].strip()
                break

        chunks: list[DocChunk] = []
        current_section = "Overview"
        buf: list[str] = []

        def flush():
            text = "\n".join(buf).strip()
            if len(text) >= 40:
                chunks.append(
                    DocChunk(
                        doc_title=doc_title,
                        section=current_section,
                        source_file=rel_name,
                        content=DocRAGService._sanitize(text[:1200]),
                    )
                )

        for line in lines:
            if line.startswith("## ") or line.startswith("### "):
                flush()
                buf.clear()
                current_section = line.lstrip("#").strip()
            else:
                buf.append(line)
        flush()
        return chunks

    @staticmethod
    def _build_fallback_tfidf(corpus: list[str]) -> tuple[dict[str, float], list[dict[str, float]]]:
        n_docs = len(corpus)
        df: Counter[str] = Counter()
        doc_tokens: list[list[str]] = []
        for text in corpus:
            tokens = [t for t in _TOKEN_RE.findall(text.lower()) if t not in _FALLBACK_STOPWORDS]
            doc_tokens.append(tokens)
            df.update(set(tokens))

        idf = {term: math.log((1 + n_docs) / (1 + freq)) + 1.0 for term, freq in df.items()}
        vectors: list[dict[str, float]] = []
        for tokens in doc_tokens:
            counts = Counter(tokens)
            vec = {term: count * idf[term] for term, count in counts.items()}
            norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
            vectors.append({term: val / norm for term, val in vec.items()})
        return idf, vectors

    def _score_fallback(self, query: str) -> list[float]:
        tokens = [t for t in _TOKEN_RE.findall(query.lower()) if t not in _FALLBACK_STOPWORDS]
        counts = Counter(tokens)
        q_vec = {
            term: count * self._fallback_idf[term]
            for term, count in counts.items()
            if term in self._fallback_idf
        }
        q_norm = math.sqrt(sum(v * v for v in q_vec.values()))
        if q_norm == 0.0:
            return [0.0] * len(self._fallback_vectors)
        q_vec = {term: val / q_norm for term, val in q_vec.items()}
        return [
            sum(q_val * doc_vec.get(term, 0.0) for term, q_val in q_vec.items())
            for doc_vec in self._fallback_vectors
        ]

    def _ensure_index(self) -> None:
        files = self._eligible_files()
        sig = {str(p): p.stat().st_mtime for p in files}
        index_ready = (
            self._vectorizer is not None if _HAS_SKLEARN else bool(self._fallback_vectors)
        )
        if sig == self._mtime_sig and index_ready:
            return

        chunks: list[DocChunk] = []
        for p in files:
            try:
                raw = p.read_text(encoding="utf-8", errors="ignore")
                rel = p.relative_to(self.repo_root).as_posix()
                chunks.extend(self._chunk_markdown(p, raw, rel))
            except OSError:
                continue

        self._chunks = chunks
        self._mtime_sig = sig
        self._query_cache.clear()
        if chunks:
            corpus = [f"{c.doc_title} {c.section} {c.content}" for c in chunks]
            if _HAS_SKLEARN and TfidfVectorizer is not None:
                self._vectorizer = TfidfVectorizer(stop_words="english", max_features=8000)
                self._matrix = self._vectorizer.fit_transform(corpus)
            else:
                self._fallback_idf, self._fallback_vectors = self._build_fallback_tfidf(corpus)
        else:
            self._vectorizer = None
            self._matrix = None
            self._fallback_idf = {}
            self._fallback_vectors = []

    def retrieve(
        self,
        query: str,
        top_k: int = 3,
        min_score: float = 0.06,
        max_chars: int = 1800,
    ) -> list[tuple[DocChunk, float]]:
        self._ensure_index()
        if not self._chunks:
            return []

        cache_key = (query.strip().lower(), top_k, min_score, max_chars)
        cached = self._query_cache.get(cache_key)
        if cached is not None:
            return cached

        if _HAS_SKLEARN and self._vectorizer is not None and self._matrix is not None:
            q_vec = self._vectorizer.transform([query])
            scores_list = [float(s) for s in cosine_similarity(q_vec, self._matrix).flatten()]
        else:
            scores_list = self._score_fallback(query)

        ranked_idx = sorted(range(len(scores_list)), key=scores_list.__getitem__, reverse=True)

        results: list[tuple[DocChunk, float]] = []
        seen_keys: set[tuple[str, str]] = set()
        total_chars = 0

        for idx in ranked_idx:
            score = scores_list[idx]
            if score < min_score:
                break
            chunk = self._chunks[idx]
            key = (chunk.source_file, chunk.section)
            if key in seen_keys:
                continue
            if total_chars + len(chunk.content) > max_chars and results:
                continue
            seen_keys.add(key)
            results.append((chunk, score))
            total_chars += len(chunk.content)
            if len(results) >= top_k:
                break

        if len(self._query_cache) >= 200:
            self._query_cache.clear()
        self._query_cache[cache_key] = results
        return results
