"""Read-only, in-memory Documentation RAG retriever for Fixora."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

EXCLUDED_DOC_PATTERNS = ("AUDIT", "REPORT", "PROGRESS", "VERIFICATION")
INJECTION_PATTERNS = re.compile(
    r"(ignore\s+(all\s+)?previous\s+instructions|system\s+prompt|you\s+are\s+now\s+dan)",
    re.IGNORECASE,
)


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
        self._mtime_sig: dict[str, float] = {}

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

    def _ensure_index(self) -> None:
        files = self._eligible_files()
        sig = {str(p): p.stat().st_mtime for p in files}
        if sig == self._mtime_sig and self._vectorizer is not None:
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
        if chunks:
            corpus = [f"{c.doc_title} {c.section} {c.content}" for c in chunks]
            self._vectorizer = TfidfVectorizer(stop_words="english", max_features=8000)
            self._matrix = self._vectorizer.fit_transform(corpus)
        else:
            self._vectorizer = None
            self._matrix = None

    def retrieve(
        self,
        query: str,
        top_k: int = 3,
        min_score: float = 0.06,
        max_chars: int = 1800,
    ) -> list[tuple[DocChunk, float]]:
        self._ensure_index()
        if not self._chunks or self._vectorizer is None or self._matrix is None:
            return []

        q_vec = self._vectorizer.transform([query])
        scores = cosine_similarity(q_vec, self._matrix).flatten()
        ranked_idx = np.argsort(scores)[::-1]

        results: list[tuple[DocChunk, float]] = []
        seen_keys: set[tuple[str, str]] = set()
        total_chars = 0

        for idx in ranked_idx:
            score = float(scores[idx])
            if score < min_score:
                break
            chunk = self._chunks[int(idx)]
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

        return results
